"""Build map data from world/ sources into public/data/.

    python pipeline/build.py                # full build; regions whose sources and code are unchanged come from .cache
    python pipeline/build.py --only <region>  # rebuild just this region (a generator's name); the others come from .cache, even if out of date
    python pipeline/build.py --text         # only card text, party cards or party targets changed: refresh them in seconds
    python pipeline/build.py --check        # validate sources only

The regions build in parallel, one process each (--jobs); their log lines carry the region name.
"""
from __future__ import annotations

import argparse
import inspect
import json
import os
import pickle
import shutil
import sys
import tempfile
import traceback
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from shapely.geometry import shape

sys.path.insert(0, str(Path(__file__).resolve().parent))

from atlas import belong, cache, climate, common, companies, conflicts, economy, facts, figures, insignia, lint as lint_checks, military, orders, people, plates, politics, schema, sites, thumbs, traffic, traits  # noqa: E402
from atlas.common import OUT, log, warn, write_geojson  # noqa: E402
from atlas.dem_tiles import TILE_PX, merge_dem_tiles, pack_dem_tiles, zoom_range  # noqa: E402
from atlas.region import LAYERS, build_region  # noqa: E402
from atlas.routes import merge_crossings  # noqa: E402
from atlas.world import TEXT_KEYS, World  # noqa: E402

DEM_ARCHIVE = "terrain.pmtiles"
PLACEMENT_FILE = "placement.pkl"
WARNINGS_FILE = "warnings.json"  # a region's build warnings in its cache folder; all of them in the output
# Source keys only the build reads (site layouts, routing options, crossings, operators), left out of entities.json:
# the inputs of each kind's definition (schema/kinds/<kind>.json `inputs`, M313).
BUILD_ONLY_KEYS = schema.all_inputs()


def base_entities(world: World) -> dict:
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


def annotate_states(world: World, entities: dict) -> None:
    """A bloc spans its member nations and a state that is not on the map its territories, so they open on the
    map; a bloc lists its members and such a state the nations it backs (nation.backers), and its density is from
    its national figures."""
    def union(ids):
        boxes = [entities[i]["bbox"] for i in ids if entities.get(i, {}).get("bbox")]
        return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)] if boxes else None

    nations = {sid: s["nation"] for sid, s in world.states.items() if sid in world.divisions}
    for bid, b in world.blocs.items():
        members = sorted((n for n, v in nations.items() if v.get("bloc") == bid), key=lambda n: world.divisions[n]["codes"]["numeric"])
        entities[bid].update({"member_nations": members,
                              "population": sum(world.divisions[n].get("population", 0) for n in members)})
        if "nation" in b and members:  # M278: a union is shown as a state is, with its land
            area = sum(world.divisions[n].get("area_km2", 0) for n in members)
            entities[bid]["area_km2"] = area
            entities[bid]["stats"] = {"density_per_km2": round(entities[bid]["population"] / area, 1)}
        if box := union(members):
            entities[bid]["bbox"] = box
            entities[bid]["center"] = [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]
    for cid, c in world.off_map_states().items():
        backed = sorted(n for n, v in nations.items() if cid in v.get("backers", []))
        if backed:
            entities[cid]["member_nations"] = backed
        if box := union([did for did, d in world.divisions.items() if d.get("parent") == cid]):
            entities[cid]["bbox"] = box
            entities[cid]["center"] = [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]
        entities[cid].setdefault("stats", {})["density_per_km2"] = round(c["population"] / c["area_km2"], 1)


def copy_text(base: dict, entities: dict) -> None:
    """Card text from the sources onto built entities (a cached region may carry text older than the sources). A text
    key the source no longer states goes from the card: that is right only because a text key is the sources' alone,
    which `text_key_errors` holds every build to."""
    for eid, e in base.items():
        for k in TEXT_KEYS:
            if k in e:
                entities[eid][k] = e[k]
            else:
                entities[eid].pop(k, None)


def text_key_errors(base: dict, entities: dict) -> list[str]:
    """A text key (atlas/world.py TEXT_KEYS) is the sources' alone: no step of the build may write one onto a card
    whose source does not state it. --text takes every text key from the sources and takes off the ones they lack, so
    a key that a builder also wrote (a railway's `service`, had it been made a text key) would be there after a full
    build and gone after a refresh. Run by both builds on the cards as they are about to be written."""
    off: dict[str, list[str]] = {}
    for eid, src in base.items():
        for k in TEXT_KEYS:
            if k in entities.get(eid, {}) and k not in src:
                off.setdefault(k, []).append(eid)
    return [f"text key {k!r} is on {len(ids)} cards whose sources do not state it (first: {ids[0]}): a step of the build writes it, so "
            f"--text would take it off again; it is no text key (atlas/world.py TEXT_KEYS), or the builder must not write it"
            for k, ids in sorted(off.items())]


# What the steps --text runs again write, and may therefore leave off a card that had it (a council the sources no
# longer give, a road that no longer spans two states). Any other key a refresh would remove from a card of the last
# build stops it: a refresh never takes away what only a full build can put back.
REFRESHED_KEYS = ("plate", "plate_sample", "plates", "spans", "ward", "state", "member_nations", "population", "area_km2",
                  "stats", "bbox", "center", "image")


def removed_key_errors(before: dict[str, set], entities: dict) -> list[str]:
    """--text only: the keys each card of the last build had are still there, but for the text keys the sources dropped
    and what the steps run again write."""
    gone: dict[str, list[str]] = {}
    for eid, keys in before.items():
        for k in keys - set(entities.get(eid, {})):
            if k not in TEXT_KEYS and k not in ANNOTATED_KEYS and k not in REFRESHED_KEYS:
                gone.setdefault(k, []).append(eid)
    return [f"--text would remove {k!r} from {len(ids)} cards of the last build (first: {ids[0]}), which only a full build writes: "
            f"run a full build, or stop the refresh from clearing it" for k, ids in sorted(gone.items())]


def refresh_text(world: World, lint: bool = False) -> None:
    """--text: everything a build does after the regions are merged, straight into the last build's entities.json
    without rebuilding regions or tiles: card text, the economy, elections, plates, forces and their zones, people,
    orders, insignia, conflicts and places' wards. Enough for edits to notes and other card text (traits included),
    party cards and party targets, forces, person cards, orders and conflicts; anything that moves or renames
    something on the map (names, sites, places, lines, terrain) still needs a build.

    lint: --lint. The same steps as a dry run that writes nothing, on top of lint.source_errors: every problem a
    build would only report at its end, in seconds. Works before a new region's first build too (what is not yet
    built has no position, so checks of where things stand wait for the build)."""
    path = OUT / "entities.json"
    if not path.exists() and not lint:
        sys.exit("--text needs a finished build in public/data; run a full build first")
    entities = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    last = {eid: set(e) for eid, e in entities.items() if e.get("kind") not in ("party", "organization", "person", "order", "force", "conflict")}
    base = base_entities(world)
    # blocs and party internationals come from the registry alone (no region draws them): a new one is added as is
    for eid in [k for k in base.keys() - entities.keys() if lint or k in world.blocs or k in world.internationals]:
        entities[eid] = dict(base[eid])
        if lint:
            lint_checks.UNBUILT.add(eid)
    if missing := sorted(base.keys() - entities.keys()):
        sys.exit(f"--text: {len(missing)} entities are not in the last build ({', '.join(missing[:3])}); run a full build")
    copy_text(base, entities)
    # what no region builds comes whole from the sources, as in a full build (which starts from them and lets each
    # region overwrite what it built): the registry's countries, the blocs and the party internationals
    for eid in (*world.off_map_states(), *world.blocs, *world.internationals):
        entities[eid] = dict(base[eid])
    annotate_states(world, entities)
    # as a full build would: parties and organisations come only from politics, and what the post-merge steps
    # write starts again from the sources, so a council, an organisation or traits taken out of them go too
    for eid in [k for k, v in entities.items() if v.get("kind") in ("party", "organization", "person", "order", "force", "conflict")]:
        del entities[eid]
    for eid, e in entities.items():
        for k in ANNOTATED_KEYS:
            if k in base.get(eid, {}):
                e[k] = base[eid][k]
            else:
                e.pop(k, None)
    economy.annotate(world, entities)
    politics.annotate(world, entities)
    for msg in companies.annotate(world, entities):  # M300
        warn(msg)
    plates.annotate(world, entities)
    for msg in military.annotate(world, entities):
        warn(msg)
    for msg in people.annotate(world, entities):
        warn(msg)
    for msg in orders.annotate(world, entities):
        warn(msg)
    for msg in military.rank_errors(world, entities):
        warn(msg)
    with tempfile.TemporaryDirectory() as scratch:
        for msg in insignia.build(entities, Path(scratch) if lint else OUT.parent, world.forces):  # M266: public/insignia/<id>.svg
            warn(msg)
    for msg in conflicts.annotate(entities):  # M268
        warn(msg)
    conflicts.wonder_pictures(entities)  # M308
    settle_belonging(world, base, entities, lint)  # on the last build's layers: --text moves nothing on the map
    fill_figures(world, entities, lint)
    for msg in (gone := removed_key_errors(last, entities)):
        warn(msg)
    if gone and not lint:
        sys.exit(f"build stopped: --text would remove {len(gone)} keys only a full build writes (WARN above)")
    if lint:
        hold_to_facts(world, entities, lint)
        return hold_to_schema(world, entities, lint)
    log(f"{thumbs.build(entities, OUT.parent)} portrait thumbnails drawn")  # M312: public/portraits/thumb/<id>.webp
    log(f"{place_wards(world, entities)} places placed in their wards")
    hold_to_facts(world, entities)
    hold_to_schema(world, entities)
    write_entities(entities)
    log(f"{military.write_zones(entities, OUT)} defence zones")
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    manifest["generated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    manifest["regions"] = traits.write_regions(world, entities, manifest["regions"])  # each region's traits, as a full build writes them
    with open(OUT / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    log("card text, economy, elections, forces, people, orders and conflicts refreshed in entities.json")
    log("done")


def layer_file(name: str) -> list:
    """A layer's features as public/data holds them."""
    src = OUT / f"{name}.geojson"
    return json.loads(src.read_text(encoding="utf-8"))["features"] if src.exists() else []


# source keys the build rewrites (a person drawn for a head, a line's stops and technology as built): every other key
# of a source record that is a field of the card reaches entities.json as written (a kind's inputs, which the build
# takes in and does not pass on, are left out by slim)
SOURCE_KEYS_REWRITTEN = ("head", "nation", "tech", "via")


def source_key_errors(base: dict, entities: dict, filled_for: World | None = None) -> list[str]:
    """M312: every key of a source record is in the built card as the source has it. --text takes only the card
    text and the records no region builds from the sources; a key it does not carry (a new field of a registry
    country, say) would be in a full build's data and missing from a refreshed one, and a reader would meet a card
    without it. Reported once per key, with how many cards and the first of them. A build compares before it fills
    the text's {{tokens}} (M314); verify.py compares finished data, and gives the world so that the sources' text is
    filled the same way first."""
    off: dict[str, list[str]] = {}
    for eid, src in base.items():
        built = entities.get(eid)
        if built is None:
            continue
        for k, v in slim(src).items():
            if k in SOURCE_KEYS_REWRITTEN:
                continue
            if filled_for is not None:
                v = figures.filled(v, eid, entities, filled_for)
            if k not in built or json.dumps(built[k], sort_keys=True, default=str) != json.dumps(v, sort_keys=True, default=str):
                off.setdefault(k, []).append(eid)
    return [f"source key {k!r} is not in the built data as the sources have it on {len(ids)} cards (first: {ids[0]}): a full build is "
            f"needed, or --text has to carry it (atlas/world.py TEXT_KEYS)" for k, ids in sorted(off.items())]


def settle_belonging(world: World, base: dict, entities: dict, lint: bool = False) -> None:
    """M312: where each card belongs (atlas/belong.py), then what the site's readers rely on. Any problem stops the
    build before entities.json is written (a full build puts the last output back): a card the site could only
    show by guessing is not published. --lint lists the problems with the rest; a card not built yet waits with its
    links and its place."""
    skip = lint_checks.UNBUILT if lint else frozenset()
    problems = belong.settle(world, entities, layer_file)
    belong.annotate(world, entities)
    problems += belong.contract_errors(world, entities, skip=skip)
    problems += source_key_errors({k: v for k, v in base.items() if k not in skip}, entities)
    problems += text_key_errors(base, entities)
    for msg in problems:
        warn(msg)
    if problems and not lint:
        sys.exit(f"build stopped: {len(problems)} problems in where cards belong, their links or their source keys (WARN above)")


def hold_to_schema(world: World, entities: dict, lint: bool = False) -> None:
    """M313: every card, as it is about to be written, against its kind's definition (schema/, atlas/schema.py). A
    card that breaks it stops the build before entities.json is written: the site's types are generated from the same
    definition, so a card outside it is one the site cannot read. --lint lists the problems with the rest."""
    skip = lint_checks.UNBUILT if lint else frozenset()
    problems = schema.card_errors({eid: slim(e) for eid, e in entities.items()}, skip=skip)
    problems += people.seat_errors(world, entities)  # each seat's holder is what the seat says: a card, a registered person, a name
    for msg in problems:
        warn(msg)
    if problems and not lint:
        sys.exit(f"build stopped: {len(problems)} kinds of fault against the cards' definitions (WARN above; schema/kinds/)")


def fill_figures(world: World, entities: dict, lint: bool = False) -> None:
    """M314: the figures and records card text names with {{tokens}} are filled in from the fields (atlas/figures.py),
    at the same point of both builds: once every card exists (forces, people, orders and conflicts are built after
    the regions are merged) and each knows where it belongs (a region's record is worded by the card's region), right
    after the cards' source keys are compared with the sources (which still hold the tokens) and before the cards are
    held to the facts and written. So a token works in the text of every kind of card, and names any field a built
    card has. A token that cannot be filled stops the build; --lint lists it with the rest."""
    problems = figures.fill(entities, world)
    for msg in problems:
        warn(msg)
    if problems and not lint:
        sys.exit(f"build stopped: {len(problems)} tokens in card text could not be filled (WARN above; atlas/figures.py)")


def hold_to_facts(world: World, entities: dict, lint: bool = False) -> None:
    """M314: facts are fields (atlas/facts.py): a force's arm, number and echelon against its name's wording, each
    honour against its order, a person's party against their party line, each record a card claims and each figure
    its text quotes against the fields. A fault stops the build before entities.json is written; the only faults let
    stand are those named in world/registry/debt.yaml. --lint lists the problems with the rest."""
    problems = facts.errors(world, entities)
    for msg in problems:
        warn(msg)
    if problems and not lint:
        sys.exit(f"build stopped: {len(problems)} facts that are not held as fields, or do not agree with them (WARN above; atlas/facts.py)")


def place_wards(world: World, entities: dict) -> int:
    """M247: each place in a state's city with wards (M238) names the ward it stands in (`ward`), from the ward shapes
    in divisions.geojson, so its card's chain of divisions reaches its district or county. Returns how many."""
    from shapely.geometry import Point, shape  # noqa: PLC0415
    src = OUT / "divisions.geojson"
    wards: dict[str, list] = {}
    if src.exists():
        for f in json.loads(src.read_text(encoding="utf-8"))["features"]:
            did = (f.get("properties") or {}).get("id")
            if did and world.is_ward(did) and f.get("geometry"):
                wards.setdefault(world.divisions[did]["parent"], []).append((did, shape(f["geometry"])))
    n = 0
    for e in entities.values():
        if e.get("kind") != "place":
            continue
        e.pop("ward", None)
        at = next((a for a in e.get("ancestors") or [] if a in wards), None)
        if not at or not e.get("center"):
            continue
        pt = Point(e["center"])
        hit = next((did for did, g in wards[at] if g.contains(pt)), None) or min(wards[at], key=lambda w: w[1].distance(pt))[0]
        e["ward"] = hit
        n += 1
    return n


# keys the post-merge steps (economy, politics) write onto entities; --text clears them before running those again
ANNOTATED_KEYS = ("economy", "demographics", "council", "legislature", "election", "government", "offices", "leadership",
                  "garrisons", "companies", "operated_by")


def slim(e: dict) -> dict:
    """An entity as the site reads it: without the keys only the build reads (each kind's `inputs`). Every other key
    of a card is written on every card alike (from 2026-12-23 to M315 the city streets went without `source` and
    `status` to save room; the user lifted that limit, and a street is a card like any other)."""
    return {k: v for k, v in e.items() if k not in BUILD_ONLY_KEYS}


def write_entities(entities: dict) -> None:
    """entities.json, as slim() leaves each entity, its keys in the order of its kind's definition (then any other by
    name): the two builds assemble a card in different orders, and are held to the same bytes."""
    orders = {k: schema.key_order(k) for k in schema.kinds()}

    def ordered(e: dict) -> dict:
        place = orders.get(e.get("kind"), {})
        return {k: e[k] for k in sorted(e, key=lambda k: (place.get(k, len(place)), k))}
    out = {eid: ordered(slim(e)) for eid, e in entities.items()}
    tmp = OUT / "entities.json.tmp"  # written whole, then swapped in: a failure leaves the last good file
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    tmp.replace(OUT / "entities.json")


def region_worker(name: str, fresh: bool, stale_ok: bool):
    """Build one region (or find it in .cache) in its own process; returns its cache folder and how it was got."""
    common.LOG_TAG = f"{name} "
    world = World()
    spec = next(s for s in world.generators if s["_region"] == name)
    inputs = {**world.region_sources(spec), "dem_zooms": list(zoom_range(world.generators)),  # set by the finest region
              # the region builds on base_entities, which lives here and not in atlas/
              "base_code": inspect.getsource(base_entities) + repr(BUILD_ONLY_KEYS)}
    def compute(folder: Path) -> dict:
        common.WARNINGS.clear()
        sites.PLACEMENT.clear()
        result = build_region(world, spec, base_entities(world), folder / "dem", not fresh)
        with open(folder / PLACEMENT_FILE, "wb") as f:  # what each district's sites were laid out against
            pickle.dump(sites.PLACEMENT, f, protocol=pickle.HIGHEST_PROTOCOL)
        (folder / WARNINGS_FILE).write_text(json.dumps(common.WARNINGS, ensure_ascii=False), encoding="utf-8")
        return result

    try:
        return cache.region(name, inputs, compute, enabled=not fresh, stale_ok=stale_ok)
    except Exception:
        log("FAILED\n" + traceback.format_exc())
        raise


def overlapping_territories(results: list[dict]) -> list[str]:
    """Pairs of regions whose generated land overlaps (frames may overlap at sea, land may not)."""
    land = [(r["region"]["id"], shape(next(f["geometry"] for f in r["layers"]["divisions"] if f["id"] == r["region"]["id"])))
            for r in results]
    return [f"{a} / {b}" for i, (a, pa) in enumerate(land) for b, pb in land[i + 1:] if pa.intersection(pb).area > 1e-6]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="validate the world sources and stop")
    ap.add_argument("--lint", action="store_true",
                    help="--check, then every card check a build runs at its end (forces, people, orders, insignia, "
                         "conflicts), as a dry run in seconds; exits 1 on any problem")
    ap.add_argument("--text", action="store_true",
                    help="refresh everything a build does after the regions (card text, economy, elections, forces, "
                         "people, orders, conflicts) in the last build, without rebuilding regions (seconds)")
    ap.add_argument("--fresh", action="store_true", help="ignore cached stages and regions and recompute everything")
    ap.add_argument("--only", nargs="+", metavar="REGION", help="rebuild only these regions (a generator's name: world/generator/<name>.yaml)")
    ap.add_argument("--jobs", type=int, default=min(os.cpu_count() or 4, 8),
                    help="regions built at once, one process each (default: one per core, at most 8)")
    args = ap.parse_args()
    world = World()
    errors = world.validate()
    names = {s["_region"] for s in world.generators}
    errors += [f"--only {n}: no world/generator/{n}.yaml" for n in args.only or () if n not in names]
    if errors:
        print("Source validation failed:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    log(f"sources ok: {len(world.divisions)} divisions, {len(world.features)} features, {len(world.routes)} routes, "
        f"{len(world.railways)} railways, {len(world.places)} places")
    if args.check:
        return
    if args.lint:
        problems = lint_checks.source_errors(world)
        refresh_text(world, lint=True)
        problems += common.WARNINGS
        if lint_checks.UNBUILT:
            log(f"{len(lint_checks.UNBUILT)} entities are not in the last build yet: checks of where they stand wait for a build")
        for msg in problems:
            print("  -", msg)
        print(f"lint: {len(problems)} problems" if problems else "lint ok")
        sys.exit(1 if problems else 0)
    if args.text:
        return refresh_text(world)
    base = base_entities(world)
    order = [s["_region"] for s in world.generators]
    # the largest region is started first, so the longest job is not the one left waiting for a free process
    size = {s["_region"]: s["frame"]["size_km"][0] * s["frame"]["size_km"][1] * s["frame"].get("scale", 1) ** 2 for s in world.generators}
    with ProcessPoolExecutor(max_workers=max(1, min(args.jobs, len(order)))) as pool:
        jobs = {n: pool.submit(region_worker, n, args.fresh, bool(args.only) and n not in args.only)
                for n in sorted(order, key=lambda n: -size[n])}
        found = [jobs[n].result() for n in order]
    results, warnings = [], []
    for name, got in zip(order, found):
        if got is None:
            log(f"{name}: WARN not built (not in --only, nothing cached)")
            continue
        folder, how = got
        if how != "built":
            log(f"{name}: {how}" + (" (out of date)" if how == "stale" else ""))
        results.append((cache.load_region(folder), folder))
        kept = folder / WARNINGS_FILE
        warnings += [{"region": name, "message": m} for m in (json.loads(kept.read_text(encoding="utf-8")) if kept.exists() else [])]
    if overlaps := overlapping_territories([r for r, _ in results]):
        print("Regions overlap: " + ", ".join(overlaps))
        sys.exit(1)

    entities = dict(base)
    layers = {k: [] for k in LAYERS}
    zooms = zoom_range(world.generators)
    staging = cache.CACHE_DIR / "dem-merged"  # loose tiles of all regions, packed into one archive below
    if staging.exists():
        shutil.rmtree(staging)
    graph = {"nodes": [], "edges": [], "roads": [], "places": {}}
    for result, folder in results:
        for k, v in result["entities"].items():
            if "_parts" in v and "_parts" in entities.get(k, {}):  # a line crossing between territories
                v = {**v, "_parts": entities[k]["_parts"] + v["_parts"]}
            entities[k] = v
        for k, feats in result["layers"].items():
            layers[k] += feats
        g, n, r = result["graph"], len(graph["nodes"]), len(graph["roads"])
        graph["nodes"] += g["nodes"]
        graph["roads"] += g["roads"]
        graph["edges"] += [[a + n, b + n, length, minutes, ri + r, line] for a, b, length, minutes, ri, line in g["edges"]]
        graph["places"].update({eid: v + n for eid, v in g["places"].items()})
        merge_dem_tiles(folder / "dem", staging, zooms)
        with open(cache.CACHE_DIR / f"candidates-{result['region']['id']}.json", "w", encoding="utf-8") as f:
            json.dump(result["candidates"], f, ensure_ascii=False, indent=1)
    regions = [result["region"] for result, _ in results]
    copy_text(base, entities)
    annotate_states(world, entities)
    merge_crossings(world, entities, layers, graph)
    traffic.annotate(world, entities)
    economy.annotate(world, entities)
    climate.annotate(world, entities, layers["divisions"])
    politics.annotate(world, entities)
    for msg in companies.annotate(world, entities):  # M300
        warn(msg)
    plates.annotate(world, entities)
    for msg in military.annotate(world, entities):
        warn(msg)
    for msg in people.annotate(world, entities):
        warn(msg)
    for msg in orders.annotate(world, entities):
        warn(msg)
    for msg in military.rank_errors(world, entities):
        warn(msg)
    for msg in insignia.build(entities, OUT.parent, world.forces):  # M266: public/insignia/<id>.svg
        warn(msg)
    for msg in conflicts.annotate(entities):  # M268
        warn(msg)
    conflicts.wonder_pictures(entities)  # M308
    dem_bounds = [f(r["frame_bounds"][i] for r in regions) for i, f in enumerate((min, min, max, max))]
    # the old output is set aside while the new one is written, and put back if any step of that fails
    prev = cache.CACHE_DIR / "data.prev"  # not under public/, which the site build copies whole
    shutil.rmtree(prev, ignore_errors=True)
    if OUT.exists():
        OUT.rename(prev)
    OUT.mkdir(parents=True)
    try:
        n, open_water = pack_dem_tiles(staging, OUT / DEM_ARCHIVE, dem_bounds, zooms)
        shutil.rmtree(staging)
        log(f"  {n} terrain tiles to zoom {zooms[-1]} in {DEM_ARCHIVE} ({open_water} open water, "
            f"{(OUT / DEM_ARCHIVE).stat().st_size / 1e6:.0f} MB)")
        for name, feats in layers.items():
            write_geojson(f"{name}.geojson", feats)
        with open(OUT / "graph.json", "w", encoding="utf-8") as f:
            f.write(json.dumps(graph, separators=(",", ":")))
        # M312: on the layers as just written, the files --text reads too, so both builds settle on the same shapes
        settle_belonging(world, base, entities)
        fill_figures(world, entities)
        log(f"{thumbs.build(entities, OUT.parent)} portrait thumbnails drawn")  # M312: public/portraits/thumb/<id>.webp
        log(f"{place_wards(world, entities)} places placed in their wards")
        hold_to_facts(world, entities)
        hold_to_schema(world, entities)
        write_entities(entities)
        log(f"{military.write_zones(entities, OUT)} defence zones")
        manifest = {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "planet": world.planet,
            "regions": traits.write_regions(world, entities, regions),  # with each region's traits (M315): key, names, states
            "dem": {"url": DEM_ARCHIVE, "encoding": "terrarium", "tileSize": TILE_PX, "minzoom": zooms.start, "maxzoom": zooms[-1],
                    "bounds": dem_bounds},
            "layers": sorted(layers),
        }
        with open(OUT / "manifest.json", "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
        warnings += [{"region": "", "message": m} for m in common.WARNINGS]  # after the merge (crossings)
        with open(OUT / WARNINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(warnings, f, ensure_ascii=False, indent=1)
    except BaseException:
        shutil.rmtree(OUT, ignore_errors=True)
        if prev.exists():
            prev.rename(OUT)
        raise
    shutil.rmtree(prev, ignore_errors=True)
    if warnings:
        log(f"{len(warnings)} build warnings (verify.py fails until they are fixed):")
        for w in warnings:
            log(f"  {w['region'] or 'merge'}: {w['message']}")
    log("done")


if __name__ == "__main__":
    main()
