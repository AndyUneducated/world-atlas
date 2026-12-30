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
SCHEMA_DIR = CODE_DIR.parents[1] / "schema"
IMPORT = re.compile(r"^\s*from \.(\w+) import|^\s*from \. import ([^\n(]+|\([^)]*\))", re.M)


def region_modules() -> tuple[str, ...]:
    """The atlas modules a region build can run: region.py and everything it imports, directly or not. What
    build.py runs on the merged world afterwards (economy, politics, people, military, insignia …) is not among
    them, so editing those rebuilds no region."""
    seen: set[str] = set()
    todo = ["region"]
    while todo:
        m = todo.pop()
        if m in seen or not (CODE_DIR / f"{m}.py").exists():
            continue
        seen.add(m)
        for direct, listed in IMPORT.findall((CODE_DIR / f"{m}.py").read_text(encoding="utf-8")):
            todo += [direct] if direct else re.findall(r"(\w+)(?:\s+as\s+\w+)?\s*(?:,|$|\))", listed.strip("()"), re.M)
    return tuple(sorted(seen))


def _versions() -> str:
    """The numeric libraries' versions: a region built by another numpy or scipy may differ in the last digit, and
    one map must not mix the two."""
    import numpy, scipy, shapely  # noqa: PLC0415, E401
    return f"numpy {numpy.__version__} scipy {scipy.__version__} shapely {shapely.__version__}"


def _code_digest(modules: tuple[str, ...]) -> str:
    h = hashlib.sha256()
    for m in modules:
        h.update((CODE_DIR / f"{m}.py").read_bytes())
    # the cards' definition (schema/, M313) is read by that code as data: an enumeration or a field edited there
    # changes what a region builds as surely as an edit to the code does
    for p in sorted(SCHEMA_DIR.rglob("*.json")):
        h.update(p.relative_to(SCHEMA_DIR).as_posix().encode())
        h.update(p.read_bytes())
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
    return hashlib.sha256((_code_digest(modules) + _versions() + json.dumps(inputs, sort_keys=True, default=str)).encode()).hexdigest()[:16]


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
    and whether it was "built", "cached" or "stale". Rebuilt when its inputs or the code a region runs (region_modules) change.

    stale_ok: never compute; take the stored result even if out of date (None if there is none)."""
    path = REGION_DIR / f"{name}-{_key(inputs, region_modules())}"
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
