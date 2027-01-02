"""The map's cache key leaves out nothing the map is made by (M327, M331). A step of the gate (scripts/gate.sh).

    python pipeline/tests/mapkey.py           # every proof below; exit 1 on any failure, or on one that could not be made
    python pipeline/tests/mapkey.py --list    # the key's modules, the modules left out and why, the reads of the definition

The key of a region and of the map covers the code of the modules the map stage can run and what they read of the
cards' definition (atlas/cache.py: modules_of, definition_reads), found in the syntax tree, less the functions
cache.APART says the map stage never runs (the figures of a map's record, atlas/linux.py). The code of the cards is
reached only through those functions, so it is in no key, and an edit to it rebuilds no region. The checks of the
sources are a module no module of the map imports (atlas/worldcheck.py, M331), so they and what they import are in
no key either. A key that missed a module the map uses would leave a stale map without a word, so the claim is
proved, five ways:

1. in a process of its own, the map's modules are imported, the world loaded as a region's process loads it and the
   keys worked out; the modules of the package then loaded (sys.modules) are all in the key, and every read of the
   definition so far (schema.READ, noted by the loader itself) is one the key holds;
2. every region's stored result of today's key, and the stored map, carry the record of which modules' code ran to
   make them and what they read of the definition (cache.Ran: told by the interpreter, function by function, while
   the result was made; a build stops, and stores nothing, on anything beyond its key). Those records are held to
   today's keys again here: a module that ran and is not in the key fails, and so does a result with no record;
3. the guard itself is tried: code of a module outside the key, a check of the sources (atlas/worldcheck.py), a
   function of APART, a whole read of the definition and a narrow read the key does not hold are each run under it,
   and each must be reported;
4. the key's parts are what they are said to be: every function APART names exists, and each module left out is
   reachable from the map's modules only through one of them;
5. the key's modules are the written list below (MODULES), name for name. This one guards the speed and the reader,
   not the map: a module that comes into the key by an import nobody weighed (the loader importing the checks again
   would bring them and every module of the cards) is safe and rebuilds every region at each edit to it, and a
   module that leaves the key must be seen to leave.

What this cannot prove (a region not rebuilt since its code last changed in a way no rule here sees) is what
`python pipeline/build.py --audit-map` is for: every region from nothing, compared with the stored result."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas import cache, mapstage, schema  # noqa: E402

# The modules of the map's key (M331): what cache.map_modules() must give. An edit here is a decision: a module added
# rebuilds every region whenever it is edited.
MODULES = ("buildings", "cache", "city", "climate", "coast", "common", "dem_tiles", "divisions", "engineering",
           "filing", "grid", "hydro", "landcover", "languages", "linux", "mapstage", "network", "noise", "pipeline",
           "placeforms", "region", "relief", "routes", "schema", "sites", "streets", "terrain", "trace", "traffic",
           "transport", "vectorize", "wards", "world")

# what a fresh process does before a region is built: the imports, the world without its text, the keys
FRESH = """
import importlib, json, sys
sys.path.insert(0, {pipeline!r})
from atlas import cache, mapstage, schema
for m in cache.map_modules():
    importlib.import_module("atlas." + m)
from atlas.world import World
world = World().without_text()
parts = mapstage.parts(world)
print(json.dumps({{"modules": sorted(m.split(".")[1] for m in sys.modules if m.startswith("atlas.")), "read": sorted(schema.READ),
                  "regions": {{k[7:]: v for k, v in parts.items() if k.startswith("region ")}}}}))
"""


def left_out() -> dict[str, list[str]]:
    """Each module of the package the keys would hold if APART were empty and do not hold: {module: what names it}."""
    apart, cache.APART = cache.APART, {}
    cache.modules_of.cache_clear()
    try:
        whole = set(cache.map_modules())
        importers = {m: [a for a in sorted(whole) if m in cache.imports(a)[1]] for m in whole}
    finally:
        cache.APART = apart
        cache.modules_of.cache_clear()
    return {m: importers[m] for m in sorted(whole - set(cache.map_modules()))}


def fresh() -> tuple[list[str], dict]:
    got = subprocess.run([sys.executable, "-c", FRESH.format(pipeline=str(ROOT / "pipeline"))], capture_output=True, text=True, cwd=ROOT)
    if got.returncode:
        return [f"a fresh process could not import the map's modules and load the world: {got.stderr.strip().splitlines()[-1:]}"], {}
    seen = json.loads(got.stdout.strip().splitlines()[-1])
    reads = {tuple(r) for r in seen["read"]}
    out = [f"atlas/{m}.py is loaded by the map's modules as they are imported and is not in the key (atlas/cache.py)"
           for m in seen["modules"] if m not in cache.map_modules()]
    out += [f"the definition is read ({' '.join(r)}) as the map's modules are imported or the world is loaded, and the key does not hold that read"
            for r in sorted(reads - set(cache.definition_reads()))]
    if not reads or "region" not in seen["modules"]:
        out.append("the fresh process noted no read of the definition, or did not load atlas/region.py: nothing was proved")
    return out, seen


def held(what: str, path: Path, modules: tuple[str, ...], must: str) -> list[str]:
    """A stored record of what ran (mapstage.MADE_BY) against today's key."""
    if not path.exists():
        return [f"{what}: no record of what ran to make it ({path.relative_to(ROOT)}): NOT CHECKED. It was built before M327, or not by "
                f"this tree: run python pipeline/build.py"]
    rec = json.loads(path.read_text(encoding="utf-8"))
    if must not in rec["modules"]:
        return [f"{what}: its record of what ran names no atlas/{must}.py: NOT CHECKED"]
    out = [f"{what}: atlas/{m}.py ran to make it and is not in its key" for m in rec["modules"] if m not in modules]
    out += [f"{what}: the definition was read ({' '.join(r)}) to make it, and the key does not hold that read"
            for r in sorted({tuple(r) for r in rec["definition"]} - set(cache.definition_reads()))]
    return out


def stored(regions: dict[str, str]) -> tuple[list[str], int]:
    out, n = [], 0
    for name, key in sorted(regions.items()):
        folder = cache.REGION_DIR / f"{name}-{key}"
        if not (folder / "result.pkl").exists():
            out.append(f"region {name}: no result of today's key ({key}) is stored: NOT CHECKED. Run python pipeline/build.py")
            continue
        found = held(f"region {name}", folder / mapstage.MADE_BY, (*cache.region_modules(), "mapstage"), "region")
        n += not found
        out += found
    found = held("the map", mapstage.MAP_FILE.with_name(mapstage.MADE_BY), cache.map_modules(), "mapstage")
    return out + found, n + (not found)


def guard() -> list[str]:
    """The guard reports each kind of thing it is there for. What is run: a module of the cards, imported anew and
    called; a check of the sources; a function APART names; a whole read of the definition; a narrow read no module
    of the map writes."""
    outside = next(m for m in ("thumbs", "logokit", "translit") if m not in cache.map_modules())
    sys.modules.pop(f"atlas.{outside}", None)
    enum = next(e for e in schema._whole()["enums"] if ("values", e) not in cache.definition_reads() and ("names", e) not in cache.definition_reads())
    with cache.Ran() as ran:
        __import__(f"atlas.{outside}")
        from atlas import linux, worldcheck  # noqa: PLC0415
        worldcheck.both({})
        linux.measured({})
        schema.kinds()
        schema.values(enum)
        cache.digest(0)
    said = "\n".join(ran.beyond("the test", cache.map_modules(), "cache"))
    want = {f"a module outside the key (atlas/{outside}.py)": f"ran atlas/{outside}.py, which its key does not cover",
            "a check of the sources (worldcheck.both)": "ran atlas/worldcheck.py, which its key does not cover",
            "a function of APART (linux.measured)": "ran linux.measured, which cache.APART says",
            "a whole read (schema.kinds)": "ran schema.kinds, which reads the cards' definition whole",
            f"a narrow read the key does not hold (values {enum})": f"read the cards' definition (values {enum})"}
    out = [f"the guard did not report {what}" for what, line in want.items() if line not in said]
    with cache.Ran() as ran:
        cache.digest(0)
    if ran.beyond("the test", cache.map_modules(), "cache"):
        out.append("the guard reported code of the key itself: " + "; ".join(ran.beyond("the test", cache.map_modules(), "cache")))
    if not any("saw no code" in line for line in ran.beyond("the test", cache.map_modules(), "region")):
        out.append("the guard did not say that it saw nothing of the module it was asked for")
    return out


def main() -> None:
    out_of = left_out()
    if "--list" in sys.argv:
        print(f"in the key of the map ({len(cache.map_modules())}): {' '.join(cache.map_modules())}")
        print(f"of which a region's ({len(cache.region_modules())}): {' '.join(cache.region_modules())}")
        for m, by in out_of.items():
            print(f"left out: {m} (imported by {', '.join(by) or 'a module left out'})")
        for r in cache.definition_reads():
            print("read of the definition:", " ".join(r))
        return
    failed = []

    def say(title: str, problems: list[str], ok: str) -> None:
        print(f"[{'FAIL' if problems else 'ok'}] {title}: {ok if not problems else ''}")
        for p in problems:
            print("    " + p)
        failed.extend(problems)

    # 4: each module left out is named, among the map's modules, only inside a function of APART
    stray = [f"atlas/{m}.py is left out of the key and atlas/{a}.py, which cache.APART does not name, imports it"
             for m, by in out_of.items() for a in by if a in cache.map_modules() and a not in cache.APART]
    say("the key's parts", stray, f"{len(cache.map_modules())} modules in the key; {len(out_of)} left out, each reached only through "
        f"{', '.join(f'{m}.{f}' for m, fs in cache.APART.items() for f in fs)}; {len(cache.definition_reads())} reads of the definition")
    now = cache.map_modules()
    listed = [f"atlas/{m}.py is in the map's key and not in the written list (pipeline/tests/mapkey.py MODULES): every region is built again at each "
              f"edit to it. If the map is made by it, add it to the list; if not, take out the import that brings it in" for m in sorted(set(now) - set(MODULES))]
    listed += [f"atlas/{m}.py is in the written list (pipeline/tests/mapkey.py MODULES) and no longer in the map's key: if the map is no longer made by "
               f"it, take it off the list" for m in sorted(set(MODULES) - set(now))]
    say("the key's modules, by name", listed, f"the {len(MODULES)} of the written list, no other")
    problems, seen = fresh()
    say("a fresh process", problems, f"{len(seen.get('modules', ()))} modules loaded, all in the key; {len(seen.get('read', ()))} reads of the definition, all held")
    if seen:
        problems, n = stored(seen["regions"])
        say("what ran to make the stored results", problems, f"{n} records (every region of today's key, and the map) name no module and no read beyond the key")
    else:
        say("what ran to make the stored results", ["today's keys are not known (the fresh process failed): NOT CHECKED"], "")
    say("the guard, tried", guard(), "it reports a module outside the key, a check of the sources, a function of APART, a whole read and a read the key does not hold, and says when it saw nothing")
    print(f"mapkey: {len(failed)} problems" if failed else "mapkey ok: the key covers every module that ran and every read of the definition")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
