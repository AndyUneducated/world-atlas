"""On-disk memo for slow build stages and whole regions, keyed by their inputs and the pipeline source code."""
from __future__ import annotations

import ast
import hashlib
import json
import os
import pickle
import re
import shutil
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

from . import schema
from .world import ROOT

CACHE_DIR = ROOT / ".cache"
REGION_DIR = CACHE_DIR / "regions"
CODE_DIR = Path(__file__).resolve().parent
PACKAGE = CODE_DIR.name
# Functions of the map's modules that the map stage never runs (M327): what reads a map's record once it is made.
# What they import (modules of the cards) and what they read of the cards' definition is therefore not the map's, and
# is in no key: an edit to card code rebuilds no region. Nothing here is taken on trust: every build holds the map
# stage to it (Ran, below: one of these running while the map is made stops the build), and pipeline/tests/mapkey.py
# holds the stored regions to it again. The checks of the sources were named here while they were World's methods;
# since M331 they are a module of their own (atlas/worldcheck.py) that no module of the map imports, so the rule of
# modules holds them out of the key, and Ran stops a build in which one of them runs while the map is made.
APART = {"linux": ("measured", "reference_errors")}


def _apart(module: str, tree: ast.Module) -> set[ast.AST]:
    """Every node inside the functions of `module` that APART names (a function, or Class.method)."""
    want, out = set(APART.get(module, ())), set()
    for node in tree.body:
        for f in [node, *(node.body if isinstance(node, ast.ClassDef) else ())]:
            if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and (name := f.name if f is node else f"{node.name}.{f.name}") in want:
                want.discard(name)
                out.update(ast.walk(f))
    if want:
        raise ImportError(f"pipeline/atlas/{module}.py has no {', '.join(sorted(want))}, which cache.APART names: name the function as it is now")
    return out


def imports(module: str) -> tuple[ast.Module, tuple[str, ...]]:
    """A module of this package as parsed, and the modules of the package it imports, anywhere in the file (at its
    top or inside a function) but in the functions the map stage never runs (APART). Read from the syntax tree, the
    one way an import is found (the keys below and atlas/numerics.py both come here): `from . import a, b` and
    `from .a import x`. A way of importing the package that this does not follow (its absolute name, importlib,
    __import__) is an error, not a module left out."""
    path = CODE_DIR / f"{module}.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
    apart = _apart(module, tree)
    found: list[str] = []
    for node in ast.walk(tree):
        where = f"pipeline/atlas/{module}.py:{getattr(node, 'lineno', 0)}"
        if isinstance(node, ast.ImportFrom):
            if node.level == 1 and node not in apart:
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
    at the top of a file or inside a function (`imports`), but through the functions the map stage never runs (APART).
    It errs on the side of too many (a module is in whole, whichever of its functions the map runs); what it leaves
    out is held by Ran every time a map is made."""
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


def map_modules() -> tuple[str, ...]:
    """The atlas modules the map stage can run: a region's, and those of the steps after the merge."""
    return modules_of("mapstage")


@lru_cache(maxsize=None)
def definition_reads() -> tuple[tuple[str, ...], ...]:
    """What the map's modules read of the cards' definition (schema/, M313): each `schema.<reader>(<constants>)` they
    write outside APART, found in the syntax tree as the imports are (M327: until then every key held the bytes of
    every file of schema/, and an edit to a field only a person's card has rebuilt every region). A key holds what
    these reads give (`_definition_digest`), so an edit to the definition rebuilds the map when it changes one of
    them and not otherwise. Any other use of `schema` in those modules is an error here, not a read left out; a read
    this cannot see (through another name) is noted by schema.py as it is served, and stops the build (Ran)."""
    found: list[tuple[str, ...]] = []
    for module in map_modules():
        if module in ("schema", "cache"):  # the definition's own reader, and the keys and guard here that hold the rest to it
            continue
        tree = imports(module)[0]
        apart = _apart(module, tree)
        calls = {id(n.func): n for n in ast.walk(tree) if isinstance(n, ast.Call)}
        for node in ast.walk(tree):
            if node in apart:
                continue
            where = f"pipeline/atlas/{module}.py:{getattr(node, 'lineno', 0)}"
            if isinstance(node, ast.ImportFrom) and node.level == 1 and (node.module == "schema" or any(a.name == "schema" and a.asname for a in node.names)):
                raise ImportError(f"{where}: takes the cards' definition under another name: the cache keys follow `from . import schema` and `schema.<reader>(…)` alone")
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "schema":
                call = calls.get(id(node))
                if node.attr not in schema.READERS or call is None or call.keywords or not all(isinstance(a, ast.Constant) and isinstance(a.value, str) for a in call.args):
                    raise ImportError(f"{where}: schema.{node.attr}: the map's modules read the cards' definition as schema.<{' | '.join(schema.READERS)}>(<a name written out>) "
                                      f"alone, which the cache keys can follow. If {where.split(':')[0]} is no module of the map, one that is has come to import it "
                                      f"(a check of the sources belongs in atlas/worldcheck.py, which no module of the map imports): take that import out")
                found.append((node.attr, *(a.value for a in call.args)))
    return tuple(sorted(set(found)))


def machine() -> dict:
    """What a build's last digits depend on: the system and its C library (exp, pow, sin come from it), the
    processor, the Python build and the numeric libraries with the GEOS shapely carries, and Pillow (M334: it fills
    the outlines a region's land is drawn after, atlas/terrain.py polygon_mask, and encodes every terrain tile,
    atlas/dem_tiles.py; it is not pinned, so until it was here a newer Pillow's tiles could stand beside an older
    one's under one key). Part of every region's and the map's key, so a result is never taken for one that another
    system built (M316: until then the key held the three library versions alone, and a runner image or a Python
    patch release could leave a map made by two systems), and the `made` of a build's record (atlas/linux.py)."""
    import platform  # noqa: PLC0415
    import numpy, scipy, shapely, PIL  # noqa: PLC0415, E401
    libc = " ".join(platform.libc_ver()).strip() or f"macOS {platform.mac_ver()[0]}"
    return {"system": platform.system(), "machine": platform.machine(), "libc": libc, "python": platform.python_version(),
            "numpy": numpy.__version__, "scipy": scipy.__version__, "shapely": shapely.__version__, "geos": shapely.geos_version_string,
            "pillow": PIL.__version__}


def _versions() -> str:
    return " ".join(f"{k} {v}" for k, v in machine().items())


def _code_digest(modules: tuple[str, ...]) -> str:
    h = hashlib.sha256()
    for m in modules:
        h.update((CODE_DIR / f"{m}.py").read_bytes())
    # the cards' definition (schema/, M313) is read by that code as data: an enumeration edited there changes what a
    # region builds as surely as an edit to the code does. What the map's modules read of it, as the files now give
    # it (order kept: a table's order is read too)
    h.update(json.dumps(schema.as_files(definition_reads()), ensure_ascii=False).encode())
    return h.hexdigest()


class Ran:
    """Which code of this package runs while it is on, and what is read of the cards' definition (M327): the proof
    that a key leaves out nothing the map is made by. The keys come from the syntax tree (modules_of,
    definition_reads), less what APART says the map stage never runs; this holds a build to both. The interpreter
    tells of each function as it is first entered (sys.monitoring: once a code object, so it costs nothing to
    speak of), and schema.py notes each read it serves. `beyond` then lists: a module that ran and is not in the
    key; a function of APART that ran; the definition read other than by a read the key holds. Code that did not
    run did not make the map, whatever is imported where."""
    TOOL, NAME = 4, "atlas: what the map is made by"

    def __init__(self):
        self.ran: set[tuple[str, str]] = set()  # (module, the function's qualified name)
        self.read: set[tuple] = set()

    def _entered(self, code, _offset):
        head, tail = os.path.split(code.co_filename)
        if head == _CODE_DIR:
            self.ran.add((tail[:-3], code.co_qualname))
        return sys.monitoring.DISABLE  # each code object is told of once

    def __enter__(self) -> "Ran":
        mon = sys.monitoring
        if mon.get_tool(self.TOOL) != self.NAME:
            mon.use_tool_id(self.TOOL, self.NAME)
        mon.register_callback(self.TOOL, mon.events.PY_START, self._entered)
        mon.set_events(self.TOOL, mon.events.PY_START)
        mon.restart_events()  # what was told of before this began is told of again
        self._before, schema.READ = schema.READ, self.read
        return self

    def __exit__(self, *exc) -> None:
        mon = sys.monitoring
        mon.set_events(self.TOOL, 0)
        mon.register_callback(self.TOOL, mon.events.PY_START, None)
        schema.READ = self._before | self.read

    def modules(self) -> list[str]:
        return sorted({m for m, _ in self.ran})

    def beyond(self, who: str, modules: tuple[str, ...], ran: str) -> list[str]:
        """What ran for `who` that the key of `modules` does not cover. `ran`: a module that must be among those seen
        (a guard that saw nothing has proved nothing, and says so)."""
        seen = set(self.modules())
        if ran not in seen:
            return [f"{who}: the guard of the cache keys saw no code of atlas/{ran}.py run (atlas/cache.py Ran): it cannot say the key is whole"]
        out = [f"{who} ran atlas/{m}.py, which its key does not cover: it is reached through a function cache.APART says the map stage never runs, "
               f"or by an import the keys do not follow (atlas/cache.py)" for m in sorted(seen - set(modules))]
        out += [f"{who} ran {m}.{q}, which cache.APART says the map stage never runs: what it imports is in no key"
                for m, q in sorted(self.ran) for name in APART.get(m, ()) if q == name or q.startswith(name + ".")]
        out += [f"{who} ran schema.{q}, which reads the cards' definition whole: the key holds only what the narrow reads give (cache.definition_reads)"
                for m, q in sorted(self.ran) if m == "schema" and q.split(".")[0] not in (*schema.NARROW, "<module>")]
        out += [f"{who} read the cards' definition ({' '.join(r)}) and its key does not hold that read: write it as schema.<reader>(<name>) in a module "
                f"of the map (cache.definition_reads)" for r in sorted(self.read - set(definition_reads()))]
        return out

    def record(self, path: Path) -> None:
        """What ran and was read, kept beside the result it made: pipeline/tests/mapkey.py holds it to today's keys."""
        path.write_text(json.dumps({"modules": self.modules(), "definition": sorted(self.read)}), encoding="utf-8")


_CODE_DIR = str(CODE_DIR)


def _dump(obj: Any, path: Path) -> None:
    """Pickle to a temporary file and move it into place, so an interrupted write leaves no truncated cache."""
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as f:
        pickle.dump(obj, f, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, path)


def _mine(name: str, p: Path, suffix: str = "") -> bool:
    """p is one of `name`'s cache entries (name-<16 hex>), not another region's that shares its prefix."""
    return re.fullmatch(re.escape(name) + r"-[0-9a-f]{16}" + re.escape(suffix), p.name) is not None


def _written(value: Any) -> str:
    """A value of the sources as the text a key is made of, its ORDER kept (M331): the records of a table in the order
    the world holds them, and the keys of a record in the order its file writes them. The map depends on both (two
    places of one district written the other way round number their access roads the other way round, and a card
    carries its record's keys in their order), so a key that sorted them (as every key did until M331) called two
    different maps one. Nothing is lost between machines: the world loads each folder's files in the order of
    their names (atlas/world.py, atlas/filing.py), so one state of the sources is one order everywhere. A set has no
    order of its own and is written sorted; anything else that JSON has no form for, as its text."""
    return json.dumps(value, default=lambda v: sorted(v, key=str) if isinstance(v, (set, frozenset)) else str(v), ensure_ascii=False)


def _key(inputs: Any, modules: tuple[str, ...]) -> str:
    return hashlib.sha256((_code_digest(modules) + _versions() + _written(inputs)).encode()).hexdigest()[:16]


def region_key(inputs: Any) -> str:
    """The key a region of these inputs is stored under: its code, the cards' definition, the numeric libraries and
    the inputs. The map stage's key is made of every region's (atlas/mapstage.py)."""
    return _key(inputs, region_modules())


def stage_key(inputs: Any, modules: tuple[str, ...]) -> str:
    """The key a stage's result is stored under (`stage`, and the terrain tiles of atlas/dem_tiles.py): the code of
    the modules it runs, the machine and its inputs. The inputs must be EVERYTHING the stage's computation reads that
    is not code: a value it reads and the key lacks leaves a stored result standing for another computation, and
    only `build.py --audit-map` would see it (M334: the partition's key lacked which city a district belongs to)."""
    return _key(inputs, modules)


def digest(value: Any) -> str:
    """A short digest of any value the sources hold, for a key's parts: of its order too (_written)."""
    return hashlib.sha256(_written(value).encode()).hexdigest()[:16]


def stage(name: str, inputs: Any, compute: Callable[[], Any], modules: tuple[str, ...], enabled: bool = True) -> Any:
    """Return compute()'s result, reusing a stored copy when the inputs and the code it depends on are unchanged.

    modules: atlas module names the stage depends on.
    """
    path = CACHE_DIR / f"{name}-{stage_key(inputs, modules)}.pkl"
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
