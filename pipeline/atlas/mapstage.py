"""The map stage of the pipeline (M316, atlas/pipeline.py): the regions, their merge, and what follows from the map
alone. Its result is the intermediate every run starts from: the cards as the map leaves them, with the layers,
graph and terrain archive in public/data.

The stage reads the world without its text (World.without_text): in each region's process and after the merge. So it
cannot read what is not in its key, and an edit to card text can never make the map out of date. What its own steps
read of the world is recorded as they read it (Reading) and held to READS; the key (parts) covers the code of every
module the stage can run, what those modules read of the cards' definition, the numeric libraries, each region's key
and those sources. Which code ran and what it read of the definition is recorded too (cache.Ran, M327) and held to
the key: the code of the cards, which the stage does not run, is in no key.

    .cache/map/map.pkl            {parts, cards, regions, warnings, dem, layers, files, record}
    .cache/map/build-record.json  what the map generated, in the form of the Linux record (atlas/linux.py)

`cached` gives the intermediate when its parts are today's and the files it wrote are still the ones in public/data;
`stale_because` says which part changed. A full build makes the map when `cached` has none; --text stops."""
from __future__ import annotations

import inspect
import json
import os
import pickle
import shutil
import sys
import traceback
import types
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from shapely.geometry import shape

from . import cache, climate, common, linux, schema, sites, traffic
from .common import OUT, log, warn, write_geojson
from .dem_tiles import TILE_PX, merge_dem_tiles, pack_dem_tiles, zoom_range
from .pipeline import step, steps
from .region import LAYERS, build_region
from .routes import merge_crossings
from .world import ENTITY_TABLES, REGION_TABLES, WORLD_DIR, World

DEM_ARCHIVE = "terrain.pmtiles"
PLACEMENT_FILE = "placement.pkl"
WARNINGS_FILE = "warnings.json"  # a region's build warnings in its cache folder
MADE_BY = "made-by.json"  # which modules ran to make a result and what they read of the cards' definition (cache.Ran), beside the result
MAP_FILE = cache.CACHE_DIR / "map" / "map.pkl"
# Source keys only the build reads (site layouts, routing options, crossings, operators), left out of entities.json:
# the inputs of each kind's definition (schema/kinds/<kind>.json `inputs`, M313).
BUILD_ONLY_KEYS = schema.all_inputs()
# What the stage's own steps (after the regions) read of the world: the cards' source records, the generators (frames,
# crossings), the engineering standards (crossings, traffic) and the climate model. A step that reads another table
# stops the build until it is listed here, and listing it puts it in the key.
READS = ("entities", "countries", "blocs", "internationals", "divisions", "features", "routes", "railways", "places",
         "generators", "engineering", "climate")
# What a region's process may read of the world: the cards' tables (of which its key holds the records in or reaching
# the region: World.region_sources), the generators (its own is in its key, and of the others the terrain zooms), and
# the tables its key holds whole. Held as READS is, in the region's own process.
REGION_READS = ("entities", *ENTITY_TABLES, "generators", *REGION_TABLES)
# World's own bookkeeping, made from the tables above when it is loaded
DERIVED = ("_parents", "_ward_cities", "_region_of", "_state_units", "_street_naming")


def base_entities(world: World) -> dict:
    """Every source record as the card it starts as: its kind, where it came from, and for a division its line of
    parents and its children."""
    out = {}
    for eid, e in world.entities.items():
        ent = {k: v for k, v in e.items() if not k.startswith("_") and k not in ("detect", "line", "structure_names")}
        ent["source"] = e.get("_source")
        if eid in world.divisions or world.off_map(eid):
            ent["kind"] = "division"
            if world.off_map(eid):
                ent["off_map"] = True  # the one fact the site needs of the registry: it is written here and nowhere else
            ent["ancestors"] = world.ancestors(eid)
            ent["children"] = [c["id"] for c in sorted(world.children(eid), key=lambda d: d.get("codes", {}).get("admin", ""))]
        elif eid in world.features:
            ent["kind"] = "natural"
        elif eid in world.routes or eid in world.railways:
            ent["kind"] = "route"
        elif eid in world.places:
            ent["kind"] = "place"
        elif eid in world.blocs:
            ent["kind"], ent["subtype"] = "bloc", "bloc"
        elif eid in world.internationals:
            ent["kind"], ent["subtype"] = "bloc", "international"
        out[eid] = ent
    return out


class Watch:
    """Which source files are opened while it is on. The world is loaded before the map is made, and the map is made
    from its tables alone: a step or a region that opens a file of world/ for itself reads something no
    key covers (until M316 every region read world/names/languages.yaml so, and an edit to it rebuilt nothing).
    Python tells an audit hook of every file opened; one hook a process, listening only while a Watch is on."""
    _on: "Watch | None" = None
    _hooked = False
    ROOTS = (str(WORLD_DIR),)  # schema/ is read through atlas/schema.py, which notes each read: cache.Ran holds those to the key

    def __init__(self):
        self.opened: list[str] = []

    @staticmethod
    def _hook(event: str, args: tuple) -> None:
        watch = Watch._on
        if watch is not None and event == "open" and isinstance(args[0], (str, os.PathLike)):
            path = os.path.abspath(os.fspath(args[0]))
            if path.startswith(Watch.ROOTS):
                watch.opened.append(path)

    def __enter__(self) -> "Watch":
        if not Watch._hooked:
            sys.addaudithook(Watch._hook)
            Watch._hooked = True
        Watch._on = self
        return self

    def __exit__(self, *exc) -> None:
        Watch._on = None


def held(reading: "Reading", watch: Watch, allowed: tuple[str, ...], who: str) -> list[str]:
    """What `who` read that its key does not cover: tables of the world outside `allowed`, and files it opened."""
    out = [f"{who} read world.{a}, which its key does not cover: list it where its reads are declared (atlas/mapstage.py, "
           f"atlas/world.py REGION_TABLES), or read it in the cards stage" for a in sorted(reading.seen - set(allowed) - set(DERIVED))]
    out += [f"{who} opened {os.path.relpath(f, WORLD_DIR.parent)} itself: no key covers a file read so. Load it into the world "
            f"(atlas/world.py) and read the table" for f in sorted(set(watch.opened))]
    return out


class Reading:
    """A world that notes which of its tables are read. World's methods run on this view, so what they read is
    noted too."""

    def __init__(self, world: World):
        object.__setattr__(self, "_world", world)
        object.__setattr__(self, "seen", set())

    def __getattr__(self, name: str):
        world = object.__getattribute__(self, "_world")
        of_class = inspect.getattr_static(type(world), name, None)
        if inspect.isfunction(of_class):
            return types.MethodType(of_class, self)
        object.__getattribute__(self, "seen").add(name)
        return getattr(world, name)


# ---- the key --------------------------------------------------------------------------------------------------------

def region_inputs(world: World, spec: dict) -> dict:
    """Everything a region's build reads (its key): its sources, the terrain zooms the finest region sets, and the
    code that makes the cards it starts from."""
    return {**world.region_sources(spec), "dem_zooms": list(zoom_range(world.generators)),
            "base_code": inspect.getsource(base_entities) + repr(BUILD_ONLY_KEYS)}


def parts(world: World) -> dict[str, str]:
    """The map's key, part by part, so that a stale map can say which part changed. `world` is the text-less view."""
    out = {"code and schema": cache._code_digest(cache.map_modules()), "libraries": cache._versions()}
    for spec in world.generators:
        out[f"region {spec['_region']}"] = cache.region_key(region_inputs(world, spec))
    for attr in READS:
        out[f"sources: {attr}"] = cache.digest(getattr(world, attr))
    return out


def inputs_key(world: World) -> str:
    """What the map is made of, whoever makes it: the code and the cards' definition, each region's inputs and the
    sources the later steps read, without the machine. Two builds with the same inputs key are builds of the same
    map on (perhaps) two systems: a record of the Linux build is taken only for the map it was made of
    (atlas/linux.py, pipeline/tools/machines.py). `world` is the text-less view."""
    return cache.digest({"code and schema": cache._code_digest(cache.map_modules()),
                         "regions": {spec["_region"]: cache.digest(region_inputs(world, spec)) for spec in world.generators},
                         "sources": {attr: cache.digest(getattr(world, attr)) for attr in READS}})


def _stat(p: Path) -> list[int]:
    st = p.stat()
    return [st.st_size, st.st_mtime_ns]


def _load() -> dict | None:
    if not MAP_FILE.exists():
        return None
    with open(MAP_FILE, "rb") as f:
        return pickle.load(f)


def stale_because(world: World, textless: World | None = None) -> list[str]:
    """Why the stored map is not today's: nothing stored, the parts of its key that differ (a region's part is the
    key its merged result was built from, so a region taken out of date by --only differs), or files of public/data
    that are no longer the ones it wrote. Empty when it is current."""
    m = _load()
    if m is None:
        return ["no map has been built"]
    now = parts(textless or world.without_text())
    out = [f"{name} is not built from today's sources and code" if name.startswith("region ") else f"{name} changed"
           for name in sorted(set(now) | set(m["parts"])) if now.get(name) != m["parts"].get(name)]
    gone = _gone()
    out += [f"public/data/{name} is not the file the map stage wrote" for name, st in sorted(m["files"].items())
            if (not (OUT / name).exists() and name not in gone) or ((OUT / name).exists() and _stat(OUT / name) != st)]
    return out


def packed() -> dict | None:
    """What tiles.py made of the map's layers, as it left it in the manifest ({url, layers, maxzoom}), while its
    archive is there: it packs the display-only layers into one tile archive and removes their GeoJSON. Those files
    are then rightly gone, and the manifest of a later run names the archive again (cardstage.write_manifest).
    A new map sets public/data aside, archive and all, so the archive is never another map's."""
    path = OUT / "manifest.json"
    tiles = (json.loads(path.read_text(encoding="utf-8")).get("tiles") if path.exists() else None) or None
    return tiles if tiles and (OUT / tiles["url"]).exists() else None


def _gone() -> set[str]:
    return {f"{name}.geojson" for name in (packed() or {}).get("layers", ())}


def cached(world: World, textless: World | None = None) -> dict | None:
    """The stored map, when it is today's; its record is then (again) the build record on file."""
    if stale_because(world, textless):
        return None
    stored = _load()
    write_record(stored)
    return stored


def last() -> dict | None:
    """The stored map whatever its age: --lint reads it, and says so when it is out of date."""
    return _load()


# ---- the steps ------------------------------------------------------------------------------------------------------

def _region(world: World, spec: dict, folder: Path, fresh: bool, ran: cache.Ran) -> dict:
    """A region built into `folder`, held to what its key covers: the tables and files it read (Reading, Watch), the
    code that ran and what it read of the cards' definition (cache.Ran, on since its process loaded the world)."""
    name = spec["_region"]
    common.WARNINGS.clear()
    sites.PLACEMENT.clear()
    reading = Reading(world)
    with Watch() as watch:
        result = build_region(reading, spec, base_entities(world), folder / "dem", not fresh)
    # a region's key holds the code a region can run (and of this module the cards it starts from: region_inputs)
    if beyond := held(reading, watch, REGION_READS, f"region {name}") + ran.beyond(f"region {name}", (*cache.region_modules(), "mapstage"), "region"):
        raise SystemExit("build stopped: " + "; ".join(beyond))
    with open(folder / PLACEMENT_FILE, "wb") as f:  # what each district's sites were laid out against
        pickle.dump(sites.PLACEMENT, f, protocol=pickle.HIGHEST_PROTOCOL)
    (folder / WARNINGS_FILE).write_text(json.dumps(common.WARNINGS, ensure_ascii=False), encoding="utf-8")
    ran.record(folder / MADE_BY)
    return result


def region_worker(name: str, fresh: bool, stale_ok: bool):
    """Build one region (or find it in .cache) in its own process; returns its cache folder and how it was got."""
    common.LOG_TAG = f"{name} "
    with cache.Ran() as ran:  # from the loading of the world on: everything this process does for the region
        world = World().without_text()
        spec = next(s for s in world.generators if s["_region"] == name)
        try:
            return cache.region(name, region_inputs(world, spec), lambda folder: _region(world, spec, folder, fresh, ran),
                                enabled=not fresh, stale_ok=stale_ok)
        except Exception:
            log("FAILED\n" + traceback.format_exc())
            raise


# ---- the audit ------------------------------------------------------------------------------------------------------

AUDIT = cache.CACHE_DIR / "audit"  # the regions an audit builds, each removed once compared


def _same(a, b) -> bool:
    """Two results hold the same values: compared value by value where their pickled bytes differ (a set's order)."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and list(a) == list(b) and all(_same(v, b[k]) for k, v in a.items())
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if hasattr(a, "tobytes"):  # an array, or one number of an array's type
        return getattr(a, "shape", None) == getattr(b, "shape", None) and a.tobytes() == b.tobytes()
    return a == b or (a != a and b != b)


def audit_worker(name: str) -> list[str]:
    """One region built from nothing (no stored region, no stored stage of it) beside its stored result of today's
    key, in its own process: how the two differ, file by file. Nothing of the stored result is changed."""
    common.LOG_TAG = f"{name} "
    with cache.Ran() as ran:
        world = World().without_text()
        spec = next(s for s in world.generators if s["_region"] == name)
        stored = cache.REGION_DIR / f"{name}-{cache.region_key(region_inputs(world, spec))}"
        if not (stored / "result.pkl").exists():
            return [f"region {name}: NOT CHECKED: no result of today's key is stored to compare with (python pipeline/build.py makes it)"]
        fresh = AUDIT / name
        shutil.rmtree(fresh, ignore_errors=True)
        fresh.mkdir(parents=True)
        try:
            result = _region(world, spec, fresh, True, ran)
            files = lambda folder: {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()} - {"result.pkl", MADE_BY}  # noqa: E731
            out = [f"region {name}: {f} is only in the {'stored result' if f in files(stored) else 'region built from nothing'}" for f in sorted(files(stored) ^ files(fresh))]
            out += [f"region {name}: {f} differs" for f in sorted(files(stored) & files(fresh)) if (stored / f).read_bytes() != (fresh / f).read_bytes()]
            was = cache.load_region(stored)
            out += [f"region {name}: its result differs in `{k}`" for k in sorted(set(was) | set(result)) if k not in was or k not in result or not _same(was[k], result[k])]
        finally:
            shutil.rmtree(fresh, ignore_errors=True)
        log(f"audit: {'the same as its stored result' if not out else f'{len(out)} differences from its stored result'}")
        return out


def audit(world: World, jobs: int, only: list[str] | None = None) -> list[str]:
    """Every region (or those of `only`) built from nothing and compared with its stored result, byte for byte (M327):
    what the keys and their guard cannot prove. A stored region is one the keys say is today's; if a key ever left
    out something the region is made by, the stored result is stale and nothing else says so. This says so. To be
    run after any change to the keys (atlas/cache.py, the reads declared here) and on a schedule
    (.github/workflows/audit.yml). It leaves the stored regions as they are, and writes no map."""
    order = [s["_region"] for s in world.generators if not only or s["_region"] in only]
    size = {s["_region"]: s["frame"]["size_km"][0] * s["frame"]["size_km"][1] * s["frame"].get("scale", 1) ** 2 for s in world.generators}
    with ProcessPoolExecutor(max_workers=max(1, min(jobs, len(order)))) as pool:
        jobs_ = {n: pool.submit(audit_worker, n) for n in sorted(order, key=lambda n: -size[n])}
        out = [line for n in order for line in jobs_[n].result()]
    shutil.rmtree(AUDIT, ignore_errors=True)
    return out


# The layers the steps after the merge read or add to (a crossing's tunnel on the roads and the rail, the divisions'
# shapes for the climate): kept in memory. Every other layer goes from each region straight into its file, so the
# merge holds one region at a time (the buildings alone are a gigabyte of GeoJSON; M316: the Linux container, with
# Docker's 8 GB, could not hold them all at once).
KEPT_LAYERS = ("divisions", "roads", "rail")
STAGED = cache.CACHE_DIR / "layers-staged"  # the streamed layers as they are being written, moved into public/data by map-files


@step("map", reads=("sources",), writes=("regions",))
def regions(m) -> None:
    """Each region, in its own process (the largest first, so the longest job is not the one left waiting), from
    .cache when its key is unchanged. Leaves the folders of the results; the merge loads them one at a time."""
    world = m.world
    order = [s["_region"] for s in world.generators]
    size = {s["_region"]: s["frame"]["size_km"][0] * s["frame"]["size_km"][1] * s["frame"].get("scale", 1) ** 2 for s in world.generators}
    with ProcessPoolExecutor(max_workers=max(1, min(m.jobs, len(order)))) as pool:
        jobs = {n: pool.submit(region_worker, n, m.fresh, bool(m.only) and n not in m.only) for n in sorted(order, key=lambda n: -size[n])}
        found = [jobs[n].result() for n in order]
    m.folders, m.warnings, m.merged = [], [], {}
    for name, got in zip(order, found):
        if got is None:
            log(f"{name}: WARN not built (not in --only, nothing cached)")
            m.merged[name] = "not built"
            continue
        folder, how = got
        if how != "built":
            log(f"{name}: {how}" + (" (out of date)" if how == "stale" else ""))
        m.folders.append(folder)
        m.merged[name] = folder.name.rsplit("-", 1)[1]  # the key its result was built from: its folder's name carries it
        kept = folder / WARNINGS_FILE
        m.warnings += [{"region": name, "message": msg} for msg in (json.loads(kept.read_text(encoding="utf-8")) if kept.exists() else [])]


def _features(feats: list) -> str:
    """Features as they stand inside a FeatureCollection's list: common.write_geojson's bytes, without the brackets."""
    return json.dumps(feats, ensure_ascii=False, separators=(",", ":"))[1:-1]


@step("map", reads=("sources", "regions"), writes=("map", "layers"))
def merge(m) -> None:
    """The regions' cards over the sources' own, their layers and road graphs joined, their terrain tiles gathered.
    One region is in memory at a time: the layers no later step reads are written out as each region is merged."""
    world = m.world
    m.cards = base_entities(world)
    m.layers = {k: [] for k in KEPT_LAYERS}
    m.zooms = zoom_range(world.generators)
    m.staging = cache.CACHE_DIR / "dem-merged"  # loose tiles of all regions, packed into one archive by map-files
    for folder in (m.staging, STAGED):
        if folder.exists():
            shutil.rmtree(folder)
    STAGED.mkdir(parents=True)
    streamed = [k for k in LAYERS if k not in KEPT_LAYERS]
    out = {k: open(STAGED / f"{k}.geojson", "w", encoding="utf-8") for k in streamed}
    begun = dict.fromkeys(streamed, False)
    for f in out.values():
        f.write('{"type":"FeatureCollection","features":[')
    m.graph = {"nodes": [], "edges": [], "roads": [], "places": {}}
    m.regions, land = [], []
    try:
        for folder in m.folders:
            result = cache.load_region(folder)
            rid = result["region"]["id"]
            land.append((rid, shape(next(f["geometry"] for f in result["layers"]["divisions"] if f["id"] == rid))))
            for k, v in result["entities"].items():
                if "_parts" in v and "_parts" in m.cards.get(k, {}):  # a line crossing between territories
                    v = {**v, "_parts": m.cards[k]["_parts"] + v["_parts"]}
                m.cards[k] = v
            for k, feats in result["layers"].items():
                if k in m.layers:
                    m.layers[k] += feats
                elif feats:
                    out[k].write(("," if begun[k] else "") + _features(feats))
                    begun[k] = True
            g, n, r = result["graph"], len(m.graph["nodes"]), len(m.graph["roads"])
            m.graph["nodes"] += g["nodes"]
            m.graph["roads"] += g["roads"]
            m.graph["edges"] += [[a + n, b + n, length, minutes, ri + r, line] for a, b, length, minutes, ri, line in g["edges"]]
            m.graph["places"].update({eid: v + n for eid, v in g["places"].items()})
            merge_dem_tiles(folder / "dem", m.staging, m.zooms)
            with open(cache.CACHE_DIR / f"candidates-{rid}.json", "w", encoding="utf-8") as f:
                json.dump(result["candidates"], f, ensure_ascii=False, indent=1)
            m.regions.append(result["region"])
            del result
    finally:
        for f in out.values():
            f.write("]}")
            f.close()
    # regions whose generated land overlaps (frames may overlap at sea, land may not)
    if overlaps := [f"{a} / {b}" for i, (a, pa) in enumerate(land) for b, pb in land[i + 1:] if pa.intersection(pb).area > 1e-6]:
        raise SystemExit("Regions overlap: " + ", ".join(overlaps))


@step("map", reads=("sources", "map", "layers"), writes=("map", "layers"))
def crossings(m) -> None:
    """A line that crosses between two territories becomes one card, its tunnel on the map and in the road graph."""
    merge_crossings(m.world, m.cards, m.layers, m.graph)


@step("map", reads=("sources", "map"), writes=("map",))
def traffic_figures(m) -> None:
    """Road and rail service figures of every expressway, highway and railway."""
    traffic.annotate(m.world, m.cards)


@step("map", reads=("sources", "map", "layers"), writes=("map",))
def climates(m) -> None:
    """The climate of every district and city at its place and height, and of what is made of them."""
    climate.annotate(m.world, m.cards, m.layers["divisions"])


@step("map", reads=("map", "layers"), writes=("layers",))
def map_files(m) -> None:
    """The terrain archive, the layers and the road graph into public/data. The old output is set aside first (make
    puts it back if anything after this fails, in this stage or the next)."""
    dem_bounds = [f(r["frame_bounds"][i] for r in m.regions) for i, f in enumerate((min, min, max, max))]
    shutil.rmtree(m.prev, ignore_errors=True)
    if OUT.exists():
        shutil.move(OUT, m.prev)  # a rename where both are on one volume, a copy where .cache is another
    OUT.mkdir(parents=True)
    n, open_water = pack_dem_tiles(m.staging, OUT / DEM_ARCHIVE, dem_bounds, m.zooms)
    shutil.rmtree(m.staging)
    log(f"  {n} terrain tiles to zoom {m.zooms[-1]} in {DEM_ARCHIVE} ({open_water} open water, "
        f"{(OUT / DEM_ARCHIVE).stat().st_size / 1e6:.0f} MB)")
    for name in LAYERS:
        if name in m.layers:
            write_geojson(f"{name}.geojson", m.layers[name])
        else:
            shutil.move(STAGED / f"{name}.geojson", OUT / f"{name}.geojson")  # .cache may be another volume than public/ (the Linux container)
    shutil.rmtree(STAGED)
    with open(OUT / "graph.json", "w", encoding="utf-8") as f:
        f.write(json.dumps(m.graph, separators=(",", ":")))
    m.dem = {"url": DEM_ARCHIVE, "encoding": "terrarium", "tileSize": TILE_PX, "minzoom": m.zooms.start, "maxzoom": m.zooms[-1], "bounds": dem_bounds}
    m.files = [DEM_ARCHIVE, "graph.json", *(f"{name}.geojson" for name in LAYERS)]


class Making:
    """What the map steps pass along."""

    def __init__(self, world: World, jobs: int, fresh: bool, only: list[str] | None):
        self.world, self.jobs, self.fresh, self.only = world, jobs, fresh, only
        self.prev = cache.CACHE_DIR / "data.prev"  # not under public/, which the site build copies whole


def make(world: World, jobs: int, fresh: bool = False, only: list[str] | None = None) -> dict:
    """Run the map steps and store the intermediate. `world` is the whole world; the steps read its text-less view
    through a recorder. The caller calls `keep()` once everything after is written, or `undo()` if it fails."""
    textless = world.without_text()
    key = parts(textless)  # before anything is built: the key of what the stage is about to read
    made_of = inputs_key(textless)
    linux.BUILT.unlink(missing_ok=True)  # the record of the last map is not this one's: none stands until this map is made
    reading = Reading(textless)
    m = Making(reading, jobs, fresh, only)
    common.WARNINGS.clear()
    try:
        with Watch() as watch, cache.Ran() as ran:
            for s in steps("map"):
                s.run(m)
        if beyond := held(reading, watch, READS, "the map stage") + ran.beyond("the map stage", cache.map_modules(), "mapstage"):
            raise SystemExit("build stopped: " + "; ".join(beyond))
        # the regions' processes load the sources and the code themselves: an edit made while they ran would leave a
        # map of one state of the sources stored under the key of another
        if changed := sorted(name for name, d in parts(World().without_text()).items() if key.get(name) != d):
            raise SystemExit(f"build stopped: {', '.join(changed)} changed while the map was being built; nothing is kept: run the build again")
    except BaseException:
        undo()
        raise
    # The stored key says what was merged, not what should have been: each region by the key its result was built from.
    # A map made with --only from another region's out-of-date result is then simply not today's: the next build names
    # that region and rebuilds it, and --text refuses the map.
    stored = {"parts": {**key, **{f"region {name}": k for name, k in m.merged.items()}},
              "cards": m.cards, "regions": m.regions, "dem": m.dem, "layers": sorted(LAYERS),
              "warnings": m.warnings + [{"region": "", "message": msg} for msg in common.WARNINGS],  # after the merge (crossings)
              "files": {name: _stat(OUT / name) for name in m.files}}
    common.WARNINGS.clear()
    MAP_FILE.parent.mkdir(parents=True, exist_ok=True)
    ran.record(MAP_FILE.with_name(MADE_BY))
    # what this machine's map generated, in the form of the Linux record (atlas/linux.py): written here, as the map
    # stage ends, so that it is there to be uploaded and compared even when a check of the cards stops the build
    stored["record"] = linux.record(set(textless.entities), m.cards, made_of)
    write_record(stored)
    tmp = MAP_FILE.with_name(MAP_FILE.name + ".tmp")
    with open(tmp, "wb") as f:
        pickle.dump(stored, f, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, MAP_FILE)
    return _load()  # read back: the cards stage starts from the stored bytes, whether the map was just made or not


def write_record(stored: dict) -> None:
    """The record of a stored map as a file (.cache/map/build-record.json, atlas/linux.py): of the map just made, or
    of the stored map a run takes as today's. make() removes the file as it starts, so it is never the record of
    another map than the one a run made or used (a make that fails leaves none: on CI nothing older is uploaded).
    Its figures are read off the map's cards here, by today's code of the records (linux.measured, M327): that code
    is no input of the map, so a stored map's record must not carry the figures of the day it was made."""
    linux.dump({**stored["record"], "figures": linux.measured(stored["cards"])}, linux.BUILT)


def undo() -> None:
    """Put back the output that map-files set aside, and forget the map that goes with the files now removed."""
    prev = cache.CACHE_DIR / "data.prev"
    if prev.exists():
        shutil.rmtree(OUT, ignore_errors=True)
        shutil.move(prev, OUT)
        MAP_FILE.unlink(missing_ok=True)


def keep() -> None:
    shutil.rmtree(cache.CACHE_DIR / "data.prev", ignore_errors=True)
