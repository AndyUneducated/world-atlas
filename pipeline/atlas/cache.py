"""On-disk memo for slow build stages and whole regions, keyed by their inputs and the pipeline source code."""
from __future__ import annotations

import hashlib
import json
import os
import pickle
import re
import shutil
from pathlib import Path
from typing import Any, Callable

from .world import ROOT

CACHE_DIR = ROOT / ".cache"
REGION_DIR = CACHE_DIR / "regions"
CODE_DIR = Path(__file__).resolve().parent
# Run by build.py on the merged world after the regions; no region build imports them.
POST_MERGE = ("traffic", "economy", "climate", "politics", "plates", "orders")


def _code_digest(modules: tuple[str, ...]) -> str:
    h = hashlib.sha256()
    for m in modules:
        h.update((CODE_DIR / f"{m}.py").read_bytes())
    return h.hexdigest()


def _dump(obj: Any, path: Path) -> None:
    """Pickle to a temporary file and move it into place, so an interrupted write leaves no truncated cache."""
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as f:
        pickle.dump(obj, f, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, path)


def _mine(name: str, p: Path, suffix: str = "") -> bool:
    """p is one of `name`'s cache entries (name-<16 hex>), not another region's that shares its prefix."""
    return re.fullmatch(re.escape(name) + r"-[0-9a-f]{16}" + re.escape(suffix), p.name) is not None


def _key(inputs: Any, modules: tuple[str, ...]) -> str:
    return hashlib.sha256((_code_digest(modules) + json.dumps(inputs, sort_keys=True, default=str)).encode()).hexdigest()[:16]


def stage(name: str, inputs: Any, compute: Callable[[], Any], modules: tuple[str, ...], enabled: bool = True) -> Any:
    """Return compute()'s result, reusing a stored copy when the inputs and the code it depends on are unchanged.

    modules: atlas module names the stage depends on.
    """
    path = CACHE_DIR / f"{name}-{_key(inputs, modules)}.pkl"
    if enabled and path.exists():
        with open(path, "rb") as f:
            return pickle.load(f)
    result = compute()
    CACHE_DIR.mkdir(exist_ok=True)
    _dump(result, path)
    for old in CACHE_DIR.glob(f"{name}-*.pkl"):  # the older copies, once the new one is safely written
        if old != path and _mine(name, old, ".pkl"):
            old.unlink()
    return result


def load_region(folder: Path) -> Any:
    with open(folder / "result.pkl", "rb") as f:
        return pickle.load(f)


def region(name: str, inputs: Any, compute: Callable[[Path], Any], enabled: bool = True,
           stale_ok: bool = False) -> tuple[Path, str] | None:
    """The folder holding a region's result (load_region reads it) and the files compute(folder) wrote,
    and whether it was "built", "cached" or "stale". Rebuilt when its inputs or any atlas code but POST_MERGE change.

    stale_ok: never compute; take the stored result even if out of date (None if there is none)."""
    modules = tuple(p.stem for p in sorted(CODE_DIR.glob("*.py")) if p.stem not in POST_MERGE)
    path = REGION_DIR / f"{name}-{_key(inputs, modules)}"
    stored = path / "result.pkl"
    if stale_ok and not stored.exists():
        older = sorted((p for p in REGION_DIR.glob(f"{name}-*/result.pkl") if _mine(name, p.parent)), key=lambda p: p.stat().st_mtime)
        if not older:
            return None
        stored = older[-1]
    if (enabled or stale_ok) and stored.exists():
        return stored.parent, "cached" if stored.parent == path else "stale"
    if path.exists():  # a build of these inputs that never finished
        shutil.rmtree(path)
    path.mkdir(parents=True)
    try:
        result = compute(path)
        _dump(result, stored)
    except BaseException:
        shutil.rmtree(path, ignore_errors=True)  # the last good result stays for the next run
        raise
    for old in REGION_DIR.glob(f"{name}-*"):
        if old != path and _mine(name, old):
            shutil.rmtree(old)
    return path, "built"
