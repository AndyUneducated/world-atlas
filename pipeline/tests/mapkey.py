"""The map's cache key leaves out nothing the map is made by (M327, M331, M334). A step of the gate (scripts/gate.sh).

    python pipeline/tests/mapkey.py           # every proof below; exit 1 on any failure, or on one that could not be made
    python pipeline/tests/mapkey.py --list    # the key's modules, the modules left out and why, the reads of the definition

The key of a region and of the map covers the code of the modules the map stage can run and what they read of the
cards' definition (atlas/cache.py: modules_of, definition_reads), found in the syntax tree, less the functions
cache.APART says the map stage never runs (the figures of a map's record, atlas/linux.py). The code of the cards is
reached only through those functions, so it is in no key, and an edit to it rebuilds no region. The checks of the
sources are a module no module of the map imports (atlas/worldcheck.py, M331), so they and what they import are in
no key either. A key that missed a module the map uses would leave a stale map without a word, so the claim is
proved, six ways:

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
   module that leaves the key must be seen to leave;
6. the keys tell apart what the map tells apart (M334, KEY_CASES below): for each way two different sources once had
   one key, the change is made in memory and the key must change, and a change one step away that the computation
   does not read must leave it as it was. The first five are about code; this one is about the values a key holds.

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
seen = {{"modules": sorted(m.split(".")[1] for m in sys.modules if m.startswith("atlas.")), "read": sorted(schema.READ),
        "regions": {{k[7:]: v for k, v in parts.items() if k.startswith("region ")}}}}
sys.path.insert(0, {tests!r})
import mapkey  # the cases of proof 6, on the world this process has loaded (after the list of modules is taken)
seen["cases"] = mapkey.key_cases(world)
print(json.dumps(seen))
"""


# ---- 6: the keys tell apart what the map tells apart ----------------------------------------------------------------

def _partition_call(world, spec) -> dict:
    """What a region hands to cache.stage for its partition, the computation not run: the stage's name, its inputs,
    the modules, and the city each district was laid out in."""
    from types import SimpleNamespace  # noqa: PLC0415
    from atlas import common, region  # noqa: PLC0415

    class Asked(Exception):
        pass

    def asked(name, inputs, compute, modules, enabled=True):
        raise Asked(name, inputs, modules)
    x = SimpleNamespace(world=world, spec=spec, base={}, dem_dir=None, use_cache=True)
    kept = region.stage, region.log, common.log
    region.stage, region.log = asked, lambda *a, **k: None
    try:
        region._setup(x)
        region._partition(x)
    except Asked as e:
        name, inputs, modules = e.args
        return {"name": name, "inputs": inputs, "modules": modules, "city_of": list(x.district_city)}
    finally:
        region.stage, region.log, common.log = kept
    raise AssertionError("region._partition no longer asks cache.stage for its result: proof 6 must follow it")


def _case_partition(world) -> list:
    """A district given another city, its place in the list, its direction and its area unchanged (M334 a)."""
    for spec in world.generators:
        layout, cities = spec["layout"], world.region_units(spec)
        sited = [d for d in layout.get("districts", {}) if d in world.divisions and world.divisions[d].get("parent") in {c["id"] for c in cities}]
        if len(cities) < 2 or not sited:
            continue
        did = next((d for d in layout.get("added_districts", []) if d in sited), sited[-1])
        # the district as one added after the layout (it goes last whatever its city): as the generator has it, or made so here
        spec = {**spec, "layout": {**layout, "added_districts": [*[d for d in layout.get("added_districts", []) if d != did], did]}}
        rec = world.divisions[did]
        home, people = rec["parent"], rec.get("population")
        before = _partition_call(world, spec)
        key = lambda call, without=(): cache.stage_key({k: v for k, v in call["inputs"].items() if k not in without}, call["modules"])  # noqa: E731
        try:
            rec["parent"] = next(c["id"] for c in cities if c["id"] != home)
            moved = _partition_call(world, spec)
            rec["parent"], rec["population"] = home, (people or 0) + 1
            near = _partition_call(world, spec)
        finally:
            rec["parent"] = home
            rec.pop("population") if people is None else rec.update(population=people)
        who = f"{before['name']}, district {did}"
        return [[f"the partition's key changes when a district is given another city ({who})",
                 moved["city_of"] != before["city_of"] and key(moved) != key(before), f"the city of each district differs: {moved['city_of'] != before['city_of']}"],
                ["and nothing else its key holds sees that change (the case is the one M334 found)", key(moved, ("city_of",)) == key(before, ("city_of",)), ""],
                ["the partition's key stays when only that district's population changes (it is not read)", key(near) == key(before), ""]]
    return [["the partition's key changes when a district is given another city", False, "no region has two cities and a district with a direction in its layout: NOT CHECKED"]]


def _case_tables(world) -> list:
    """The last road made the first railway: the one move between two tables that leaves `entities` in its order (M334 b)."""
    specs = {s["_region"]: s for s in world.generators}
    state = lambda: {n: cache.digest(mapstage.region_inputs(world, s)) for n, s in specs.items()}  # noqa: E731
    roads, rails = world.routes, world.railways
    rid = list(roads)[-1]
    holds = [n for n, s in specs.items() if rid in world.region_sources(s)["entities"]]
    without = {n: cache.digest({k: v for k, v in mapstage.region_inputs(world, specs[n]).items() if k != "tables"}) for n in holds}
    before = state()
    try:
        world.routes, world.railways = {k: v for k, v in roads.items() if k != rid}, {rid: roads[rid], **rails}
        after = state()
        same_without = all(cache.digest({k: v for k, v in mapstage.region_inputs(world, specs[n]).items() if k != "tables"}) == without[n] for n in holds)
    finally:
        world.routes, world.railways = roads, rails
    if not holds or len(holds) == len(specs):
        return [["a region's key changes when a road of its own becomes a railway", False, f"the last road ({rid}) is in the key of {len(holds)} of {len(specs)} regions: NOT CHECKED"]]
    from atlas.world import ENTITY_TABLES  # noqa: PLC0415
    named = {t for s in specs.values() for t in world.region_sources(s)["tables"]}
    return [[f"a region's key changes when a road of its own becomes a railway, `entities` in the same order ({rid}: {', '.join(holds)})",
             all(after[n] != before[n] for n in holds), ""],
            [f"a region's key says where its records stand in every table of the cards' records ({len(ENTITY_TABLES)})", named == set(ENTITY_TABLES),
             f"not in `tables`: {sorted(set(ENTITY_TABLES) - named)}"],
            ["and nothing else its key holds sees that change (the case is the one M334 found)", same_without, ""],
            [f"the key of a region that line does not reach stays ({len(specs) - len(holds)} regions)", all(after[n] == before[n] for n in specs if n not in holds), ""]]


def _case_terrain_tiles() -> list:
    """The frame's size, which places a tile's pixels as its origin and scale do (M334)."""
    import numpy as np  # noqa: PLC0415
    from atlas import dem_tiles  # noqa: PLC0415
    from atlas.grid import Frame, Grid  # noqa: PLC0415
    elev, grid, bounds, zooms = np.zeros((4, 4)), Grid((4.0, 4.0), 1.0), [0.0, 0.0, 1.0, 1.0], range(3, 5)
    key = lambda size, g=grid: dem_tiles.tiles_key(elev, g, Frame((10.0, 20.0), size, 1.0), bounds, zooms)  # noqa: E731
    out = [["the terrain tiles' key changes with the frame's size, the elevation's shape and cell unchanged", key((4.0, 4.0)) != key((4.0, 4.2)), ""],
           ["the terrain tiles' key stays for a grid whose noise was first drawn for another height (the tiles do not read it)",
            key((4.0, 4.0)) == key((4.0, 4.0), Grid((4.0, 4.0), 1.0, 8.0)), ""]]
    # the code the tiles are placed by: this module's and the frame's (atlas/grid.py), no less
    asked, real = [], dem_tiles.stage_key
    dem_tiles.stage_key = lambda inputs, modules: asked.append(tuple(modules)) or real(inputs, modules)
    try:
        key((4.0, 4.0))
    finally:
        dem_tiles.stage_key = real
    out.append(["the terrain tiles' key holds the code of atlas/dem_tiles.py and of atlas/grid.py, where the frame is", asked == [("dem_tiles", "grid")], f"it holds {asked}"])
    return out + _case_machine(lambda: key((4.0, 4.0)))


def _case_machine(tiles_key) -> list:
    """The machine in every key, and Pillow in the machine (M334): it fills the outlines land is drawn after and
    encodes every terrain tile."""
    real = cache.machine
    here = real()
    before = tiles_key(), cache.stage_key({"a": 1}, ("grid",)), cache.region_key({"a": 1})
    try:
        cache.machine = lambda: {**here, "pillow": str(here.get("pillow")) + ".1"}
        other = tiles_key(), cache.stage_key({"a": 1}, ("grid",)), cache.region_key({"a": 1})
        cache.machine = lambda: dict(here)
        same = tiles_key(), cache.stage_key({"a": 1}, ("grid",)), cache.region_key({"a": 1})
    finally:
        cache.machine = real
    return [["Pillow is among what the machine is (cache.machine)", "pillow" in here, ""],
            ["another Pillow is another key: the terrain tiles', a stage's, a region's", all(a != b for a, b in zip(before, other)),
             f"changed: tiles {before[0] != other[0]}, stage {before[1] != other[1]}, region {before[2] != other[2]}"],
            ["the same machine told again is the same keys", before == same, ""]]


def key_cases(world) -> list:
    """Proof 6, run in the fresh process on the text-less world it loaded: [[what, as wanted, note], …]. Every case
    puts the world back as it was."""
    return _case_partition(world) + _case_tables(world) + _case_terrain_tiles()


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
    got = subprocess.run([sys.executable, "-c", FRESH.format(pipeline=str(ROOT / "pipeline"), tests=str(ROOT / "pipeline" / "tests"))], capture_output=True, text=True, cwd=ROOT)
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
    cases = seen.get("cases") or [["the cases of the keys' values", False, "the fresh process failed: NOT CHECKED"]]
    say("the keys tell apart what the map tells apart", [f"{what}: not so. {note}" for what, good, note in cases if not good],
        f"{len(cases)} cases: a district given another city, a road made a railway, a frame of another size, another Pillow each change their key; a change the computation does not read does not")
    say("the guard, tried", guard(), "it reports a module outside the key, a check of the sources, a function of APART, a whole read and a read the key does not hold, and says when it saw nothing")
    print(f"mapkey: {len(failed)} problems" if failed else "mapkey ok: the key covers every module that ran and every read of the definition")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
