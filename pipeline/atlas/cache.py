"""On-disk memo for slow build stages and whole regions, keyed by their inputs and the pipeline source code."""
from __future__ import annotations

import ast
import hashlib
import json
import os
import pickle
import re
import shutil
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

from .world import ROOT

CACHE_DIR = ROOT / ".cache"
REGION_DIR = CACHE_DIR / "regions"
CODE_DIR = Path(__file__).resolve().parent
SCHEMA_DIR = CODE_DIR.parents[1] / "schema"
PACKAGE = CODE_DIR.name

def imports(module: str) -> tuple[ast.Module, tuple[str, ...]]:
    """A module of this package as parsed, and the modules of the package it imports, anywhere in the file (at its
    top or inside a function). Read from the syntax tree, the one way an import is found (the keys below and
    atlas/numerics.py both come here): `from . import a, b` and `from .a import x`. A way of importing the package
    that this does not follow (its absolute name, importlib, __import__) is an error, not a module left out."""
    path = CODE_DIR / f"{module}.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
    found: list[str] = []
    for node in ast.walk(tree):
        where = f"pipeline/atlas/{module}.py:{getattr(node, 'lineno', 0)}"
        if isinstance(node, ast.ImportFrom):
            if node.level == 1:
                found += [node.module.split(".")[0]] if node.module else [a.name for a in node.names]
            elif node.level > 1 or (node.module or "").split(".")[0] == PACKAGE:
                raise ImportError(f"{where}: imports the package by a name the cache keys do not follow: write `from . import …`")
        elif isinstance(node, ast.Import) and any(a.name.split(".")[0] in (PACKAGE, "importlib") for a in node.names):
            raise ImportError(f"{where}: imports {PACKAGE} by its absolute name, or importlib: the cache keys cannot follow it; write `from . import …`")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "__import__":
            raise ImportError(f"{where}: __import__(…): the cache keys and the arithmetic check cannot follow it; write an import")
    return tree, tuple(dict.fromkeys(found))


@lru_cache(maxsize=None)
def modules_of(root: str) -> tuple[str, ...]:
    """The atlas modules that code starting in `root` can run: the module and everything it imports, directly or not,
    at the top of a file or inside a function (`imports`). It errs on the side of too many (world.py's checks import
    the card modules, so an edit to one of those rebuilds the map too); it leaves none out."""
    seen: set[str] = set()
    todo = [root]
    while todo:
        m = todo.pop()
        if m in seen or not (CODE_DIR / f"{m}.py").exists():
            continue
        seen.add(m)
        todo += imports(m)[1]
    return tuple(sorted(seen))


def region_modules() -> tuple[str, ...]:
    """The atlas modules a region build can run."""
    return modules_of("region")


def machine() -> dict:
    """What a build's last digits depend on: the system and its C library (exp, pow, sin come from it), the
    processor, the Python build and the numeric libraries with the GEOS shapely carries. Part of every region's and
    the map's key, so a result is never taken for one that another system built (M316: until then the key held the
    three library versions alone, and a runner image or a Python patch release could leave a map made by two
    systems), and the `made` of a build's record (atlas/linux.py)."""
    import platform  # noqa: PLC0415
    import numpy, scipy, shapely  # noqa: PLC0415, E401
    libc = " ".join(platform.libc_ver()).strip() or f"macOS {platform.mac_ver()[0]}"
    return {"system": platform.system(), "machine": platform.machine(), "libc": libc, "python": platform.python_version(),
            "numpy": numpy.__version__, "scipy": scipy.__version__, "shapely": shapely.__version__, "geos": shapely.geos_version_string}


def _versions() -> str:
    return " ".join(f"{k} {v}" for k, v in machine().items())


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


def region_key(inputs: Any) -> str:
    """The key a region of these inputs is stored under: its code, the cards' definition, the numeric libraries and
    the inputs. The map stage's key is made of every region's (atlas/mapstage.py)."""
    return _key(inputs, region_modules())


def digest(value: Any) -> str:
    """A short digest of any value the sources hold, for a key's parts."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str, ensure_ascii=False).encode()).hexdigest()[:16]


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
    path = REGION_DIR / f"{name}-{region_key(inputs)}"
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
