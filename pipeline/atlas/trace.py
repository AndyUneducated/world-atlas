"""What each stage of a region's build left behind, as digests: the tool for finding where two machines' builds part.

    ATLAS_TRACE=<folder> python pipeline/build.py --fresh        # one <region>.json per region in the folder
    python pipeline/tools/machines.py trace <folder A> <folder B>  # the first stage, and the first value, that differs

A region's build is a list of stages on one shared context (atlas/region.py build_region). After each stage every
value on the context is digested twice: exactly (its bytes), and coarsely (floats as single precision, coordinates to
about a metre). Two machines whose arithmetic differs in the last digit differ in the exact digest almost at once and
that alone means nothing; the stage at which the coarse digest first differs is where a last-digit difference was
turned into a different decision (a tie broken the other way, a threshold crossed), and that is a fault of this
code, to be fixed there (docs/platforms.md). Not read by any build unless ATLAS_TRACE is set."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

SKIP = ("world", "base", "spec", "dem_dir", "use_cache")  # the inputs, the same on every machine
DEPTH = 6


def _h(*parts: bytes) -> str:
    h = hashlib.sha1()
    for p in parts:
        h.update(p)
    return h.hexdigest()[:12]


def digest(v, depth: int = DEPTH) -> tuple[str, str]:
    """(exact, coarse) digests of a value."""
    if isinstance(v, np.ndarray):
        if v.dtype == object:
            parts = [digest(i, depth - 1) for i in v.ravel()[:100000]]
            return _h(*(p[0].encode() for p in parts)), _h(*(p[1].encode() for p in parts))
        head = f"{v.dtype}{v.shape}".encode()
        a = np.ascontiguousarray(v).reshape(-1)
        exact, coarse = hashlib.sha1(head), hashlib.sha1(head)
        for i in range(0, max(a.size, 1), 1 << 22):  # in pieces: a grid is not copied whole to be digested
            piece = a[i:i + (1 << 22)]
            exact.update(piece.data)
            coarse.update(piece.astype(np.float32).data if a.dtype.kind == "f" else piece.data)
        return exact.hexdigest()[:12], coarse.hexdigest()[:12]
    if isinstance(v, (np.floating, float)):
        return repr(float(v)), repr(float(np.float32(v)))
    if isinstance(v, (str, int, bool, type(None), np.integer, np.bool_, bytes)):
        return repr(v)[:200], repr(v)[:200]
    if isinstance(v, BaseGeometry):
        c = shapely.get_coordinates(v)
        return _h(shapely.to_wkb(v)), _h(v.geom_type.encode(), str(len(c)).encode(), np.round(c, 5).astype(np.float32).tobytes())
    if depth <= 0:
        return "…", "…"
    if isinstance(v, dict):
        try:
            items = sorted(v.items(), key=lambda kv: repr(kv[0]))
        except Exception:  # noqa: BLE001
            items = list(v.items())
        parts = [(repr(k), digest(i, depth - 1)) for k, i in items]
        return _h(*(f"{k}{p[0]}".encode() for k, p in parts)), _h(*(f"{k}{p[1]}".encode() for k, p in parts))
    if isinstance(v, (set, frozenset)):
        parts = sorted(digest(i, depth - 1) for i in v)
        return _h(*(p[0].encode() for p in parts)), _h(*(p[1].encode() for p in parts))
    if isinstance(v, (list, tuple)):
        parts = [digest(i, depth - 1) for i in v]
        return _h(*(p[0].encode() for p in parts)), _h(*(p[1].encode() for p in parts))
    if callable(v) and not hasattr(v, "__dict__"):
        return "fn", "fn"
    if hasattr(v, "__dict__") and not callable(v):
        return digest({k: i for k, i in vars(v).items() if not k.startswith("__")}, depth - 1)
    if hasattr(v, "__slots__"):
        return digest({k: getattr(v, k) for k in v.__slots__ if hasattr(v, k)}, depth - 1)
    return type(v).__name__, type(v).__name__


def _detail(v) -> dict:
    """For a dict or list on the context, its members' digests too (one level), so the first differing member shows."""
    if isinstance(v, dict) and len(v) <= 20000:
        return {repr(k): list(digest(i, DEPTH - 1)) for k, i in v.items()}
    if isinstance(v, (list, tuple)) and len(v) <= 20000:
        return {str(n): list(digest(i, DEPTH - 1)) for n, i in enumerate(v)}
    if isinstance(v, np.ndarray) and v.dtype.kind == "f" and v.size:
        f = v[np.isfinite(v)]
        return {"shape": list(v.shape), "sum": repr(float(f.sum())) if f.size else "", "min": repr(float(f.min())) if f.size else "",
                "max": repr(float(f.max())) if f.size else ""}
    if hasattr(v, "__dict__") and not callable(v):
        return {k: list(digest(i, DEPTH - 1)) for k, i in vars(v).items() if not k.startswith("__")}
    return {}


class Trace:
    def __init__(self, region: str):
        self.folder = Path(os.environ["ATLAS_TRACE"])
        self.region, self.seen, self.stages = region, {}, []

    def after(self, stage: str, x: SimpleNamespace) -> None:
        changed = {}
        for k, v in vars(x).items():
            if k in SKIP:
                continue
            try:
                d = digest(v)
            except Exception as err:  # noqa: BLE001  a value that cannot be digested is named, not fatal
                d = (f"error {type(err).__name__}", "error")
            if self.seen.get(k) != d:
                self.seen[k] = d
                changed[k] = {"exact": d[0], "coarse": d[1], "detail": _detail(v)}
        self.stages.append({"stage": stage, "changed": changed})
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / f"{self.region}.json").write_text(json.dumps(self.stages, ensure_ascii=False), encoding="utf-8")


def start(region: str) -> Trace | None:
    return Trace(region) if os.environ.get("ATLAS_TRACE") else None
