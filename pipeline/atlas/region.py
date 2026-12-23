"""One generated region: terrain, divisions, hydrology, land cover, cities, transport and export."""
from __future__ import annotations

import copy
import hashlib
import math
import re
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import shapely
from scipy import ndimage
from shapely import affinity
from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import nearest_points, substring

from . import coast, engineering, landcover, relief, streets
from .cache import stage
from .dem_tiles import SEA_LEVEL_M, cached_dem_tiles, zoom_range
from .divisions import drop_footholds, label_pole, partition, pole_of_inaccessibility, refit_coasts, refit_district_coasts
from .grid import Frame, Grid, block_reduce, chaikin, line_length_km, polyline_distance
from .hydro import Drainage
from .noise import grid_noise
from .terrain import drainage_surface, elevation, land_mask
from .network import ROAD_RANK, build_graph
from .transport import Router
from .vectorize import point_lonlat, polygonize_labels, to_lonlat
from .world import FACILITY_LAYOUTS, MILITARY_VARIANTS, RUNWAY_LAYOUTS, SEGMENTED_NETWORKS, STATE_UNITS, World
from .common import (BUILDING_MINZOOM, STREET_MINZOOM, bbox_lonlat, derived_id, drawn_along, feature, fill_undrawn, log, owned_runs, place_offset, run_positions,
                     place_name, undrawn_steps, smooth_line, smooth_pinned, tile_minzoom, warn)
from .sites import SEA_BRIDGE_HALF_WIDTH_KM, landmark_sites
from .city import UNSETTLED, bare_name, build_buildings, build_metro, build_streets, rail_station_names
from .routes import PORTAL, cross_part, fold_ring, join_leg, land_cell, rail_standard, route_railways, route_segments, stops_here

LAYERS = ("divisions", "labels", "places", "landcover", "water", "coast", "glaciers", "rivers", "rivers-named", "ridges", "roads",
          "route-shared", "streets", "streets-named", "buildings", "parks", "skyways", "landmarks", "rail", "stations", "bathymetry")
SKYWAY_LINK_KM = 0.6  # a landmark this close to a skyway is joined to it by a short bridge
RIVER_GAP_MIN_KM2 = 60  # streets leave a gap along named rivers and streams draining at least this much (km²)


# How far a route terminus reaches to join the network: expressway to expressway, else to any road.
JOIN_MOTORWAY_KM = 20
JOIN_ROAD_KM = 5
JOIN_HOOK_COS = math.cos(math.radians(120))  # ... but not by turning back more than this on its way in
LINE_JOIN_KM = 10  # a given line's end farther than this from the routed path is routed to its from/to stop instead
ACCESS_KM = 0.5  # a sited facility farther than this (real km) from every road and street gets an access road
ACCESS_REACH_KM = 60  # ... to the nearest road within this distance (real km)
SPUR_REACH_KM = 400  # a spur (ends_at_network) searches this far (real km) for the route it joins
# Bays and fjords this large (real km²) and capes this prominent (real km) are labelled from lower zooms.
MAJOR_LANDFORM_KM2 = 200
MAJOR_CAPE_KM = 12
MAJOR_PEAK_PROMINENCE_M = 450


# Roads are laid in the order of their series and number, the owner (docs/codes.md) left out: the order the
# roads were laid in before the codes changed (M171), so no road moves.
OWNER_PREFIX = re.compile(r"^(?:[A-Z]{3}|[A-R]\d\d[A-Z])-(?=[A-Z])")


def series_key(ref: str) -> str:
    return OWNER_PREFIX.sub("", ref)


def check_expectations(expect: dict, entities: dict) -> list[str]:
    """Report whether the generated geography matches the facts the setting requires; returns the failures."""
    failed = []

    def report(ok: bool, what: str):
        log(f"  {'ok  ' if ok else 'FAIL'} {what}")
        if not ok:
            failed.append(what)

    if "longest_river" in expect:
        rivers = {eid: e["stats"]["length_km"] for eid, e in entities.items()
                  if e.get("subtype") == "river" and e.get("stats", {}).get("length_km")}
        want = expect["longest_river"]
        top = max(rivers, key=rivers.get) if rivers else None
        detail = ", ".join(f"{entities[k]['names']['zh']} {v:.0f} km" for k, v in sorted(rivers.items(), key=lambda kv: -kv[1]))
        report(top == want, f"longest river is {entities[want]['names']['zh']} ({detail})")
    if "largest_cities_by_area" in expect:
        want = expect["largest_cities_by_area"]
        cities = sorted((e for e in entities.values() if e.get("subtype") == "locality" and e.get("stats")),
                        key=lambda e: -e["stats"]["area_km2_mapped"])
        got = [e["id"] for e in cities[: len(want)]]
        detail = ", ".join(f"{e['names']['zh']} {e['stats']['area_km2_mapped']:.0f} km²" for e in cities[: len(want) + 1])
        report(got == want, f"largest cities by area ({detail})")
    return failed


def district_directions(layout: dict, districts: list[dict], district_city: list[int]) -> dict[str, list[float]]:
    """layout.districts, with a direction filled in for districts that have none (e.g. just imported):
    the middle of the widest gap between their siblings' directions."""
    dirs = {k: list(v) for k, v in layout.get("districts", {}).items()}
    for ci in sorted(set(district_city)):
        sib = [d["id"] for d, c in zip(districts, district_city) if c == ci]
        known = [math.atan2(dirs[s][1], dirs[s][0]) for s in sib if s in dirs]
        for s in sib:
            if s in dirs:
                continue
            if len(sib) == 1:
                dirs[s] = [0.0, 0.0]
                continue
            if not known:
                ang = 0.0
            else:
                ks = sorted(known)
                gaps = [((ks[(i + 1) % len(ks)] - a) % (2 * math.pi) or 2 * math.pi, a) for i, a in enumerate(ks)]
                width, start = max(gaps)
                ang = start + width / 2
            dirs[s] = [round(0.7 * math.cos(ang), 2), round(0.7 * math.sin(ang), 2)]
            known.append(ang)
            log(f"  {s}: no layout direction, placed at {dirs[s]} (add it to layout.districts to fix)")
    return dirs


def block_upsample(a: np.ndarray, shape) -> np.ndarray:
    f = shape[0] // a.shape[0]
    return np.repeat(np.repeat(a, f, axis=0), f, axis=1)[: shape[0], : shape[1]]


def detect_landforms(world: World, spec: dict, drain: Drainage, land_c: np.ndarray, gc: Grid, frame: Frame,
                     named_rivers: list, dist_r: np.ndarray, g: Grid, districts: list[dict], extra: list[dict]):
    """Find coastal landforms and river mouths, and pair them (and the extra candidates, e.g. peaks)
    with the named entries in world/features.

    Returns ({"matched": [(candidate, feature)], "rivers": [(feature, line, drainage, stem)]}, report);
    the report lists every candidate, named or not, for the naming workflow.
    """
    cp, hp = spec.get("coast", {}), spec["hydrology"]
    args = (land_c, gc.xs, gc.ys, gc.res)
    island_min, mainland = cp.get("island_min_km2", 0.8), cp.get("mainland", True)
    cands = (coast.islands(*args, island_min, mainland)
             + coast.bays(*args, cp.get("bay_close_km", 5), cp.get("bay_min_km2", 15))
             + coast.capes(*args, cp.get("cape_open_km", 2.5), cp.get("cape_min_prominence_km", 2.5), mainland)
             + coast.straits(*args, cp.get("strait_max_gap_km", 4), island_min, mainland)
             + extra)
    landf = land_c.ravel()

    def mouth_of(stem):
        return stem[-1] if landf[stem[-1]] else stem[-2]

    named_mouths = {mouth_of(stem) for *_, stem in named_rivers}
    river_min, estuary_min = hp.get("river_candidate_km2", 150), hp.get("estuary_km2", 600)
    for stem, acc in drain.outlets(min(river_min, estuary_min)):
        my, mx = divmod(mouth_of(stem), gc.nx)
        at = (float(gc.xs[mx]), float(gc.ys[my]))
        if acc >= estuary_min:
            cands.append({"kind": "estuary", "at": at, "metrics": {"drainage_km2": acc}})
        if acc >= river_min and mouth_of(stem) not in named_mouths:
            cy, cx = np.divmod(np.array(stem), gc.nx)
            length = line_length_km(np.column_stack([gc.xs[cx], gc.ys[cy]]))
            cands.append({"kind": "river", "at": at, "stem": stem, "metrics": {"drainage_km2": acc, "length_km": length}})

    entries = [f for f in world.region_features(spec) if f.get("detect")]
    pairs = coast.match(cands, entries, cp.get("match_radius_km", 10))
    matched, rivers = [], []
    for ei, ci in pairs.items():
        c, fe = cands[ci], entries[ei]
        if c["kind"] == "river":
            cy, cx = np.divmod(np.array(c["stem"]), gc.nx)
            rivers.append((fe, smooth_line(np.column_stack([gc.xs[cx], gc.ys[cy]]), 0.35, 3), c["metrics"]["drainage_km2"], c["stem"]))
        else:
            matched.append((c, fe))
    for ei, fe in enumerate(entries):
        if ei not in pairs:
            warn(f"{fe['id']} {fe['names']['zh']}: no {fe['detect']['kind']} found near {fe['detect']['at_km']}")

    _, (ny_, nx_) = ndimage.distance_transform_edt(dist_r < 0, return_indices=True)
    by_candidate = {ci: entries[ei]["id"] for ei, ci in pairs.items()}
    report, unnamed = [], {}
    for ci, c in enumerate(cands):
        iy, ix = g.index_of(*c["at"])
        d = districts[dist_r[ny_[iy, ix], nx_[iy, ix]]]
        c["district"] = d["id"]
        metrics = {}
        for k, v in c["metrics"].items():
            metrics[k] = round(frame.km2(v) if k.endswith("km2") else frame.km(v) if k.endswith("_km") else v, 1)
        report.append({"kind": c["kind"], "at_km": [round(c["at"][0], 1), round(c["at"][1], 1)], "named": by_candidate.get(ci),
                       "district": d["names"]["zh"], "district_id": d["id"], "metrics": metrics})
        if ci not in by_candidate:
            unnamed[c["kind"]] = unnamed.get(c["kind"], 0) + 1
    log(f"  {len(pairs)}/{len(cands)} landforms named" + (f"; unnamed: {unnamed}" if unnamed else ""))
    return {"matched": matched, "rivers": rivers}, report


def lake_raster(g: Grid, center, radius, land, stretch=1.0, angle_deg=0.0):
    """A lobed disc; with `stretch` > 1 drawn out along angle_deg (degrees from east) into a long lake of the
    same area, so a valley lake is a ribbon rather than a round pond."""
    cx, cy = center
    t = math.radians(angle_deg)
    u = ((g.X - cx) * math.cos(t) + (g.Y - cy) * math.sin(t)) / math.sqrt(stretch)
    v = (-(g.X - cx) * math.sin(t) + (g.Y - cy) * math.cos(t)) * math.sqrt(stretch)
    ang = np.arctan2(v, u)
    rr = radius * (1 + 0.28 * np.sin(3 * ang + 1) + 0.14 * np.sin(5 * ang + 2))
    return (np.hypot(u, v) < rr) & land


def lake_field(field: dict | list | None, g: Grid, land, elev, dcoast, dist_r, districts, seed) -> np.ndarray:
    """Unnamed small lakes scattered over low, flat ground in the given districts (tundra lake country):
    `count` lobed discs with radii between radius_km[0] and [1] (design km), most of them small.
    A list holds several such fields, each drawn on its own."""
    out = np.zeros(g.shape, bool)
    if isinstance(field, list):
        for k, f in enumerate(field):
            out |= lake_field(f, g, land, elev, dcoast, dist_r, districts, seed + 1000 * k)
        return out
    if not field:
        return out
    ids = {d["id"]: i for i, d in enumerate(districts)}
    ok = np.isin(dist_r, [ids[d] for d in field["in"]]) & (elev < field.get("max_elev_m", 400)) & (dcoast > field.get("min_coast_km", 2))
    ys, xs = np.nonzero(ok)
    if not len(ys):
        return out
    rng = np.random.default_rng(seed + 61)
    r0, r1 = field["radius_km"]
    for k in rng.choice(len(ys), size=min(field["count"], len(ys)), replace=False):
        r = r0 * (r1 / r0) ** (rng.random() ** 2.2)
        cx, cy = g.xs[xs[k]], g.ys[ys[k]]
        stretch, turn, phase = 1 + 0.9 * rng.random(), rng.random() * np.pi, rng.random() * 6.3
        pad = int(np.ceil(r * stretch * 1.5 / g.res)) + 1
        sy, sx = slice(max(ys[k] - pad, 0), ys[k] + pad + 1), slice(max(xs[k] - pad, 0), xs[k] + pad + 1)
        X, Y = g.X[sy, sx] - cx, g.Y[sy, sx] - cy
        u, v = X * np.cos(turn) + Y * np.sin(turn), -X * np.sin(turn) + Y * np.cos(turn)
        ang = np.arctan2(v, u)
        rr = r * (1 + 0.3 * np.sin(3 * ang + phase) + 0.15 * np.sin(5 * ang + 2 * phase))
        out[sy, sx] |= np.hypot(u / stretch, v) < rr
    return out & land & (dcoast > 1)


def lake_basins(elev, lakes, res, falloff=0.8):
    """Rendered elevation with each lake flat at its shoreline level and the land around it easing down to it,
    so hillshade shows a basin rather than a pit wall."""
    out = elev.copy()
    for _, m in lakes:
        shore = ndimage.binary_dilation(m) & ~m
        if not shore.any():
            continue
        level = float(np.percentile(elev[shore], 10))
        w = np.exp(-((ndimage.distance_transform_edt(~m) * res) / falloff) ** 2)
        out = np.where(m, level, out - np.clip(out - level, 0, None) * w)
    return out


def build_region(world: World, spec: dict, base: dict, dem_dir: Path, use_cache: bool = True) -> dict:
    """Generate one region from the base entities (left unchanged) and write its terrain tiles to dem_dir.

    Returns {region: manifest entry, entities: the entities it adds or changes, layers, graph (its own
    node and road numbering), candidates: landform report}.

    The stages below run in this order on one shared context `x`, each reading what earlier stages left
    there and adding its own results."""
    x = SimpleNamespace(world=world, spec=spec, base=base, dem_dir=dem_dir, use_cache=use_cache)
    for step in (_setup, _partition, _terrain, _vectorise, _hydrology, _wards, _mountains, _land_cover, _landforms, _bathymetry,
                 _streets, _route_roads, _access_roads, _join_route_ends, _railways, _metro, _export_divisions, _export_places,
                 _export_lakes, _export_rivers, _export_ridges, _engineering, _draw_roads, _export_roads, _export_streets,
                 _export_skyways, _export_rail, _road_graph, _export_landforms, _terrain_tiles):
        step(x)
    layers = {
        "divisions": x.div_features, "labels": x.label_features, "places": x.place_features, "landcover": x.landcover_features,
        "water": x.water_features, "coast": x.coast_features, "glaciers": x.glacier_features, "rivers": x.stream_features,
        "rivers-named": x.named_features, "ridges": x.ridge_features, "roads": x.road_features, "route-shared": x.shared_features,
        "streets": x.street_features, "streets-named": x.street_named, "buildings": x.building_features, "parks": x.park_features,
        "skyways": x.skyway_features, "landmarks": x.landmark_features, "rail": x.rail_features, "stations": x.station_features,
        "bathymetry": x.bath_features,
    }
    assert tuple(layers) == LAYERS
    changed = {k: v for k, v in x.entities.items() if base.get(k) != v}
    return {"region": x.meta, "entities": changed, "layers": layers, "graph": x.graph, "candidates": x.candidate_report}


def _setup(x: SimpleNamespace) -> None:
    """The region's frame and grids, its territory, top divisions (cities or states) and their districts."""
    world, spec = x.world, x.spec
    x.entities = copy.deepcopy(x.base)
    x.graph = {"nodes": [], "edges": [], "roads": [], "places": {}}
    x.seed = spec["seed"]
    x.frame = frame = Frame(spec["frame"]["origin_lonlat"], spec["frame"]["size_km"], spec["frame"].get("scale", 1.0))
    x.s = frame.scale
    noise_h = spec["frame"].get("noise_height_km")
    x.g = Grid(spec["frame"]["size_km"], spec["frame"]["resolution_km"], noise_h)
    x.gc = Grid(spec["frame"]["size_km"], spec["frame"]["resolution_km"] * 2, noise_h)
    x.gr = Grid(spec["frame"]["size_km"], spec["frame"]["resolution_km"] * 4, noise_h)
    x.layout = layout = spec["layout"]

    x.territory = territory = world.region_root(spec)
    x.in_territory = [territory["id"], *world.ancestors(territory["id"])]  # an island root has no ancestors
    x.cities = cities = world.region_units(spec)
    districts, district_city = [], []
    added = layout.get("added_districts", [])
    for ci, c in enumerate(cities):
        for d in sorted(world.children(c["id"]), key=lambda d: d["codes"]["admin"]):
            if d["id"] not in added:
                districts.append(d)
                district_city.append(ci)
    # districts split off after the territory was laid out go last, so every other district keeps its
    # index, which seeds its buildings and the order its streets are named in
    for did in added:
        districts.append(world.divisions[did])
        district_city.append(next(ci for ci, c in enumerate(cities) if c["id"] == world.divisions[did]["parent"]))
    x.districts, x.district_city = districts, district_city
    x.city_index = {c["id"]: ci for ci, c in enumerate(cities)}
    # layout.area_targets: the area a unit is laid out for, where it differs from the area it records (the area
    # drawn): a unit whose recorded area was set to its drawn one keeps its old target, so the layout stays put
    targets = layout.get("area_targets", {})
    x.target_area = target_area = lambda d: targets.get(d["id"], d["area_km2"])
    x.total_area = sum(target_area(c) for c in cities) / frame.km2(1.0)
    x.dirs = district_directions(layout, districts, district_city)


def _partition(x: SimpleNamespace) -> None:
    """The land and its division among the cities, then each city's among its districts (cached)."""
    spec, seed, g, frame, layout, territory = x.spec, x.seed, x.g, x.frame, x.layout, x.territory
    cities, districts, district_city, dirs, total_area = x.cities, x.districts, x.district_city, x.dirs, x.total_area

    def land_and_partition():
        log(f"{territory['names']['en']}: land")
        land = land_mask(spec, seed, g, total_area)
        log("partitioning divisions")
        warp = layout.get("boundary_warp_km", 4)
        wx = g.X + warp * grid_noise(seed + 101, 30, 5, 0.5, g)
        wy = g.Y + warp * grid_noise(seed + 202, 30, 5, 0.5, g)
        anchors = [layout["cities"][c["id"]] for c in cities]
        anchored = layout.get("anchored", False)
        claims = layout.get("islands", {})
        claims_first = layout.get("claims_first", False)
        # a city claims its districts' islands, and islands it shares among its districts (city_islands)
        city_claims = [[p for i, d in enumerate(districts) if district_city[i] == ci for p in claims.get(d["id"], [])]
                       + layout.get("city_islands", {}).get(c["id"], []) for ci, c in enumerate(cities)]
        # zones are drawn after real places; their edges wander a tenth as far as diagram edges, which
        # is about a kilometre and keeps narrow necks of a zone (the bay flats) whole; an exact zone's
        # edges follow its polygon pixel for pixel, and a whole zone is its division, no more, no less
        zx, zy = g.X + 0.1 * (wx - g.X), g.Y + 0.1 * (wy - g.Y)

        def zone(did):
            z = layout.get("zones", {}).get(did)
            if z is None:
                return None
            z = z if isinstance(z, dict) else {"path": z}
            poly = shapely.Polygon(z["path"])
            px, py = (g.X, g.Y) if z.get("exact") else (zx, zy)
            return shapely.contains_xy(poly, px, py), bool(z.get("whole"))

        city_r, _, land = partition(land, wx, wy, anchors, [x.target_area(c) for c in cities], g.cell, anchored=anchored,
                                    claims=city_claims, claims_first=claims_first, zones=[zone(c["id"]) for c in cities])
        dist_r = np.full(g.shape, -1)
        dist_errs = np.zeros(len(districts))
        dist_seeds = [None] * len(districts)
        for ci, c in enumerate(cities):
            idx = [i for i, dc in enumerate(district_city) if dc == ci]
            cmask = city_r == ci
            ax, ay = anchors[ci]
            r = 0.42 * math.sqrt(x.target_area(c)) / frame.km(1.0)
            seeds = [(ax + r * dirs[districts[i]["id"]][0], ay + r * dirs[districts[i]["id"]][1]) for i in idx]
            for i, sd in zip(idx, seeds):
                dist_seeds[i] = sd
            sub, err, fitted = partition(cmask, wx, wy, seeds, [x.target_area(districts[i]) for i in idx], g.cell, sea=~land,
                                         anchored=anchored, claims=[claims.get(districts[i]["id"], []) for i in idx],
                                         claims_first=claims_first, zones=[zone(districts[i]["id"]) for i in idx])
            land = (land & ~cmask) | fitted
            city_r[cmask & ~fitted] = -1
            city_r[fitted] = ci
            for k, i in enumerate(idx):
                dist_r[sub == k] = i
                dist_errs[i] = err[k]
        # M237: footholds on a neighbour's land go to the neighbour; a city left holding only islands makes up its area
        # on its own coast. The seats (anchors, district seeds) are never footholds.
        px = lambda p: (min(max(int(p[1] / g.res), 0), g.shape[0] - 1), min(max(int(p[0] / g.res), 0), g.shape[1] - 1))
        before = np.bincount(city_r[land & (city_r >= 0)], minlength=len(cities))
        dbefore = np.bincount(dist_r[land & (dist_r >= 0)], minlength=len(districts))
        laid_out = dist_r.copy()  # the districts as laid out, before the pass: the towns keep their places from it
        city_r, dist_r = drop_footholds(city_r, dist_r, district_city, [px(a) for a in anchors], [px(sd) for sd in dist_seeds],
                                        claimed=[px(p) for pts in claims.values() for p in pts])
        after = np.bincount(city_r[land & (city_r >= 0)], minlength=len(cities))
        dafter = np.bincount(dist_r[land & (dist_r >= 0)], minlength=len(districts))
        changed = set(np.flatnonzero(before != after).tolist())
        if changed:
            city_r, dist_r, land = refit_coasts(city_r, dist_r, land, [x.target_area(c) for c in cities], g.cell, changed,
                                                [px(a) for a in anchors])
        dchanged = set(np.flatnonzero(dbefore != dafter).tolist())
        if dchanged:
            city_r, dist_r, land = refit_district_coasts(city_r, dist_r, land, [x.target_area(d) for d in districts], district_city,
                                                         g.cell, dchanged, [px(sd) for sd in dist_seeds])
        return land, city_r, dist_r, dist_errs, laid_out

    stage_inputs = {"spec": {k: spec.get(k) for k in ("seed", "frame", "land", "layout")}, "dirs": dirs,
                    "areas": [(d["id"], x.target_area(d)) for d in cities + districts]}
    x.land, x.city_r, x.dist_r, x.dist_errs, x.laid_out = stage(f"partition-{territory['id']}", stage_inputs, land_and_partition,
                                                    ("divisions", "terrain", "noise", "grid", "region"), x.use_cache)


def _terrain(x: SimpleNamespace) -> None:
    """How closely the divisions fit their areas; elevation, the district centres, lakes and ponds."""
    spec, seed, g, frame, territory = x.spec, x.seed, x.g, x.frame, x.territory
    cities, districts, district_city = x.cities, x.districts, x.district_city
    land, city_r, dist_r, dist_errs = x.land, x.city_r, x.dist_r, x.dist_errs
    log(f"{territory['names']['en']}: terrain")
    city_t = np.array([x.target_area(c) for c in cities], float)
    city_t *= land.sum() * g.cell / city_t.sum()
    city_err = np.abs(np.bincount(city_r[land], minlength=len(cities)) * g.cell - city_t) / city_t
    x.city_err, x.dist_err = city_err, dist_err = float(city_err.max()), float(dist_errs.max())
    worst = ", ".join(f"{districts[i]['names']['zh']} {dist_errs[i] * 100:.1f}%" for i in np.argsort(-dist_errs)[:3])
    log(f"  max area deviation: cities {city_err * 100:.2f}%, districts {dist_err * 100:.2f}% ({worst})")
    x.elev, x.dcoast = elev, dcoast = elevation(spec, seed, g, land)

    # a district's centre (its town) as laid out before the foothold pass (M237), where that point is still its own, so
    # giving up or taking back a foothold never moves a town, its sites or the roads to it
    def centre(i):
        p = pole_of_inaccessibility(x.laid_out == i, g.xs, g.ys)
        iy, ix = min(max(int(p[1] / g.res), 0), g.shape[0] - 1), min(max(int(p[0] / g.res), 0), g.shape[1] - 1)
        return p if dist_r[iy, ix] == i else pole_of_inaccessibility(dist_r == i, g.xs, g.ys)
    x.poles = poles = [centre(i) for i in range(len(districts))]
    x.core = [max((i for i, dc in enumerate(district_city) if dc == ci), key=lambda i: districts[i]["population"]) for ci in range(len(cities))]

    lakes = []
    for lk in spec.get("hydrology", {}).get("lakes", []):
        di = next(i for i, d in enumerate(districts) if d["id"] == lk["in"])
        dx, dy = lk.get("offset_km", (0, 0))
        # at: a fixed spot in design km, for a lake drawn after a real outline
        at = lk.get("at") or (poles[di][0] + dx / frame.scale, poles[di][1] + dy / frame.scale)
        m = lake_raster(g, at, lk["radius_km"], land, lk.get("stretch", 1.0), lk.get("angle_deg", 0.0))
        lakes.append((lk["feature"], m))
    water = np.zeros(g.shape, bool)
    for _, m in lakes:
        water |= m
    pond_mask = lake_field(spec.get("hydrology", {}).get("lake_field"), g, land, elev, dcoast, dist_r, districts, seed) & ~water
    water |= pond_mask
    lake_named = [(fid, p) for fid, m in lakes if (p := polygonize_labels(np.where(m, 0, -1), g.res).get(0)) is not None]
    ponds = polygonize_labels(np.where(pond_mask, 0, -1), g.res).get(0) if pond_mask.any() else None
    lake_polys = [p for _, p in lake_named] + ([ponds] if ponds is not None else [])
    lake_union = shapely.union_all(lake_polys) if lake_polys else None
    x.lakes, x.water, x.lake_named, x.ponds, x.lake_polys = lakes, water, lake_named, ponds, lake_polys

    def on_land(line):
        """The part of a river drawn on the map: lakes cover it."""
        return line if lake_union is None else line.difference(lake_union)
    x.on_land = on_land


def _spread_seeds(seeds, areas, mask, g):
    """Ward seeds on the city's land and apart: a seed off the land moves to the nearest land pixel, and one too near an
    earlier seed (closer than half the smaller ward's equivalent radius) moves to the free land nearest where it was,
    so two wards never grow from one spot and none is left without land."""
    ys, xs = np.nonzero(mask)
    px, py = g.xs[xs], g.ys[ys]
    out = []
    for (sx, sy), a in zip(seeds, areas):
        d2 = (px - sx) ** 2 + (py - sy) ** 2
        ok = np.ones(len(px), bool)
        for (ox, oy), oa in out:
            ok &= (px - ox) ** 2 + (py - oy) ** 2 >= (0.5 * math.sqrt(min(a, oa) / math.pi)) ** 2
        k = int(np.argmin(np.where(ok, d2, np.inf))) if ok.any() else int(np.argmin(d2))
        out.append(((float(px[k]), float(py[k])), a))
    return [p for p, _ in out]


def _merge_strays(sub, cmask, n):
    """In place: a ward's pieces other than its largest, where they border a sibling ward, go to that sibling."""
    for j in range(n):
        comp, m = ndimage.label(sub == j)
        if m < 2:
            continue
        sizes = np.bincount(comp.ravel())
        main = 1 + int(np.argmax(sizes[1:]))
        for k in range(1, m + 1):
            if k == main:
                continue
            piece = comp == k
            near = ndimage.binary_dilation(piece, iterations=2) & ~piece & cmask
            nb = sub[near]
            nb = nb[(nb >= 0) & (nb != j)]
            if nb.size:
                sub[piece] = int(np.bincount(nb).argmax())


def _settle_wards(sub, cmask, seeds, targets, g, wx=None, wy=None):
    """A ward split's last pass: a ward with under half its area takes the land nearest its seed from wards with room to
    spare; each ward's stray pieces beside a sibling go to that sibling (M237); then wards trade border pixels, a short
    one taking from neighbours over their area and one over by a quarter giving to its least-filled neighbour; and the
    strays the trading cut off go to their neighbours again."""
    sub = sub.copy()
    n = len(targets)
    # distances in the split's own wandering coordinates, so land taken or given by distance makes no circle
    WX = g.X if wx is None else wx
    WY = g.Y if wy is None else wy
    scale = cmask.sum() * g.cell / sum(targets)
    want = np.array([t * scale / g.cell for t in targets])
    ys, xs = np.nonzero(cmask)
    for j in np.argsort(want):
        have = np.bincount(sub[cmask], minlength=n)
        if have[j] >= 0.5 * want[j]:
            continue
        sx, sy = seeds[j]
        order = np.argsort((WX[ys, xs] - sx) ** 2 + (WY[ys, xs] - sy) ** 2)
        need = int(want[j] - have[j])
        for k in order:
            if need <= 0:
                break
            o = sub[ys[k], xs[k]]
            if o == j or o < 0 or have[o] - 1 < 0.9 * want[o]:
                continue
            sub[ys[k], xs[k]] = j
            have[o] -= 1
            have[j] += 1
            need -= 1
    _merge_strays(sub, cmask, n)
    # then trade along shared borders: a ward short of nine tenths of its area takes border pixels from neighbours
    # over theirs, nearest its seed first, until it has its area or no neighbour has any to spare
    for _ in range(80):
        have = np.bincount(sub[cmask], minlength=n)
        moved = False
        for j in np.argsort(have / want):
            need = int(want[j] - have[j])
            if need <= 0.1 * want[j]:
                continue
            over = have > want
            cand = ndimage.binary_dilation(sub == j) & cmask & (sub >= 0) & (sub != j)
            cand &= over[np.maximum(sub, 0)]
            cy, cx = np.nonzero(cand)
            if not len(cy):
                continue
            sx, sy = seeds[j]
            pick = np.argsort((WX[cy, cx] - sx) ** 2 + (WY[cy, cx] - sy) ** 2)[: max(1, min(need, len(cy) // 2 + 1))]
            for k in pick:
                o = sub[cy[k], cx[k]]
                if have[o] - 1 >= want[o]:
                    sub[cy[k], cx[k]] = j
                    have[o] -= 1
                    have[j] += 1
                    moved = True
        # and the other way: a ward over its area by a quarter hands its border pixels farthest from its seed to the
        # neighbour least filled against its own area
        for j in np.argsort(-have / want):
            extra = int(have[j] - want[j])
            if extra <= 0.25 * want[j]:
                break
            mine = sub == j
            edge = mine & ndimage.binary_dilation(cmask & (sub >= 0) & ~mine)
            ey, ex = np.nonzero(edge)
            if not len(ey):
                continue
            sx, sy = seeds[j]
            far = np.argsort(-((WX[ey, ex] - sx) ** 2 + (WY[ey, ex] - sy) ** 2))[: max(1, min(extra, len(ey) // 2 + 1))]
            for k in far:
                y, x = ey[k], ex[k]
                around = sub[max(y - 1, 0): y + 2, max(x - 1, 0): x + 2].ravel()
                around = around[(around >= 0) & (around != j)]
                if not len(around):
                    continue
                to = int(min(set(around.tolist()), key=lambda o: have[o] / want[o]))
                if have[to] / want[to] < have[j] / want[j]:
                    sub[y, x] = to
                    have[j] -= 1
                    have[to] += 1
                    moved = True
        if not moved:
            break
    _merge_strays(sub, cmask, n)
    return sub


def _wards(x: SimpleNamespace) -> None:
    """M238: the districts (wards) of a city that is the last level the layout draws, a state's city on Vedra and
    Ranova, split from the city's drawn land once its town has its place (after the port towns move), so the city,
    its streets and sites stay as they were. layout.wards: each ward's seed, from the town in units of the city's
    equivalent radius (cached)."""
    world, spec, seed, g, layout, districts, dist_r, land, poles = x.world, x.spec, x.seed, x.g, x.layout, x.districts, x.dist_r, x.land, x.poles
    x.wards, x.ward_city, x.ward_r, x.ward_polys = wards, ward_city, _, _ = [], [], np.full(g.shape, -1), []
    for i, d in enumerate(districts):
        for w in sorted(world.children(d["id"]), key=lambda w: w["codes"]["admin"]):
            wards.append(w)
            ward_city.append(i)
    if not wards:
        return
    offsets = layout.get("wards", {})

    def split():
        # a ward's border wanders twice as far as a city's, at a finer scale, so a county grown from its seed is no disc
        warp = 2 * layout.get("boundary_warp_km", 4)
        wx = g.X + warp * grid_noise(seed + 303, 15, 5, 0.5, g) + 3 * grid_noise(seed + 505, 5, 3, 0.5, g)
        wy = g.Y + warp * grid_noise(seed + 404, 15, 5, 0.5, g) + 3 * grid_noise(seed + 606, 5, 3, 0.5, g)
        out = np.full(g.shape, -1)
        for i in sorted(set(ward_city)):
            idx = [k for k, c in enumerate(ward_city) if c == i]
            cmask = (dist_r == i) & land
            r = math.sqrt(cmask.sum() * g.cell / math.pi)
            cx, cy = poles[i]
            seeds = [(cx + r * offsets.get(wards[k]["id"], (0.0, 0.0))[0], cy + r * offsets.get(wards[k]["id"], (0.0, 0.0))[1]) for k in idx]
            seeds = _spread_seeds(seeds, [wards[k]["area_km2"] for k in idx], cmask, g)
            # no coast is moved: a ward short of its area takes it from its neighbours, never from the sea
            targets = [wards[k]["area_km2"] for k in idx]
            sub, _, _ = partition(cmask, wx, wy, seeds, targets, g.cell, sea=np.zeros(g.shape, bool), anchored=True)
            hole = cmask & (sub < 0)
            if hole.any():  # land an island fit gave up: the nearest ward's
                _, (iy, ix) = ndimage.distance_transform_edt(~(cmask & (sub >= 0)), return_indices=True)
                sub[hole] = sub[iy, ix][hole]
            sub = _settle_wards(sub, cmask, seeds, targets, g, wx, wy)
            for j, k in enumerate(idx):
                out[cmask & (sub == j)] = k
        return out

    inputs = {"wards": [(w["id"], ward_city[k], w["area_km2"], offsets.get(w["id"])) for k, w in enumerate(wards)],
              "spec": {k: spec.get(k) for k in ("seed", "frame", "land")}, "warp": 2 * layout.get("boundary_warp_km", 4),
              "cities": hashlib.sha1(dist_r.tobytes() + land.tobytes()).hexdigest()}
    x.ward_r = stage(f"wards-{x.territory['id']}", (inputs, [list(map(float, p)) for p in poles]), split, ("divisions", "region"), x.use_cache)
    # a ward's shape is cut to its city's, so the city's line and its wards' outer edges are one line
    polys = polygonize_labels(x.ward_r, g.res)
    for k in range(len(wards)):  # a ward boxed in by its neighbours can drop out of the shared arcs: draw it alone
        if k not in polys and (x.ward_r == k).any():
            polys[k] = polygonize_labels(np.where(x.ward_r == k, 0, -1), g.res).get(0)
            if polys[k] is None:  # and a few odd shapes come out of no arcs at all: its pixel squares, rounded off
                ys, xs = np.nonzero(x.ward_r == k)
                sq = shapely.union_all(shapely.box(xs * g.res, ys * g.res, (xs + 1) * g.res, (ys + 1) * g.res))
                polys[k] = sq.buffer(0.3 * g.res).buffer(-0.3 * g.res)
    polys = {k: v for k, v in polys.items() if v is not None}
    def clip(k):  # a ward of a few pixels at the city's edge can fall outside the smoothed outline: keep it unclipped
        if k not in polys:
            return shapely.Polygon()
        cut = polys[k].intersection(x.dist_polys[ward_city[k]])
        cut = cut if cut.area > 0.2 * polys[k].area else polys[k]
        # slivers the clip leaves along the city's outline (under two pixels) are not land of the ward's own
        parts = [p for p in getattr(cut, "geoms", [cut]) if p.geom_type == "Polygon" and p.area >= 2 * g.cell]
        return shapely.union_all(parts) if parts else cut
    x.ward_polys = [clip(k) for k in range(len(wards))]


def _vectorise(x: SimpleNamespace) -> None:
    g, cities, district_city, dist_r = x.g, x.cities, x.district_city, x.dist_r
    log("vectorising boundaries")
    x.dist_polys = dist_polys = polygonize_labels(dist_r, g.res)
    x.city_polys = city_polys = [shapely.union_all([dist_polys[i] for i, dc in enumerate(district_city) if dc == ci]) for ci in range(len(cities))]
    x.terr_poly = shapely.union_all(city_polys)


def _hydrology(x: SimpleNamespace) -> None:
    """Streams and the named rivers; port towns and fixed town centres move the district centres."""
    world, spec, seed, g, gc, frame, layout = x.world, x.spec, x.seed, x.g, x.gc, x.frame, x.layout
    districts, city_index, land, city_r, dist_r, elev, dcoast = x.districts, x.city_index, x.land, x.city_r, x.dist_r, x.elev, x.dcoast
    poles, water, on_land = x.poles, x.water, x.on_land
    log("hydrology")
    x.land_c = land_c = block_reduce(land, 2, "mode_bool")
    x.elev_c = elev_c = block_reduce(elev, 2, "mean")
    x.drain = drain = Drainage(drainage_surface(elev_c, seed, gc, land_c), land_c, gc.cell)
    min_km2 = spec["hydrology"]["river_min_drainage_km2"]
    stream_features, stream_lines = [], []
    for chain, acc in drain.river_chains(min_km2):
        cy, cx = np.divmod(np.array(chain), gc.nx)
        line = smooth_line(np.column_stack([gc.xs[cx], gc.ys[cy]]), 0.35, 3)
        if not (shown := on_land(line)).is_empty:
            stream_features.append(feature(to_lonlat(shown, frame), {"magnitude": round(acc, 1)}))
        stream_lines.append((line, acc))
    x.stream_features, x.stream_lines = stream_features, stream_lines
    x.named_rivers = named_rivers = []
    for nr in spec["hydrology"].get("named_rivers", []):
        if nr["through"] in city_index:
            region_mask = city_r == city_index[nr["through"]]
        else:
            region_mask = dist_r == next(i for i, d in enumerate(districts) if d["id"] == nr["through"])
        through = block_reduce(region_mask, 2, "mean") > 0.5
        stem = drain.main_stem(through, min_km2, frozenset(c for *_, s in named_rivers for c in s))
        if not stem:
            continue
        cy, cx = np.divmod(np.array(stem), gc.nx)
        line = smooth_line(np.column_stack([gc.xs[cx], gc.ys[cy]]), 0.35, 3)
        fe = world.features[nr["feature"]]
        mouth_acc = float(drain.acc.ravel()[stem[-2]])
        named_rivers.append((fe, line, mouth_acc, stem))

    # Port towns: the district centre (and so the town) moves to the coast, 1.7–3 real km inland,
    # next to the mouth of the named river, the named landform, or else the stretch of coast
    # nearest the inland centre.
    mouths = {fe["id"]: line.coords[-1] for fe, line, _, _ in named_rivers}
    for did, toward in layout.get("coastal", {}).items():
        i = next(k for k, d in enumerate(districts) if d["id"] == did)
        tx, ty = mouths.get(toward) or (world.features[toward]["detect"]["at_km"] if toward else poles[i])
        cy_, cx_ = np.nonzero((dist_r == i) & land & ~water & (dcoast >= 0.6) & (dcoast <= 1.1))
        if len(cx_):
            k = int(np.argmin((g.xs[cx_] - tx) ** 2 + (g.ys[cy_] - ty) ** 2))
            poles[i] = (float(g.xs[cx_[k]]), float(g.ys[cy_[k]]))
    # centres (design km): a town drawn at its real downtown, for districts laid out after real places
    for did, at in layout.get("centres", {}).items():
        i = next(k for k, d in enumerate(districts) if d["id"] == did)
        iy, ix = min(max(int(at[1] / g.res), 0), g.shape[0] - 1), min(max(int(at[0] / g.res), 0), g.shape[1] - 1)
        if dist_r[iy, ix] != i:
            warn(f"{districts[i]['names']['zh']}: centre {at} lies outside the district")
        poles[i] = (float(at[0]), float(at[1]))


def _mountains(x: SimpleNamespace) -> None:
    """Peaks, passes and the ice fields above the snowline."""
    spec, g, gc, frame, land, elev, water, elev_c, land_c = x.spec, x.g, x.gc, x.frame, x.land, x.elev, x.water, x.elev_c, x.land_c
    log("mountains")
    rp = spec.get("relief", {})
    peak_c = relief.peaks(elev_c, land_c, gc.xs, gc.ys, rp.get("peak_min_elev_m", 700), rp.get("peak_min_prominence_m", 150))
    pass_c = relief.passes(elev_c, peak_c, gc.xs, gc.ys, rp.get("pass_min_elev_m", 450))
    elev_top = block_reduce(elev, 2, "max")
    for p in peak_c:  # summit heights from the full-resolution terrain, as in the division stats
        rise = float(elev_top.flat[p["cell"]]) - p["metrics"]["elev_m"]
        p["metrics"]["elev_m"] += rise
        p["metrics"]["prominence_m"] += rise
    snowline = rp.get("snowline_m", 2000)
    if bands := rp.get("snowline_bands"):  # [[y design km, snowline m], …]: lower towards the pole
        snowline = np.interp(g.ys, *zip(*bands))[:, None]
    ice = relief.glaciers(elev, land & ~water, g.xs, g.ys, g.res, frame.km(g.res), snowline,
                          rp.get("snowline_aspect_m", 300), rp.get("glacier_max_slope_deg", 38), rp.get("ice_min_km2", 0.5))
    glacier_c = [c for c in ice if c["metrics"]["area_km2"] >= rp.get("glacier_min_km2", 4)]
    log(f"  {len(peak_c)} peaks, {len(pass_c)} passes, {len(ice)} ice fields ({len(glacier_c)} glaciers)")
    x.peak_c, x.pass_c, x.ice, x.glacier_c = peak_c, pass_c, ice, glacier_c


def _land_cover(x: SimpleNamespace) -> None:
    spec, seed, g, gc, frame, districts = x.spec, x.seed, x.g, x.gc, x.frame, x.districts
    poles, water, ice, elev_c, land_c, drain = x.poles, x.water, x.ice, x.elev_c, x.land_c, x.drain
    log("land cover")
    water_c = block_reduce(water, 2, "mode_bool")
    x.ice_mask = ice_mask = np.any([c["mask"] for c in ice], axis=0) if ice else np.zeros(g.shape, bool)
    ice_c = block_reduce(ice_mask, 2, "mode_bool")
    settlements = [(*poles[i], d["population"]) for i, d in enumerate(districts) if d.get("population")]
    x.cover = cover = landcover.classify(elev_c, land_c & ~water_c & ~ice_c, gc, frame.km(gc.res), frame.km(1.0), seed,
                                         settlements, drain.acc.reshape(gc.shape), spec["landcover"])
    x.cover_polys = cover_polys = polygonize_labels(cover, gc.res, smooth=3, simplify_km=0.12)
    x.landcover_features = [feature(to_lonlat(geom, frame), {"class": landcover.CLASSES[k]}) for k, geom in sorted(cover_polys.items())]
    shares = np.bincount(cover[cover >= 0], minlength=len(landcover.CLASSES)) / max((cover >= 0).sum(), 1)
    log("  " + ", ".join(f"{name} {s * 100:.0f}%" for name, s in zip(landcover.CLASSES, shares)))


def _landforms(x: SimpleNamespace) -> None:
    log("landforms")
    x.coast_feats, x.candidate_report = detect_landforms(x.world, x.spec, x.drain, x.land_c, x.gc, x.frame, x.named_rivers, x.dist_r,
                                                         x.g, x.districts, x.peak_c + x.pass_c + x.glacier_c)
    for fe, line, acc, stem in x.coast_feats.pop("rivers"):
        x.named_rivers.append((fe, line, acc, stem))


def _bathymetry(x: SimpleNamespace) -> None:
    gc, land_c = x.gc, x.land_c
    log("bathymetry")
    dsea = ndimage.distance_transform_edt(~land_c) * gc.res
    bands = np.digitize(dsea, [4, 12, 30])
    bands[land_c] = -1
    x.bath_polys = polygonize_labels(bands, gc.res, smooth=3, simplify_km=0.1)


def _streets(x: SimpleNamespace) -> None:
    """Streets, buildings and landmark sites in the districts with streets; landmark sites elsewhere."""
    world, spec, seed, frame, s = x.world, x.spec, x.seed, x.frame, x.s
    cities, districts, district_city, dist_polys, poles = x.cities, x.districts, x.district_city, x.dist_polys, x.poles
    terr_poly, lake_polys, cover_polys, named_rivers, stream_lines = x.terr_poly, x.lake_polys, x.cover_polys, x.named_rivers, x.stream_lines
    street_out, building_out, park_out = [], [], []
    land_real = affinity.scale(terr_poly, s, s, origin=(0, 0))
    if lake_polys:
        land_real = land_real.difference(affinity.scale(shapely.union_all(lake_polys), s, s, origin=(0, 0)))
    x.land_real = land_real
    x.urban_poly = urban_poly = cover_polys.get(landcover.CLASSES.index("urban"))
    if spec.get("streets"):
        log("streets")
        sp = spec["streets"]
        river_lines = [line for _, line, _, _ in named_rivers] + [line for line, acc in stream_lines if acc >= RIVER_GAP_MIN_KM2]
        street_out = build_streets(world, sp, world.region_features(spec), frame, seed, cities, districts, district_city, dist_polys, poles,
                                   cover_polys.get(landcover.CLASSES.index("urban")), terr_poly, lake_polys, river_lines)
        # real-world streets (design km), in the district where their middle lies, among the city's own
        sts_of = {city["id"]: sts for city, sts, _, _ in street_out}
        for k, rs in enumerate(sp.get("real", [])):
            geom = LineString(rs["line"])
            mid = geom.interpolate(0.5, normalized=True)
            i = next((i for i, poly in dist_polys.items() if poly.contains(mid)), None)
            if i is None or cities[district_city[i]]["id"] not in sts_of:
                warn(f"real street {rs['names']['en']} is in no district with streets")
                continue
            sts_of[cities[district_city[i]]["id"]].append(streets.Street(rs.get("class", "arterial"), ("real", k), geom, i, rs["names"], "canon"))
        log("buildings")
        building_out, park_out = build_buildings(street_out, seed)
    x.street_out, x.building_out, x.park_out = street_out, building_out, park_out
    with_streets = {i for _, _, ctx, _ in street_out for i in ctx}
    x.all_sites = all_sites = [site for *_, city_sites in street_out for site in city_sites]
    for i, d in enumerate(districts):
        if i not in with_streets:
            core_r = (poles[i][0] * s, poles[i][1] * s)
            built = affinity.scale(dist_polys[i].intersection(urban_poly), s, s, origin=(0, 0)) if urban_poly is not None else None
            all_sites += [(pid, site, parts, i) for pid, site, parts in landmark_sites(world, d, core_r, 0.0, built, land_real, seed, s)]


def _route_roads(x: SimpleNamespace) -> None:
    """The router and the given roads, routed between their stops in build order."""
    world, frame, s, gr, territory, cities, districts, district_city = x.world, x.frame, x.s, x.gr, x.territory, x.cities, x.districts, x.district_city
    city_index, land, elev, water, ice_mask, dist_r, poles, core = x.city_index, x.land, x.elev, x.water, x.ice_mask, x.dist_r, x.poles, x.core
    all_sites, land_real = x.all_sites, x.land_real
    log("routing roads")
    x.land_r = land_r = block_reduce(land, 4, "mode_bool")
    x.elev_r = elev_r = block_reduce(elev, 4, "mean")
    water_r = block_reduce(water | ice_mask, 4, "mode_bool")  # roads go round lakes and glaciers
    airfields = [shapely.transform(site, lambda c: c / s) for pid, site, _, _ in all_sites
                 if world.places[pid]["site"]["layout"] in RUNWAY_LAYOUTS]
    if airfields:  # roads and railways go round runways and launch pads
        water_r = water_r | shapely.contains_xy(shapely.union_all(airfields).buffer(0.5 * gr.res), gr.X, gr.Y)
    x.water_r = water_r
    x.router = router = Router(elev_r, land_r & ~water_r, gr.res)
    x.node = node = [router.cell(*poles[core[ci]]) for ci in range(len(cities))]
    x.district_index = district_index = {d["id"]: i for i, d in enumerate(districts)}

    def dry_centre(site):  # a ferry pier half out at sea is reached on its landward side
        dry = site.intersection(land_real)
        c = (site if dry.is_empty else dry).centroid
        return (c.x / s, c.y / s)

    def gate(cfg, site, i):  # a military site is entered on the side facing its district centre, clear of the runways
        c = site.centroid
        if cfg["layout"] == "launch_track":  # entered at the loading terminal, the low -x end
            a, h = math.radians(cfg.get("angle_deg", 0)), cfg["size_m"][0] / 2000
            target = Point(c.x - h * math.cos(a), c.y - h * math.sin(a))
        else:
            target = Point(poles[i][0] * s, poles[i][1] * s)
        q = nearest_points(site.exterior, target)[0]
        n = math.hypot(q.x - c.x, q.y - c.y) or 1.0
        out = 1.5 * gr.res * s if cfg["layout"] in RUNWAY_LAYOUTS else 0.1
        return ((q.x + (q.x - c.x) / n * out) / s, (q.y + (q.y - c.y) / n * out) / s)

    x.place_at = place_at = {pid: gate(cfg, site, i) if (cfg := world.places[pid]["site"])["layout"] in MILITARY_VARIANTS else dry_centre(site)
                             for pid, site, _, i in all_sites}

    def stop_cell(v):  # a city stops at its core, a district at its own centre
        if v in place_at:
            return router.cell(*place_at[v])
        return node[city_index[v]] if v in city_index else router.cell(*poles[district_index[v]])

    def district_at(c):  # the district under a router cell's centre
        cy, cx = divmod(c, router.nx)
        return int(dist_r[min(cy * 4 + 2, dist_r.shape[0] - 1), min(cx * 4 + 2, dist_r.shape[1] - 1)])
    x.district_at = district_at

    def in_stop(v):  # cell -> whether it lies in stop v's own district (a city's: any of its districts)
        if v == PORTAL:
            return None
        if v in place_at:
            own = {district_index[world.places[v]["in"]]} if world.places[v]["in"] in district_index else set()
        elif v in city_index:
            own = {i for i, ci in enumerate(district_city) if ci == city_index[v]}
        else:
            own = {district_index[v]}
        return lambda c: district_at(c) in own

    road_out, road_via, spurs = [], {}, set()
    # A route with a line (real-world geometry, design km) follows it exactly between its from and to
    # stops (or from its start, to its end): the cells under the line carry it for routing, segments and
    # engineering, and the map draws the line itself. exact_spans: ref -> [first, last] index in the path.
    exact_spans, exact_lines = {}, {}
    x.road_out, x.road_via, x.spurs, x.exact_spans, x.exact_lines = road_out, road_via, spurs, exact_spans, exact_lines
    road_stop = lambda v: v in city_index or v in district_index or v in place_at
    # roads drawn straight (or along a given line) cannot step aside, so they go first and the others route
    # round them: no stretch carries two names (M112)
    fixed = lambda r: bool(r.get("straight") or r.get("line") or any(leg.get("straight") for leg in r.get("legs", {}).values()))
    routes = sorted((r for r in world.routes.values() if stops_here(r, territory["id"], road_stop)),
                    key=lambda r: (not fixed(r), ROAD_RANK[r["class"]], r.get("build_order", 0), series_key(r["ref"])))
    for r in routes:
        via = stops_here(r, territory["id"], road_stop)
        via = via + via[:1] if r.get("ring") else via
        road_via[r["id"]] = via
        cells = [land_cell(land_r, gr.res, *r["crossing"][territory["id"]]) if v == PORTAL else stop_cell(v) for v in via]
        path = []
        # A two-stop spur runs from its first stop to the nearest point of a route that already serves its
        # last stop (and not its first), crossing any road between: routed on to the last stop itself, it
        # would keep clear of the other routes all the way there (M112) and meet none before.
        spur = None
        if r.get("ends_at_network") and len(via) == 2 and PORTAL not in via:
            meet = {c for r2, p in road_out if via[-1] in road_via[r2["id"]] and via[0] not in road_via[r2["id"]] for c in p}
            at = router.nearest(cells[0], meet, SPUR_REACH_KM / frame.scale) if meet else None
            spur = router.route(cells[0], at, r.get("tunnel_cost"), ref=r["ref"]) if at is not None and at != cells[0] else None

        def extend(leg, at_v):
            at = join_leg(path, leg, in_stop(at_v))
            at_stop[:] = [min(i, at) for i in at_stop]
            at_stop.append(len(path) - 1)
        at_stop = [0]
        if spur:
            path.extend(spur)
            spurs.add(r["id"])
        for k, ((a, b), (ca, cb)) in enumerate(zip(zip(via[:-1], via[1:]), zip(cells[:-1], cells[1:])) if not spur else ()):
            spec_b = r.get("legs", {}).get(b, {})
            if spec_b.get("straight", r.get("straight")):
                leg = router.straight(ca, cb)
            else:
                leg = router.route(ca, cb, spec_b.get("tunnel_cost", r.get("tunnel_cost")), ref=r["ref"])
            extend(leg, a)
        if r.get("ring"):
            fold_ring(path, in_stop(via[0]))
        if exact := r.get("line"):
            # the line replaces the routed path between the path's cells nearest its two ends, so the
            # route beyond them runs exactly as it would without it
            line_cells = router.cells_along(exact["points"])
            exact_lines[r["ref"]] = LineString(exact["points"])
            def near(p, lo, hi, stop):
                i = min(range(lo, hi + 1), key=lambda i: math.dist(router.xy(path[i]), p))
                return i if math.dist(router.xy(path[i]), p) * frame.scale <= LINE_JOIN_KM else stop
            head, tail = [], []
            if "from" in exact:
                a = near(exact["points"][0], at_stop[via.index(exact["from"])], at_stop[-1], at_stop[via.index(exact["from"])])
                head = path[:a] + router.route(path[a], line_cells[0], ref=r["ref"])[:-1]
            if "to" in exact:
                b = near(exact["points"][-1], at_stop[via.index(exact["from"])] if "from" in exact else 0, at_stop[via.index(exact["to"])], at_stop[via.index(exact["to"])])
                if "from" in exact:
                    b = max(b, a)
                tail = router.route(line_cells[-1], path[b], ref=r["ref"])[1:] + path[b + 1:]
            exact_spans[r["ref"]] = [len(head), len(head) + len(line_cells) - 1]
            path = head + line_cells + tail
        if r.get("ends_at_network") and not spur:
            path = router.trim_to_network(path)
        router.commit(path, r["class"], ref=r["ref"])
        road_out.append((r, path))


def _access_roads(x: SimpleNamespace) -> None:
    """City roads from each district to its city, and from sited facilities off the network to the nearest road."""
    world, spec, frame, s, layout, territory, districts, district_city = x.world, x.spec, x.frame, x.s, x.layout, x.territory, x.districts, x.district_city
    poles, core, router, node, land_r, district_index, place_at = x.poles, x.core, x.router, x.node, x.land_r, x.district_index, x.place_at
    road_out, road_via, street_out, all_sites = x.road_out, x.road_via, x.street_out, x.all_sites
    feeder_seq, owner = 0, spec.get("ref_owner") or territory["codes"]["alpha3"]
    landmass = ndimage.label(land_r, np.ones((3, 3)))[0].ravel()

    def feeder(i, d):
        nonlocal feeder_seq
        ci = district_city[i]
        if i == core[ci]:
            return
        start = router.cell(*poles[i])
        if 0 != landmass[start] != landmass[node[ci]] != 0:  # an island district has no road over the sea to its city
            return
        path = router.trim_to_network(router.route(start, node[ci]))
        if len(path) < 3:
            return
        feeder_seq += 1
        a, b = place_name(districts[core[ci]]["names"]), place_name(d["names"])
        rid = derived_id("rte", f"feeder:{d['id']}")
        r = {
            "id": rid, "ref": f"{owner}-X{feeder_seq}", "network": "municipal_road", "class": "secondary",
            "status": "generated", "via": [districts[core[ci]]["id"], d["id"]],
            "names": {"zh": f"{a['zh']}—{b['zh']}公路", "en": f"{a['en']}–{b['en']} Road"},
        }
        router.commit(path, "secondary", discount=0.8, ref=r["ref"])
        road_out.append((r, path))

    # added districts' feeders come after the access roads, so every older road keeps its number
    added = set(layout.get("added_districts", []))
    for i, d in enumerate(districts):
        if d["id"] not in added:
            feeder(i, d)
    # Access roads: a sited facility farther than ACCESS_KM from every road and street gets a city road
    # from its gate to the nearest road on its own landmass. Facilities in reserves, ice caps and national
    # parks, nature reserves, offshore sites and those marked access_road: false have none.
    on_route = {v for via in road_via.values() for v in via}
    net_lines = [LineString([router.xy(c) for c in path]) for _, path in road_out if len(path) > 1]
    street_lines = [st.geom for _, sts, _, _ in street_out for st in sts]
    street_tree = shapely.STRtree(street_lines) if street_lines else None
    site_of = {pid: shapely.transform(site, lambda c: c / s) for pid, site, _, _ in all_sites}
    dead_ends, entrance, skipped, built_km = set(), {}, [], []
    x.dead_ends, x.entrance = dead_ends, entrance
    for pid, p in world.places.items():
        if pid not in place_at or pid in on_route or p.get("access_road") is False or p.get("subtype") == "nature_reserve":
            continue
        i = district_index[p["in"]]
        if districts[i].get("special_status") in UNSETTLED:
            continue
        site = site_of[pid]
        near_street = street_tree is not None and site.distance(street_lines[street_tree.nearest(site)]) * s <= ACCESS_KM
        if near_street or min((site.distance(ln) for ln in net_lines), default=math.inf) * s <= ACCESS_KM:
            continue
        start = router.cell(*place_at[pid])
        if landmass[start] == 0:  # a quay may sit in a sea cell: start from the shore next to it
            ring = [c for dy in (-1, 0, 1) for dx in (-1, 0, 1) if 0 <= (c := start + dy * router.nx + dx) < len(landmass) and landmass[c]]
            start = min(ring, key=lambda c: math.dist(router.xy(c), place_at[pid]), default=start)
        path = None if start in router.used else router.route_to_any(start, set(router.used), ACCESS_REACH_KM / s)
        if path is None or landmass[start] == 0 or landmass[start] != landmass[path[-1]]:
            skipped.append(p["names"]["zh"])
            continue
        feeder_seq += 1
        rid = derived_id("rte", f"access:{pid}")
        r = {
            "id": rid, "ref": f"{owner}-X{feeder_seq}", "network": "municipal_road", "class": "secondary",
            "status": "generated", "via": [p["in"], pid],
            "names": {"zh": f"{p['names']['zh']}公路", "en": f"{p['names']['en']} Road"},
        }
        router.commit(path, "secondary", discount=0.8, ref=r["ref"])
        road_out.append((r, path[::-1]))
        net_lines.append(LineString([router.xy(c) for c in path]))
        dead_ends.add(rid)
        entrance[rid] = nearest_points(site.boundary, Point(router.xy(start)))[0].coords[0]
        built_km.append(f"{p['names']['zh']} {frame.km(LineString([router.xy(c) for c in path]).length):.1f}")
    log(f"  access roads: {len(built_km)} ({', '.join(built_km)})" + (f"; none for {', '.join(skipped)}" if skipped else ""))
    for i, d in enumerate(districts):
        if d["id"] in added:
            feeder(i, d)


def _join_route_ends(x: SimpleNamespace) -> None:
    # Termini join the network: an expressway end runs on to the nearest other expressway (an
    # interchange, so traffic changes routes without leaving the expressway), any other end to the
    # nearest road, whichever is cheapest to build within reach (plus a cell, as drawn lines are
    # smoothed off the cell centres). Ends on another route stay as they are. A joining leg takes
    # over the cells it shares with lower routes, so an expressway never runs on as a city road.
    frame, router, road_out, road_via, spurs, exact_spans, dead_ends = x.frame, x.router, x.road_out, x.road_via, x.spurs, x.exact_spans, x.dead_ends
    route_rank = {r["ref"]: ROAD_RANK[r["class"]] for r, _ in road_out}
    for k, (r, path) in enumerate(road_out):
        if r.get("ring") or r["id"] in dead_ends:
            continue
        ref = r["ref"]
        foreign = {c for c in router.used if router.owner.get(c) != ref}
        motorway = {c for c in foreign if router.used[c] == "motorway"}
        # another route passing through the end meets it there, even where this route owns the cell
        passing = {c for j, (r2, p2) in enumerate(road_out) if j != k for c in p2}
        passing_mw = {c for j, (r2, p2) in enumerate(road_out) if j != k and r2["class"] == "motorway" for c in p2}
        own = set(path)
        for at_start in (True, False):
            if road_via.get(r["id"], [None])[0 if at_start else -1] == PORTAL:
                continue  # the route goes on through the tunnel
            if r["id"] in spurs:
                continue  # a spur ends at its first stop and on the route it joins
            span = exact_spans.get(ref)
            if span and r["network"] == "municipal_road" and (span[0] == 0 if at_start else span[1] == len(path) - 1):
                continue  # a real city road ends where it really does
            end = path[0] if at_start else path[-1]
            back = path[min(2, len(path) - 1)] if at_start else path[max(-3, -len(path))]
            heading = np.subtract(router.xy(end), router.xy(back))

            def turns_back(leg):  # a join that heads back the way the route came would hook its end (M125)
                onward = np.subtract(router.xy(leg[-1]), router.xy(end))
                return float(np.dot(heading, onward)) < JOIN_HOOK_COS * float(np.hypot(*heading) * np.hypot(*onward))
            leg = None
            for targets, reach_km in ((motorway, JOIN_MOTORWAY_KM), (foreign, JOIN_ROAD_KM)):
                if targets is motorway and r["class"] != "motorway":
                    continue
                if end in targets or end in (passing_mw if targets is motorway else passing):
                    break
                reach = reach_km / frame.scale + router.res
                if r.get("straight"):
                    target = router.nearest(end, targets, reach)
                    leg = router.straight(end, target) if target is not None else None
                else:
                    leg = router.route_to_any(end, targets, reach, own - {end}, r.get("tunnel_cost"))
                if leg and turns_back(leg):
                    leg = None
                if leg:
                    break
            if not leg:
                continue
            router.commit(leg, r["class"], ref=ref)
            for c in leg[1:-1]:  # the last cell is the junction, kept by the route joined
                if route_rank.get(router.owner.get(c), -1) > route_rank[ref]:
                    router.owner[c], router.used[c] = ref, r["class"]
            own.update(leg)
            if at_start and ref in exact_spans:
                exact_spans[ref] = [i + len(leg) - 1 for i in exact_spans[ref]]
            path = leg[::-1] + path[1:] if at_start else path + leg[1:]
            log(f"  {ref} {'start' if at_start else 'end'} joined {router.owner.get(leg[-1])} ({frame.km(LineString([router.xy(c) for c in leg]).length):.1f} km)")
        road_out[k] = (r, path)


def _railways(x: SimpleNamespace) -> None:
    """The railways, routed and drawn, and their stations."""
    world, frame, gr, territory, cities, districts, district_city = x.world, x.frame, x.gr, x.territory, x.cities, x.districts, x.district_city
    poles, core, dist_polys, elev_r, land_r, water_r, district_index, place_at = x.poles, x.core, x.dist_polys, x.elev_r, x.land_r, x.water_r, x.district_index, x.place_at
    log("routing railways")
    x.rail_router = rail_router = Router(elev_r, land_r & ~water_r, gr.res, slope_weight=150)
    x.stop_index = stop_index = {**district_index, **{c["id"]: core[ci] for ci, c in enumerate(cities)},
                                 **{pid: district_index[world.places[pid]["in"]] for pid in place_at}}
    x.rail_out = rail_out = route_railways(world, rail_router, poles, stop_index, territory["id"], land_r & ~water_r, place_at, x.district_at)
    rail_xy = lambda cells: np.array([rail_router.xy(c) for c in cells])
    rail_owned = {r["id"]: owned_runs(path, r["id"], rail_router.owner) for r, _, path in rail_out}
    fill_undrawn({r["id"]: path for r, _, path in rail_out}, rail_owned)
    rail_pins = {c for runs in rail_owned.values() for run in runs for c in (run[0], run[-1])}
    # a line is drawn through each of its stops, not smoothed past it (M140: Talumaran's station fell 15 km off the
    # maglev once no other line ended there to pin the corner)
    rail_pins |= {c for r, stops, path in rail_out if not r.get("line") for c in set(path) &
                  {rail_router.cell(*(place_at[v] if v in place_at else poles[i])) for v, i in zip([v for v in r["via"] if v in stop_index], stops)}}
    x.rail_drawn = rail_drawn = {rid: [(run, smooth_pinned(run, rail_pins, rail_router.xy, 0.35, 4)) for run in runs] for rid, runs in rail_owned.items()}
    for r, _, path in rail_out:
        if line := r.get("line"):  # a maglev's own guideway, drawn as given
            rail_drawn[r["id"]] = [(path, LineString(line["points"]))]
    rail_tracks = [line for runs in rail_drawn.values() for _, line in runs]
    track_union = shapely.union_all(rail_tracks) if rail_tracks else None
    x.stations = stations = {}
    x.rail_lines = rail_lines = []
    for r, stops, path in rail_out:
        ids = []
        freight = r["network"] == "freight_rail"
        for v, i in zip([v for v in r["via"] if v in stop_index], stops):
            # freight yards are their own stations, apart from the passenger station of the same district;
            # a place's station is its own, named after it
            sid = derived_id("poi", f"{'freight' if freight else 'rail'}:{v if v in place_at else districts[i]['id']}")
            if sid not in stations:
                ci = district_city[i]
                at = Point(place_at[v] if v in place_at else poles[i])
                pt = nearest_points(track_union, at)[0]
                if i in dist_polys and not dist_polys[i].contains(pt):  # keep the station in its own district
                    inside = track_union.intersection(dist_polys[i].buffer(-0.1))
                    if not inside.is_empty:
                        pt = nearest_points(inside, at)[0]
                # a city's core district takes the city's name (维京港站); on Ranova the top unit is a state, so its
                # capital's station takes the capital's own name, not the state's
                by_city = i == core[ci] and cities[ci].get("subtype") not in STATE_UNITS
                stem = world.places[v]["names"] if v in place_at else bare_name(cities[ci] if by_city else districts[i])
                stations[sid] = {"names": rail_station_names(stem, freight), "xy": (pt.x, pt.y), "district": i, "lines": [], "freight": freight}
            stations[sid]["names"].update(r.get("station_names", {}).get(v, {}))
            stations[sid]["lines"].append(r["id"])
            ids.append(sid)
        rail_lines.append((r, LineString(r["line"]["points"]) if r.get("line") else smooth_line(rail_xy(path), 0.35, 4), ids))
    if rail_out:
        log(f"  {len(rail_out)} railways, {len(stations)} stations, "
            f"{frame.km(sum(t.length for t in rail_tracks)):.0f} km of track")


def _metro(x: SimpleNamespace) -> None:
    spec = x.spec
    x.metro_lines = []
    if spec.get("metro") and x.urban_poly is not None:
        log("metro")
        x.metro_lines = build_metro(spec["metro"], x.world, x.seed, x.s, x.cities, x.districts, x.district_city, x.dist_polys, x.poles,
                                    x.urban_poly, x.land_real, x.street_out, x.all_sites, x.stations, spec.get("streets") or {})


def _export_divisions(x: SimpleNamespace) -> None:
    """The territory, its cities and districts: shapes, labels and their entities' extent and stats."""
    world, spec, g, frame, territory, cities, districts, district_city = x.world, x.spec, x.g, x.frame, x.territory, x.cities, x.districts, x.district_city
    land, elev, city_r, dist_r, poles, core, dist_polys, city_polys, terr_poly, entities = \
        x.land, x.elev, x.city_r, x.dist_r, x.poles, x.core, x.dist_polys, x.city_polys, x.terr_poly, x.entities
    log("exporting")
    x.div_features = div_features = []
    x.label_features = label_features = []
    x.terr_ll = to_lonlat(terr_poly, frame)

    def elev_stats(mask):
        vals = elev[mask & land]
        return {"elev_max_m": int(vals.max()) if vals.size else 0, "elev_mean_m": int(vals.mean()) if vals.size else 0}
    x.elev_stats = elev_stats

    x.centres = centres = []

    def add_division(d, geom_km, pole_xy, mask, extra):
        geom = to_lonlat(geom_km, frame)
        density = round(d["population"] / d["area_km2"], 1) if d.get("population") and d.get("area_km2") else None
        props = {
            "id": d["id"], "subtype": d["subtype"], "parent": d.get("parent"),
            "name_zh": d["names"]["zh"], "name_en": d["names"]["en"],
            "density": density, "status": d["status"], **extra,
        }
        div_features.append(feature(geom, props))
        e = entities[d["id"]]
        e.update({
            "bbox": bbox_lonlat(geom),
            "center": list(point_lonlat(frame, *pole_xy).coords[0]),
            "stats": {"area_km2_mapped": round(frame.km2(geom_km.area), 1), **elev_stats(mask),
                      **({"density_per_km2": density} if density else {})},
        })
        centres.append((e, pole_xy))

    terr = territory
    add_division(terr, terr_poly, pole_of_inaccessibility(land, g.xs, g.ys), land, {"rank": 0, "land": True})
    # a territory is named across its land; where the region's territory is a state's claim (a government
    # in exile's), the land is named as geography (island_names) and the label opens no card
    island = spec.get("island_names")
    landmass = island or world.island_rooted(spec)  # an island no one state holds is named as geography too
    label_features.append(feature(point_lonlat(frame, *pole_of_inaccessibility(land, g.xs, g.ys)), {
        "id": terr["id"], "kind": "landmass" if landmass else "dependency", "name_zh": (island or terr["names"])["zh"],
        "name_en": (island or terr["names"])["en"], "rank": 0}))
    for ci, c in enumerate(cities):
        state = c["subtype"] in STATE_UNITS
        add_division(c, city_polys[ci], poles[core[ci]], city_r == ci, {"color": c["color"], "city": c["id"], "rank": 1})
        if state:  # a state is named across its land; its cities carry the dots
            own = [poles[i] for i, dc in enumerate(district_city) if dc == ci]
            label_features.append(feature(point_lonlat(frame, *label_pole(city_r == ci, own, g)), {
                "id": c["id"], "kind": "state" if c["subtype"] == "country" else "province", "name_zh": c["names"]["zh"], "name_en": c["names"]["en"],
                "short_zh": c.get("short_names", c["names"])["zh"], "short_en": c.get("short_names", c["names"])["en"],
                "population": c["population"], "color": c["color"], "rank": 0 if c["area_km2"] >= 20000 else 1}))
            continue
        is_capital = terr.get("capital") == c["id"]
        label_features.append(feature(point_lonlat(frame, *poles[core[ci]]), {
            "id": c["id"], "kind": "locality", "name_zh": c["names"]["zh"], "name_en": c["names"]["en"],
            "capital": is_capital, "population": c["population"], "color": c["color"],
            "rank": 1 if is_capital else (2 if c["population"] >= 500_000 else 3)}))
    # a state laid out as its provinces: its land is theirs together, named across it (its border drawn as a state's)
    by_state: dict[str, list[int]] = {}
    for ci, c in enumerate(cities):
        if c["subtype"] == "dependency" and world.divisions.get(c.get("parent", ""), {}).get("subtype") == "country":
            by_state.setdefault(c["parent"], []).append(ci)
    for sid, cis in by_state.items():
        st, mask = world.divisions[sid], np.isin(city_r, cis)
        geom = shapely.union_all([city_polys[ci] for ci in cis])
        own = [poles[i] for i, dc in enumerate(district_city) if dc in cis]
        add_division(st, geom, label_pole(mask, own, g), mask, {"color": st["color"], "city": sid, "rank": 1})
        label_features.append(feature(point_lonlat(frame, *label_pole(mask, own, g)), {
            "id": sid, "kind": "state", "name_zh": st["names"]["zh"], "name_en": st["names"]["en"],
            "short_zh": st.get("short_names", st["names"])["zh"], "short_en": st.get("short_names", st["names"])["en"],
            "population": st["population"], "color": st["color"], "rank": 0 if st["area_km2"] >= 20000 else 1}))
    for i, d in enumerate(districts):
        ci = district_city[i]
        if cities[ci]["subtype"] in STATE_UNITS:  # a state's city is a city of its own colour, its capital with a larger dot
            add_division(d, dist_polys[i], poles[i], dist_r == i, {"color": d["color"], "city": d["id"], "rank": 2})
            is_capital = cities[ci].get("capital") == d["id"]
            label_features.append(feature(point_lonlat(frame, *poles[i]), {
                "id": d["id"], "kind": "locality", "name_zh": d["names"]["zh"], "name_en": d["names"]["en"],
                "capital": is_capital, "population": d["population"], "color": d["color"],
                "rank": 1 if is_capital else (2 if d["population"] >= 300_000 else 3)}))
            continue
        add_division(d, dist_polys[i], poles[i], dist_r == i, {"color": cities[ci]["color"], "city": cities[ci]["id"], "rank": 2})
        label_features.append(feature(point_lonlat(frame, *poles[i]), {
            "id": d["id"], "kind": "borough", "name_zh": d["names"]["zh"], "name_en": d["names"]["en"],
            "population": d["population"], "color": cities[ci]["color"], "rank": 4}))
    # M238: a state's city's wards, over the city's land
    for k, w in enumerate(x.wards):
        i = x.ward_city[k]
        mask = x.ward_r == k
        if not mask.any() or x.ward_polys[k].is_empty:
            warn(f"{w['id']} {w['names']['zh']}: a ward with no land")
            continue
        pole = pole_of_inaccessibility(mask, g.xs, g.ys)
        add_division(w, x.ward_polys[k], pole, mask, {"color": districts[i]["color"], "city": districts[i]["id"], "rank": 3})
        label_features.append(feature(point_lonlat(frame, *pole), {
            "id": w["id"], "kind": "borough", "name_zh": w["names"]["zh"], "name_en": w["names"]["en"],
            "population": w["population"], "color": districts[i]["color"], "rank": 4}))


def _export_places(x: SimpleNamespace) -> None:
    """Place points, landmark sites and their parts."""
    world, frame, poles, core, city_index, district_index, all_sites, entities = \
        x.world, x.frame, x.poles, x.core, x.city_index, x.district_index, x.all_sites, x.entities
    x.place_features = place_features = []
    x.landmark_features = landmark_features = []
    x.sites = sites = {pid: (site, parts) for pid, site, parts, _ in all_sites}
    for pid, p in world.places.items():
        if p["in"] in district_index:
            x_, y = poles[district_index[p["in"]]]
        elif p["in"] in city_index:
            x_, y = poles[core[city_index[p["in"]]]]
        else:
            continue
        ox, oy = place_offset(p, (x_ * frame.scale, y * frame.scale), frame.scale)
        if pid in sites:  # fitted to the shore, see fit_site
            c = sites[pid][0].centroid
            pt = point_lonlat(frame, c.x / frame.scale, c.y / frame.scale)
        else:
            pt = point_lonlat(frame, x_ + ox / frame.scale, y + oy / frame.scale)
        label_names = p.get("short_names", p["names"])
        place_features.append(feature(pt, {
            "id": pid, "subtype": p["subtype"],
            "name_zh": label_names["zh"], "name_en": label_names["en"], "site": pid in sites}))
        lon, lat = pt.coords[0]
        entities[pid].update({"center": [lon, lat], "bbox": [lon - 0.02, lat - 0.01, lon + 0.02, lat + 0.01],
                              "ancestors": [p["in"], *world.ancestors(p["in"])]})
        if pid in sites:
            site, parts = sites[pid]
            geom = to_lonlat(affinity.scale(site, 1 / frame.scale, 1 / frame.scale, origin=(0, 0)), frame, 6)
            facility = p["site"]["layout"] in FACILITY_LAYOUTS
            props = {"id": pid, "subtype": p["subtype"], "layout": p["site"]["layout"], "facility": facility,
                     "name_zh": label_names["zh"], "name_en": label_names["en"]}
            landmark_features.append(feature(geom, props))
            # one label point, or a site spanning several tiles is labelled once per tile
            label = {"label_of": pid, "facility": facility, "layout": props["layout"], "name_zh": props["name_zh"], "name_en": props["name_en"]}
            landmark_features.append(feature(to_lonlat(affinity.scale(site.representative_point(), 1 / frame.scale, 1 / frame.scale, origin=(0, 0)), frame, 6), label))
            by_kind: dict[str, list] = {}
            for kind, part in parts:  # one feature per part kind keeps big facilities light to render
                by_kind.setdefault(kind, []).append(part)
            for kind, ps in by_kind.items():
                part_geom = to_lonlat(affinity.scale(shapely.union_all(ps), 1 / frame.scale, 1 / frame.scale, origin=(0, 0)), frame, 6)
                landmark_features.append(feature(part_geom, {"part": kind, "of": pid, "facility": facility}))
            stats = {"area_km2_mapped": round(site.area, 2)}
            if bridges := by_kind.get("bridge"):
                stats["bridge_km"] = round(sum(b.area for b in bridges) / (2 * SEA_BRIDGE_HALF_WIDTH_KM), 1)
                geom = shapely.union_all([geom, *[to_lonlat(affinity.scale(b, 1 / frame.scale, 1 / frame.scale, origin=(0, 0)), frame, 6) for b in bridges]])
            entities[pid].update({"bbox": bbox_lonlat(geom), "stats": stats})


def _export_lakes(x: SimpleNamespace) -> None:
    world, spec, g, frame, ponds, lakes, label_features, entities = x.world, x.spec, x.g, x.frame, x.ponds, x.lakes, x.label_features, x.entities
    x.water_features = water_features = [feature(to_lonlat(ponds, frame), {})] if ponds is not None else []
    for fid, m in lakes:
        poly = polygonize_labels(np.where(m, 0, -1), g.res).get(0)
        if poly is None:
            continue
        fe = world.features[fid]
        geom = to_lonlat(poly, frame)
        water_features.append(feature(geom, {"id": fid, "name_zh": fe["names"]["zh"], "name_en": fe["names"]["en"]}))
        cxy = poly.representative_point()
        label_features.append(feature(point_lonlat(frame, cxy.x, cxy.y), {
            "id": fid, "kind": "lake", "name_zh": fe["names"]["zh"], "name_en": fe["names"]["en"], "rank": 5}))
        lake_in = next(lk["in"] for lk in spec["hydrology"]["lakes"] if lk["feature"] == fid)
        entities[fid].update({"bbox": bbox_lonlat(geom), "center": list(point_lonlat(frame, cxy.x, cxy.y).coords[0]),
                              "stats": {"area_km2_mapped": round(frame.km2(poly.area), 1)},
                              "ancestors": [lake_in, *world.ancestors(lake_in)]})


def _export_rivers(x: SimpleNamespace) -> None:
    frame, on_land, in_territory, entities = x.frame, x.on_land, x.in_territory, x.entities
    x.named_features = named_features = []
    for fe, line, acc, _ in x.named_rivers:
        geom = to_lonlat(line, frame)
        named_features.append(feature(to_lonlat(on_land(line), frame), {"id": fe["id"], "name_zh": fe["names"]["zh"], "name_en": fe["names"]["en"]}))
        mid = line.interpolate(0.5, normalized=True)
        entities[fe["id"]].update({"bbox": bbox_lonlat(geom), "center": list(point_lonlat(frame, mid.x, mid.y).coords[0]),
                                   "stats": {"length_km": round(frame.km(line_length_km(line.coords)), 1), "drainage_km2": round(frame.km2(acc))},
                                   "ancestors": in_territory})


def _export_ridges(x: SimpleNamespace) -> None:
    world, spec, g, frame, land, elev, terr_poly, in_territory, entities = x.world, x.spec, x.g, x.frame, x.land, x.elev, x.terr_poly, x.in_territory, x.entities
    x.ridge_features = ridge_features = []
    x.ridge_lines = ridge_lines = []
    by_feature: dict[str, list] = {}
    for rdg in spec["terrain"]["ridges"]:
        by_feature.setdefault(rdg["feature"], []).append(rdg)
    for fid, parts in by_feature.items():
        fe = world.features[fid]
        lines = [LineString(chaikin(np.array(p["path"], float), 3)).intersection(terr_poly) for p in parts]
        geom_km = shapely.union_all([l for l in lines if not l.is_empty])
        if geom_km.is_empty:
            continue
        mask = np.zeros(g.shape, bool)
        for p in parts:
            mask |= polyline_distance(p["path"], g.X, g.Y) < p["width_km"]
        geom = to_lonlat(geom_km, frame)
        ridge_lines.append((fe, geom_km))
        ridge_features.append(feature(geom, {"id": fid, "name_zh": fe["names"]["zh"], "name_en": fe["names"]["en"]}))
        cpt = geom_km.interpolate(0.5, normalized=True) if geom_km.geom_type == "LineString" else geom_km.centroid
        entities[fid].update({"bbox": bbox_lonlat(geom), "center": list(point_lonlat(frame, cpt.x, cpt.y).coords[0]),
                              "stats": {"elev_max_m": int(elev[mask & land].max())}, "ancestors": in_territory})


def _engineering(x: SimpleNamespace) -> None:
    """What engineering a line needs: the ground under it, the rivers it bridges, the towns it passes, and the
    names of its structures. Leaves x.engineer, which the road and rail exports call."""
    world, spec, g, frame, gr, land_r, elev, elev_r, water, cover, entities = \
        x.world, x.spec, x.g, x.frame, x.gr, x.land_r, x.elev, x.elev_r, x.water, x.cover, x.entities
    named_rivers, stream_lines, coast_feats, ridge_lines, lake_named, districts, dist_polys = \
        x.named_rivers, x.stream_lines, x.coast_feats, x.ridge_lines, x.lake_named, x.districts, x.dist_polys
    x.eng = eng = world.engineering
    x.standards, climate = eng.get("standards", {}), eng.get("climate", {})
    speed_rules = {"urban_density": eng.get("urban_density", 250), "mountain_structure_share": eng.get("mountain_structure_share", 0.35)}
    wet_r = ~land_r | block_reduce(water, 4, "mode_bool")
    crossing_min = eng.get("river_min_drainage_km2", 150)
    river_geom = shapely.union_all([line for _, line, _, _ in named_rivers] + [line for line, acc in stream_lines if acc >= crossing_min])
    x.density_of = density_of = lambda did: entities.get(did or "", {}).get("stats", {}).get("density_per_km2", 0)
    urban_r = np.zeros(elev_r.shape, bool)
    built = block_reduce(cover == landcover.CLASSES.index("urban"), 2, "mode_bool")
    h, w = min(built.shape[0], urban_r.shape[0]), min(built.shape[1], urban_r.shape[1])
    urban_r[:h, :w] = built[:h, :w]
    urban_depth_r = ndimage.distance_transform_edt(urban_r) * frame.km(gr.res)

    water_marks = [(fe, Point(c["at"])) for c, fe in coast_feats["matched"] if c["kind"] in ("strait", "bay", "fjord", "estuary")]
    relief_marks = [(fe, Point(c["at"])) for c, fe in coast_feats["matched"] if c["kind"] in ("pass", "peak")] + ridge_lines
    lake_marks = [(world.features[fid], p) for fid, p in lake_named]
    river_marks = [(fe, line) for fe, line, _, _ in named_rivers]

    def structure_name(kind, prof, i0, i1, path, rt, km):
        """A bridge or tunnel takes the name of the river, lake, sea or mountain it crosses, else of its district."""
        cells = [path[c] for c in dict.fromkeys(prof.cell[i0:i1 + 1].tolist())]
        piece = LineString([rt.xy(c) for c in cells]) if len(cells) > 1 else Point(rt.xy(cells[0]))

        def near(marks, within):
            d, fe = min(((piece.distance(geom), fe) for fe, geom in marks), default=(math.inf, None), key=lambda t: t[0])
            return fe["names"] if d <= within else None

        wet, urban = prof.wet[i0:i1 + 1].mean() > 0.5, prof.urban[i0:i1 + 1].mean() > 0.5
        mid = piece.interpolate(0.5, normalized=True) if piece.geom_type == "LineString" else piece
        district = place_name(districts[min(dist_polys, key=lambda i: dist_polys[i].distance(mid))]["names"])
        if kind == "tunnel":
            n = (None if urban else near(relief_marks, 6 / frame.scale)) or district
            return {"zh": f"{n['zh']}隧道", "en": f"{n['en']} Tunnel"}
        if kind == "snow_shed":
            n = near(relief_marks, 6 / frame.scale) or district
            return {"zh": f"{n['zh']}防雪棚", "en": f"{n['en']} Snow Shed"}
        grand = "特大桥" if km >= 1 else "大桥"
        if wet and (n := near(lake_marks, 0.5 / frame.scale)):
            return {"zh": f"{n['zh']}{grand}", "en": f"{n['en']} Bridge"}
        if n := near(river_marks, 0.3 / frame.scale):
            return {"zh": f"{n['zh']}{grand}", "en": f"{n['en']} Bridge"}
        if wet and (n := near(water_marks, 25 / frame.scale)):
            return {"zh": f"{n['zh']}跨海大桥", "en": f"{n['en']} Bridge"}
        if urban:
            return {"zh": f"{district['zh']}高架桥", "en": f"{district['en']} Viaduct"}
        return {"zh": f"{district['zh']}{grand}", "en": f"{district['en']} {'Sea Bridge' if wet else 'Viaduct'}"}

    def engineer(ent, path, std, rt, ref=None, stations=0, unlimited=False, undersea=False, eid=None):
        """Structure profile, cost estimate, longest structures and (for roads) speed limits of a routed line;
        an unlimited road has none anywhere, an undersea one tunnels under the water it crosses."""
        line_km = LineString([rt.xy(c) for c in path])
        prof = engineering.profile(path, rt, elev_r, wet_r, frame.km(rt.res), std, line_km, river_geom, ref, urban_depth_r,
                                   fine=(elev, g.res), undersea=undersea)
        if spec.get("snow_sheds"):
            engineering.add_snow_sheds(prof, spec["snow_sheds"])
        ent["engineering"] = engineering.estimate(prof, std, climate, stations)
        ent["engineering"]["max_grade_permille"] = round(engineering.max_grade(prof) * 1000, 1)
        ent["structures"] = {kind: {"names": structure_name(kind, prof, i0, i1, path, rt, km), "km": round(km, 1)}
                             for kind, (km, i0, i1) in engineering.longest_structures(prof).items() if km >= 0.2}
        if "speed" not in std:
            return
        limits = []
        whole = None if unlimited else engineering.segment_speed(prof, std, 0, len(path) - 1,
                                                                 max(density_of(v) for v in ent.get("via", [None])), speed_rules)
        steps = [whole] * max(len(path) - 1, 0)  # the limit on each step of the path, for the route planner
        for sg in ent.get("segments", []):
            i0, i1 = sg.pop("_span")
            sg["speed_kmh"] = None if unlimited else engineering.segment_speed(prof, std, i0, i1, density_of(sg["division"]), speed_rules)
            limits.append(sg["speed_kmh"])
            steps[i0:i1] = [sg["speed_kmh"]] * (i1 - i0)
        ent["speed"] = engineering.speed_summary(limits or [whole])
        # the planner drives at the limit, and at the grade's cruising speed where there is none
        step_kmh[eid or ent["id"]] = [v or std.get("cruise_kmh") or std["speed"]["min"] for v in steps]
    step_kmh = x.step_kmh = {}
    x.engineer = engineer


def _draw_roads(x: SimpleNamespace) -> None:
    """The line each road is drawn as: its own runs, smoothed, meeting the roads they join."""
    router, road_out, exact_spans, exact_lines, entrance, rail_drawn, rail_out = \
        x.router, x.road_out, x.exact_spans, x.exact_lines, x.entrance, x.rail_drawn, x.rail_out
    # an exact stretch is one run drawn as its line, whoever owns its cells; the rest is drawn by owner
    road_runs, exact_runs = {}, {}
    for r, path in road_out:
        ref = r["ref"]
        if ref in exact_spans:
            i0, i1 = exact_spans[ref]
            exact_runs[ref] = path[i0:i1 + 1]
            parts = [p for p in (path[:i0 + 1], path[i1:]) if len(p) > 1]
            road_runs[ref] = [run for p in parts for run in owned_runs(p, ref, router.owner) if len(run) > 1] + [exact_runs[ref]]
        else:
            road_runs[ref] = [run for run in owned_runs(path, ref, router.owner) if len(run) > 1]
    fill_undrawn({r["ref"]: path for r, path in road_out}, road_runs)
    pins = {c for runs in road_runs.values() for run in runs for c in (run[0], run[-1])}
    smoothed = {ref: [exact_lines[ref] if run is exact_runs.get(ref) else smooth_pinned(run, pins, router.xy, 0.7, 4) for run in runs]
                for ref, runs in road_runs.items()}
    for ref, run_x in exact_runs.items():  # the route's own runs either side end where its line does
        ends = {run_x[0]: exact_lines[ref].coords[0], run_x[-1]: exact_lines[ref].coords[-1]}
        for k, run in enumerate(road_runs[ref]):
            if run is not run_x and (run[0] in ends or run[-1] in ends):
                coords = list(smoothed[ref][k].coords)
                if run[0] in ends:
                    coords[0] = ends[run[0]]
                if run[-1] in ends:
                    coords[-1] = ends[run[-1]]
                smoothed[ref][k] = LineString(coords)

    def meet_host(line: LineString, run: list[int], ref: str) -> LineString:
        """Move each end that lies on another route's corridor onto that route's drawn line, so the two meet."""
        if run is exact_runs.get(ref):
            return line
        coords = list(line.coords)
        own_ends = (exact_runs[ref][0], exact_runs[ref][-1]) if ref in exact_runs else ()
        for i, c in ((0, run[0]), (-1, run[-1])):
            host = router.owner.get(c)
            if host != ref and smoothed.get(host) and c not in own_ends:
                p = nearest_points(MultiLineString(smoothed[host]), Point(coords[i]))[0]
                if p.distance(Point(coords[i])) <= 2 * router.res:
                    coords[i] = (p.x, p.y)
        return LineString(coords)

    drawn_roads = {r["ref"]: [meet_host(line, run, r["ref"]) for line, run in zip(smoothed[r["ref"]], road_runs[r["ref"]])] for r, _ in road_out}
    for r, path in road_out:  # an access road runs on from its gate cell to the facility's fence
        lines = drawn_roads[r["ref"]]
        for k, run in enumerate(road_runs[r["ref"]]):
            if r["id"] in entrance and run[-1] == path[-1]:
                # the road turns off at the point nearest the gate rather than running past it and back
                line, gate = lines[k], Point(entrance[r["id"]])
                if 0 < (d := line.project(gate)) < line.length:
                    line = substring(line, 0, d)
                lines[k] = LineString([*line.coords, gate.coords[0]])
    drawn_all = [(r["ref"], run, line, run_positions(run, line, router.xy))
                 for r, _ in road_out for run, line in zip(road_runs[r["ref"]], drawn_roads[r["ref"]])]
    rail_runs = [run for runs in rail_drawn.values() for run, _ in runs]
    undrawn = {**{r["ref"]: n for r, path in road_out if (n := undrawn_steps(path, [run for _, run, _, _ in drawn_all]))},
               **{r["names"]["zh"]: n for r, _, path in rail_out if (n := undrawn_steps(path, rail_runs))}}
    log(f"  warn undrawn steps, left unlit when clicked: {undrawn}" if undrawn else "  ok   every route and railway drawn end to end")
    x.road_runs, x.exact_runs, x.drawn_roads, x.drawn_all = road_runs, exact_runs, drawn_roads, drawn_all


def _export_roads(x: SimpleNamespace) -> None:
    """Each road's drawn line, the stretches it shares with others, and its card: extent, length, district rows,
    engineering and speed."""
    frame, territory, districts, dist_r, router, road_out, road_via, entities, in_territory, standards, engineer = \
        x.frame, x.territory, x.districts, x.dist_r, x.router, x.road_out, x.road_via, x.entities, x.in_territory, x.standards, x.engineer
    exact_spans, exact_lines, road_runs, exact_runs, drawn_roads, drawn_all = \
        x.exact_spans, x.exact_lines, x.road_runs, x.exact_runs, x.drawn_roads, x.drawn_all
    x.road_features = road_features = []
    x.shared_features = shared_features = []
    x.overruns = overruns = {}

    exact_ids = {id(run) for run in exact_runs.values()}

    def undrawn_by(path, steps):
        """The stretches of `path` none of whose steps are in `steps`."""
        cur = path[:1]
        for a, b in zip(path, path[1:]):
            if frozenset((a, b)) in steps:
                if len(cur) > 1:
                    yield cur
                cur = [b]
            else:
                cur.append(b)
        if len(cur) > 1:
            yield cur

    def lit_along(ref, path, j0, j1, others_only):
        """The drawn lines along path[j0..j1]. Along its exact stretch a route is lit by its own line alone, and
        another route's exact line lights only steps the route doesn't draw itself."""
        plain = [(run, ln, pos) for rf, run, ln, pos in drawn_all if id(run) not in exact_ids and not (others_only and rf == ref)]
        exact = [(run, ln, pos) for rf, run, ln, pos in drawn_all if id(run) in exact_ids and rf != ref]
        own = [(run, ln, pos) for rf, run, ln, pos in drawn_all if run is exact_runs.get(ref)]
        mine = {frozenset(p) for run in road_runs[ref] for p in zip(run, run[1:])}
        i0, i1 = exact_spans.get(ref, (j1, j1))
        out = []
        for a, b, inside in ((j0, min(j1, i0), False), (max(j0, i0), min(j1, i1), True), (max(j0, i1), j1, False)):
            if b <= a:
                continue
            if inside:
                out += [] if others_only else drawn_along(path[a:b + 1], own)
                continue
            out += drawn_along(path[a:b + 1], plain)
            if exact:
                out += [ln for part in undrawn_by(path[a:b + 1], mine) for ln in drawn_along(part, exact)]
        return out

    def lit_overrun(key, lit: list[LineString], path: list[int], rt):
        """A click lights only the drawn lines along the route, so they can't be longer than the route's own path,
        its exact stretch measured along its line."""
        cells_len = lambda p: LineString([rt.xy(c) for c in p]).length if len(p) > 1 else 0.0  # noqa: E731
        if rt is router and key in exact_spans:
            i0, i1 = exact_spans[key]
            path_len = cells_len(path[:i0 + 1]) + exact_lines[key].length + cells_len(path[i1:])
        else:
            path_len = cells_len(path)
        lit_len = sum(ln.length for ln in lit)
        if lit_len > 1.03 * path_len + 2 * rt.res:
            overruns[key] = round(lit_len / max(path_len, rt.res), 2)
    x.lit_overrun = lit_overrun

    def drawn_lonlat(lines: list[LineString]) -> list:
        return [[[round(lon, 4), round(lat, 4)] for lon, lat in to_lonlat(ln, frame).coords] for ln in lines]

    for r, path in road_out:
        lines = drawn_roads[r["ref"]]
        if "crossing" in r and len(path) < 2:  # the tunnel starts at its stop here: nothing of it on land
            ent = cross_part(entities.setdefault(r["id"], dict(r)), territory["id"], road_via[r["id"]], path, router, frame)
            lon, lat = ent["portal"]
            ent.update({"kind": "route", "bbox": [lon, lat, lon, lat], "center": [lon, lat], "stats": {"length_km": 0.0},
                        "segments": [], "speed": {"limits": []},
                        "engineering": {"length_km": 0.0, "bridge_km": 0.0, "tunnel_km": 0.0, "river_bridges": 0,
                                        "construction_usd": 0, "upkeep_usd_per_year": 0, "max_grade_permille": 0.0}})
            continue
        # stretches drawn under other routes' ids, so the route highlights end to end
        if shared := lit_along(r["ref"], path, 0, len(path) - 1, True):
            shared_features.append(feature(to_lonlat(MultiLineString(shared), frame), {"id": r["id"]}))
        # a route wholly on other routes' corridors has no line or number of its own on the map
        lit_overrun(r["ref"], lines + shared, path, router)
        shown = lines or shared
        if not shown:
            warn(f"{r['ref']} has nothing drawn")
            continue
        geom = to_lonlat(shown[0] if len(shown) == 1 else MultiLineString(shown), frame)
        if lines:
            road_features.append(feature(geom, {
                "id": r["id"], "ref": r["ref"], "class": r["class"], "network": r["network"],
                "name_zh": r["names"]["zh"], "name_en": r["names"]["en"]}))
        longest = max(shown, key=lambda ln: ln.length)
        ent = entities.setdefault(r["id"], {**r, "source": "generated:feeder-roads"})
        if "crossing" in r:  # this territory's part, joined to the other's through the tunnel by merge_crossings
            ent = cross_part(ent, territory["id"], road_via[r["id"]], path, router, frame)
        ent.update({"kind": "route", "bbox": bbox_lonlat(geom), "ancestors": in_territory,
                    "center": list(point_lonlat(frame, *longest.interpolate(0.5, normalized=True).coords[0]).coords[0]),
                    "stats": {"length_km": round(frame.km(sum(line_length_km(ln.coords) for ln in shown)), 1)}})
        if r["network"].startswith("territorial_") and territory.get("route_shield"):
            ent["shield_style"] = territory["route_shield"]
        if r["network"] in SEGMENTED_NETWORKS:
            ent["segments"] = route_segments(path, router, dist_r, 4, frame, [d["id"] for d in districts])
            for sg in ent["segments"]:
                i0, i1 = sg["_span"]
                sg["lines"] = drawn_lonlat(lit_along(r["ref"], path, i0, i1, False)) or [sg["line"]]
                del sg["line"]
            # travel length, including junction stretches drawn under another route's number
            ent["stats"]["length_km"] = round(sum(s["km"] for s in ent["segments"]), 1)
        if r["network"] in standards:
            engineer(ent, path, standards[r["network"]], router, r["ref"] if r["network"] != "municipal_road" else None,
                     unlimited=r.get("unlimited", False), undersea=r.get("undersea", False), eid=r["id"])
            for kind, names in r.get("structure_names", {}).items():
                if kind in ent["structures"]:
                    ent["structures"][kind]["names"] = names
        for sg in ent.get("segments", []):
            sg.pop("_span", None)


def _export_streets(x: SimpleNamespace) -> None:
    """Streets, one entity per named street, buildings and parks."""
    world, frame, districts, district_city, city_index, dist_polys, street_out, entities, eng, density_of = \
        x.world, x.frame, x.districts, x.district_city, x.city_index, x.dist_polys, x.street_out, x.entities, x.eng, x.density_of
    ss = eng.get("street_speed", {})

    def street_speed(st):
        return None if density_of(districts[st.district]["id"]) < ss.get("outer_density", 0) else ss.get("limit")

    street_features, street_named, named_parts = [], [], {}
    x.street_features, x.street_named = street_features, street_named
    for city, sts, _, _ in street_out:
        for st in sts:
            geom = to_lonlat(st.geom, frame)
            props = {"class": st.cls, "name_zh": st.names["zh"], "name_en": st.names["en"]}
            if st.cls == "local":
                street_features.append(tile_minzoom(feature(geom, props), STREET_MINZOOM[st.cls]))
                continue
            rid = derived_id("rte", f"street:{city['id']}:{st.names['zh']}")
            props = {"id": rid, **props}
            street_features.append(tile_minzoom(feature(geom, props), STREET_MINZOOM[st.cls]))
            named_parts.setdefault(rid, (city, st, props, []))[3].append(st.geom)
    for rid, (city, st, props, parts) in named_parts.items():
        # one entity per name: a canon avenue may run through several districts
        geom_km = shapely.union_all(parts)
        geom = to_lonlat(geom_km, frame)
        street_named.append(feature(geom, props))
        via = [districts[i]["id"] for i in range(len(districts)) if district_city[i] == city_index[city["id"]]
               and dist_polys[i].intersection(geom_km).length > 0.02]
        longest = max(streets.pieces(geom_km), key=lambda q: q.length)
        entities[rid] = {
            "id": rid, "kind": "route", "network": f"{st.cls}_street", "class": st.cls, "status": st.status,
            "names": st.names, "via": via or [districts[st.district]["id"]], "source": "generated:streets",
            "ancestors": [city["id"], *world.ancestors(city["id"])],
            "bbox": bbox_lonlat(geom),
            "center": list(point_lonlat(frame, *longest.interpolate(0.5, normalized=True).coords[0]).coords[0]),
            "stats": {"length_km": round(frame.km(geom_km.length), 2)},
            "speed": {"limits": [street_speed(st)]},
        }
    street_relations(x, {rid: shapely.union_all(parts) for rid, (_, _, _, parts) in named_parts.items()})
    if street_out:
        log(f"  {len(street_features)} streets, {len(street_named)} named arterials and collectors")
    x.to_map = to_map = lambda g: to_lonlat(affinity.scale(g, 1 / frame.scale, 1 / frame.scale, origin=(0, 0)), frame, 6)
    x.building_features = building_features = [tile_minzoom(feature(to_map(g), {"class": cls}), BUILDING_MINZOOM) for cls, g in x.building_out]
    x.park_features = park_features = [tile_minzoom(feature(to_map(g), {"class": "park"}), BUILDING_MINZOOM) for g in x.park_out]
    if x.building_out:
        log(f"  {len(building_features)} buildings, {len(park_features)} parks, {len(x.sites)} landmark sites")


ALONG_KM = 0.06  # a landmark site this close to a street (real km) stands on it


def street_relations(x: SimpleNamespace, geoms: dict) -> None:
    """Each named street's card lists the named streets it crosses and the landmark sites on it (M137), both in
    order from one end; the streets are in design km, the sites in real km."""
    rids = list(geoms)
    if not rids:
        return
    tree = shapely.STRtree([geoms[r] for r in rids])
    pids = list(x.sites)
    site_geoms = [affinity.scale(x.sites[p][0], 1 / x.frame.scale, 1 / x.frame.scale, origin=(0, 0)) for p in pids]
    site_tree = shapely.STRtree(site_geoms) if pids else None
    near = ALONG_KM / x.frame.scale
    for rid in rids:
        g = geoms[rid]
        axis = max(streets.pieces(g), key=lambda q: q.length)
        at = lambda geom: axis.project(geom.centroid if geom.geom_type != "Point" else geom)
        crosses = []
        for j in tree.query(g, predicate="intersects"):
            other = rids[j]
            if other != rid:
                crosses.append((at(g.intersection(geoms[other])), other))
        ent = x.entities[rid]
        if crosses:
            ent["crosses"] = [o for _, o in sorted(crosses)]
        if site_tree is not None:
            on = [(at(site_geoms[j]), pids[j]) for j in site_tree.query(g, predicate="dwithin", distance=near)]
            if on:
                ent["along"] = [p for _, p in sorted(on)]


def road_crossings(x: SimpleNamespace) -> None:
    """A city road's card lists the routes it meets, in order from its start (M137): any other road that shares
    a cell of its path."""
    for r, path in x.road_out:
        if r["network"] != "municipal_road" or r["id"] not in x.entities:
            continue
        first = {}
        for i, c in enumerate(path):
            first.setdefault(c, i)
        met = {}
        for r2, p2 in x.road_out:
            if r2["id"] == r["id"]:
                continue
            hits = [first[c] for c in p2 if c in first]
            if hits:
                met[r2["id"]] = min(met.get(r2["id"], len(path)), min(hits))
        if met:
            x.entities[r["id"]]["crosses"] = sorted(met, key=met.get)


def _export_skyways(x: SimpleNamespace) -> None:
    # Skyways: enclosed walkways over the arterials and collectors within skyways_km of a district's
    # centre, with a short link to each landmark near them.
    districts, entities, to_map = x.districts, x.entities, x.to_map
    x.skyway_features = skyway_features = []
    for _, _, ctx, city_sites in x.street_out:
        for i, c in ctx.items():
            if not c.get("skyways_km"):
                continue
            zone = c["built"].intersection(Point(c["core"]).buffer(c["skyways_km"], quad_segs=32))
            mains = [g for cls, g in c["lines"] if cls in ("arterial", "collector")]
            net = shapely.union_all(mains).intersection(zone) if mains else None
            if net is None or net.is_empty:
                continue
            links = [LineString(nearest_points(site.boundary, net)) for _, site, _, j in city_sites
                     if j == i and 0 < site.distance(net) < SKYWAY_LINK_KM]
            parts = [p for p in streets.pieces(net) if p.length > 0.05] + links
            skyway_features += [feature(to_map(p), {"class": "skyway"}) for p in parts]
            entities[districts[i]["id"]].setdefault("stats", {})["skyways_km"] = round(sum(p.length for p in parts), 1)
            log(f"  {c['name']}: {sum(p.length for p in parts):.0f} km of skyways")


def _export_rail(x: SimpleNamespace) -> None:
    """Railway and metro lines, their cards, and the stations."""
    world, spec, frame, s, territory, districts, entities, in_territory = x.world, x.spec, x.frame, x.s, x.territory, x.districts, x.entities, x.in_territory
    rail_out, rail_drawn, rail_router, rail_lines, stop_index, stations, metro_lines = \
        x.rail_out, x.rail_drawn, x.rail_router, x.rail_lines, x.stop_index, x.stations, x.metro_lines
    eng, standards, engineer, lit_overrun, overruns, shared_features = x.eng, x.standards, x.engineer, x.lit_overrun, x.overruns, x.shared_features
    rail_network = {r["id"]: r["network"] for r, _, _ in rail_out}
    x.rail_features = rail_features = [feature(to_lonlat(ln, frame), {"network": rail_network[rid], "role": "track"})
                                       for rid, runs in rail_drawn.items() for _, ln in runs]
    x.station_features = station_features = []

    def add_line(eid, line_km, props, decimals=5, drawn=None):
        """drawn: the line as the map draws it (the track it owns), if not line_km itself."""
        geom = to_lonlat(line_km, frame, decimals)
        rail_features.append(feature(to_lonlat(drawn, frame, decimals) if drawn is not None else geom, {"id": eid, "role": "line", **props}))
        mid = line_km.interpolate(0.5, normalized=True)
        return {"bbox": bbox_lonlat(geom), "center": list(point_lonlat(frame, mid.x, mid.y).coords[0]),
                "stats": {"length_km": round(frame.km(line_km.length), 1)}}

    rail_paths = {r["id"]: path for r, _, path in rail_out}
    rail_pos = {rid: [(run, ln, run_positions(run, ln, rail_router.xy)) for run, ln in runs] for rid, runs in rail_drawn.items()}
    for r, full, ids in rail_lines:
        ent = entities[r["id"]]
        if "crossing" in r:
            ent = cross_part(ent, territory["id"], stops_here(r, territory["id"], lambda v: v in stop_index), rail_paths[r["id"]], rail_router, frame)
        own_lines = [ln for _, ln in rail_drawn[r["id"]]]
        others = [(run, ln, pos) for rid, runs in rail_pos.items() if rid != r["id"] for run, ln, pos in runs]
        shared = drawn_along(rail_paths[r["id"]], others)
        # a line wholly on other lines' track is clicked and lit on that track
        lit_overrun(r["names"]["zh"], own_lines + shared if own_lines else shared, rail_paths[r["id"]], rail_router)
        own = MultiLineString(own_lines or shared)
        if shared and own_lines:
            shared_features.append(feature(to_lonlat(MultiLineString(shared), frame), {"id": r["id"]}))
        ent.update({"class": "rail", "via": ids, "ancestors": in_territory, **add_line(r["id"], full, {"network": r["network"], "color": r.get("color"),
                                                                        "name_zh": r["names"]["zh"], "name_en": r["names"]["en"]}, drawn=own)})
        if r.get("maglev"):
            ent["maglev"] = r["maglev"]
        if r.get("conventional"):
            ent["conventional"] = True
        if rail_std := standards.get(rail_standard(r)):
            built_here = sum(1 for sid in dict.fromkeys(ids) if stations[sid]["lines"][0] == r["id"])
            engineer(ent, rail_paths[r["id"]], rail_std, rail_router, r["id"], built_here, undersea=r.get("undersea", False))
            for kind, names in r.get("structure_names", {}).items():
                if kind in ent["structures"]:
                    ent["structures"][kind]["names"] = names
            ent["tech"] = {**rail_std.get("tech", {}), **r.get("tech", {})}
    if overruns:
        warn(f"lit beyond its own path when clicked: {overruns}")
    else:
        log("  ok   every route and railway lit only along its own path")
    for ml in metro_lines:
        line_km = affinity.scale(ml["geom"], 1 / s, 1 / s, origin=(0, 0))
        entities[ml["id"]] = {
            "id": ml["id"], "kind": "route", "network": "metro", "class": "metro", "status": "generated", "names": ml["names"],
            "color": ml["color"], "via": ml["stations"], "ancestors": [ml["city"], *world.ancestors(ml["city"])], "source": "generated:metro",
            **({"notes": ml["notes"]} if "notes" in ml else {}),
            "tech": {**eng.get("metro_tech", {}), **(spec.get("metro") or {}).get("tech", {})},
            **add_line(ml["id"], line_km, {"network": "metro", "color": ml["color"], "ref": str(ml["n"]),
                                           "name_zh": ml["names"]["zh"], "name_en": ml["names"]["en"]}, 6),
        }
    rail_ids = {r["id"] for r, _, _ in rail_lines}
    metro_color = {ml["id"]: ml["color"] for ml in metro_lines}
    for sid, st in stations.items():
        pt = point_lonlat(frame, *st["xy"])
        lon, lat = pt.coords[0]
        lines = list(dict.fromkeys(st["lines"]))
        rail = any(ln in rail_ids for ln in lines)
        metro = [ln for ln in lines if ln in metro_color]
        station_features.append(feature(pt, {"id": sid, "kind": "freight" if st.get("freight") else "rail" if rail else "metro", "transfer": len(lines) > 1,
                                             "color": metro_color[metro[0]] if metro else None,
                                             "name_zh": st["names"]["zh"], "name_en": st["names"]["en"]}))
        d = districts[st["district"]]
        entities[sid] = {"id": sid, "kind": "place", "subtype": "station", "status": "generated", "names": st["names"], "in": d["id"],
                         "lines": lines, "ancestors": [d["id"], *world.ancestors(d["id"])],
                         "source": "generated:railways" if rail else "generated:metro",
                         "center": [lon, lat], "bbox": [lon - 0.004, lat - 0.002, lon + 0.004, lat + 0.002]}


def _road_graph(x: SimpleNamespace) -> None:
    """The routable road graph, with a node at every city, district and tunnel portal."""
    frame, territory, cities, districts, district_city, poles, core, node, router, road_out, road_via, graph = \
        x.frame, x.territory, x.cities, x.districts, x.district_city, x.poles, x.core, x.node, x.router, x.road_out, x.road_via, x.graph
    terminals = {c["id"]: node[ci] for ci, c in enumerate(cities)}
    terminals.update({d["id"]: node[district_city[i]] if i == core[district_city[i]] else router.cell(*poles[i])
                      for i, d in enumerate(districts)})
    terminals.update({f"{PORTAL}:{territory['id']}:{r['id']}": path[-1] if road_via[r["id"]][-1] == PORTAL else path[0]
                      for r, path in road_out if PORTAL in road_via.get(r["id"], ())})
    def kmh(r, path):  # a route not engineered here (a tunnel that starts at its stop) drives at its grade's floor
        return x.step_kmh.get(r["id"]) or [x.standards[r["network"]]["speed"]["min"]] * max(len(path) - 1, 0)

    node_cells, edges, places = build_graph(
        [(ri, r["class"], path, kmh(r, path)) for ri, (r, path) in enumerate(road_out)], terminals, router.nx, frame.km(router.res))

    def ll(xy):
        return [round(v, 5) for v in frame.to_lonlat(np.asarray(xy))]

    graph["roads"] = [r["id"] for r, _ in road_out]
    graph["nodes"] = [ll(router.xy(c)) for c in node_cells]
    for a, b, length, minutes, ri, chain in edges:
        pts = np.array([router.xy(c) for c in chain])
        line = smooth_line(pts, 0.7, 3) if len(pts) > 2 else LineString(pts)
        graph["edges"].append([a, b, length, minutes, ri, [ll(p) for p in line.coords]])
    graph["places"] = places
    log(f"  road graph: {len(node_cells)} nodes, {len(edges)} edges")
    road_crossings(x)


def _export_landforms(x: SimpleNamespace) -> None:
    """Sea depth bands, glaciers, the named coastal landforms, peaks and passes, and archipelagos; then the
    setting's expectations."""
    world, spec, g, frame, ice, coast_feats, label_features, elev_stats, entities = \
        x.world, x.spec, x.g, x.frame, x.ice, x.coast_feats, x.label_features, x.elev_stats, x.entities
    x.bath_features = [feature(to_lonlat(p, frame), {"band": int(b)}) for b, p in sorted(x.bath_polys.items()) if b < 3]

    x.coast_features, x.glacier_features = coast_features, glacier_features = [], []
    ice_names = {id(c): fe for c, fe in coast_feats["matched"] if c["kind"] == "glacier"}
    for c in ice:
        poly = polygonize_labels(np.where(c["mask"], 0, -1), g.res).get(0)
        if poly is None:
            continue
        c["geom"] = poly
        fe = ice_names.get(id(c))
        glacier_features.append(feature(to_lonlat(poly, frame), {"id": fe["id"], "name_zh": fe["names"]["zh"], "name_en": fe["names"]["en"]} if fe else {}))
    for c, fe in coast_feats["matched"]:
        x_, y = c["at"]
        pt = point_lonlat(frame, x_, y)
        props = {"id": fe["id"], "kind": fe["subtype"], "name_zh": fe["names"]["zh"], "name_en": fe["names"]["en"]}
        m = c["metrics"]
        major = frame.km2(m.get("area_km2", 0)) >= MAJOR_LANDFORM_KM2 if c["kind"] in ("bay", "fjord") else \
            frame.km(m.get("prominence_km", 0)) >= MAJOR_CAPE_KM if c["kind"] == "cape" else \
            m.get("prominence_m", 0) >= MAJOR_PEAK_PROMINENCE_M if c["kind"] == "peak" else False
        label_features.append(feature(pt, {**props, "rank": 5, "major": major,
                                           **({"elev": int(m["elev_m"])} if "elev_m" in m else {})}))
        stats = {}
        if "elev_m" in m:
            stats["elevation_m"] = int(m["elev_m"])
        if "prominence_m" in m:
            stats["prominence_m"] = int(m["prominence_m"])
        if c.get("geom") is not None:
            geom = to_lonlat(c["geom"], frame)
            if c["kind"] != "glacier":
                coast_features.append(feature(geom, props))
            bbox = bbox_lonlat(geom)
            stats["area_km2_mapped"] = round(frame.km2(c["geom"].area), 1)
        else:
            lon, lat = pt.coords[0]
            bbox = [lon - 0.12, lat - 0.06, lon + 0.12, lat + 0.06]
        if "length_km" in m and c["kind"] == "fjord":
            stats["length_km"] = round(frame.km(m["length_km"]), 1)
        if "width_km" in m:
            stats["width_km"] = round(frame.km(m["width_km"]), 1)
        if "drainage_km2" in m:
            stats["drainage_km2"] = round(frame.km2(m["drainage_km2"]))
        if c.get("mask") is not None:
            stats.update(elev_stats(block_upsample(c["mask"], g.shape)))
        entities[fe["id"]].update({"bbox": bbox, "center": list(pt.coords[0]), "stats": stats,
                                   "ancestors": [c["district"], *world.ancestors(c["district"])]})
    # Archipelagos: a named group of the named islands listed in `islands`.
    island_of = {fe["id"]: c for c, fe in coast_feats["matched"] if c["kind"] == "island" and c.get("geom") is not None}
    for fe in world.region_features(spec):
        if fe["subtype"] != "archipelago":
            continue
        members = [island_of[i] for i in fe.get("islands", []) if i in island_of]
        if not members:
            warn(f"{fe['id']} {fe['names']['zh']}: none of its islands were found")
            continue
        geom = shapely.union_all([c["geom"] for c in members])
        at = shapely.convex_hull(geom).centroid
        pt = point_lonlat(frame, at.x, at.y)
        props = {"id": fe["id"], "kind": "archipelago", "name_zh": fe["names"]["zh"], "name_en": fe["names"]["en"]}
        label_features.append(feature(pt, {**props, "rank": 4, "major": True}))
        chains = [[c["district"], *world.ancestors(c["district"])] for c in members]
        common = [a for a in chains[0] if all(a in ch for ch in chains)]
        entities[fe["id"]].update({"bbox": bbox_lonlat(to_lonlat(geom, frame)), "center": list(pt.coords[0]),
                                   "stats": {"area_km2_mapped": round(frame.km2(geom.area), 1), "islands": len(members)},
                                   "ancestors": common})
    check_expectations(spec.get("expect", {}), entities)


def _terrain_tiles(x: SimpleNamespace) -> None:
    """The terrain tiles, the ground height at each division's centre, and the region's manifest entry."""
    world, g, frame, territory, land, elev, lakes = x.world, x.g, x.frame, x.territory, x.land, x.elev, x.lakes
    log("writing terrain tiles")
    bounds = frame.bounds_lonlat()
    dem = np.where(land, np.maximum(lake_basins(elev, lakes, g.res), 1.0), SEA_LEVEL_M)
    n = cached_dem_tiles(x.dem_dir, territory["id"], dem, g, frame, bounds, zoom_range(world.generators), x.use_cache)
    log(f"  {n} tiles")
    for e, (cx, cy) in x.centres:  # the ground the map shows at the division's centre, for the climate model
        h = ndimage.map_coordinates(dem, [[cy / g.res - 0.5], [cx / g.res - 0.5]], order=1, mode="nearest")[0]
        e["stats"]["elev_center_m"] = round(max(float(h), 0.0), 1)
    x.meta = {
        "id": territory["id"],
        "bounds": bbox_lonlat(x.terr_ll),
        "frame_bounds": [round(v, 5) for v in bounds],
        "center": list(point_lonlat(frame, *pole_of_inaccessibility(land, g.xs, g.ys)).coords[0]),
        "quality": {"max_city_area_error": round(x.city_err, 4), "max_district_area_error": round(x.dist_err, 4)},
    }
