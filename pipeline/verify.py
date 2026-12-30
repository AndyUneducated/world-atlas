"""Check the built map data in public/data/ against invariants that earlier bugs broke.

    python pipeline/verify.py                 # after build.py, before tiles.py (it reads the GeoJSON tiles.py packs)
    python pipeline/verify.py --only people   # only the checks whose title contains "people"
    python pipeline/verify.py --all           # every offender of a failed check, not the first 20

Each check prints ok or FAIL with the offenders; any FAIL exits 1. A check that crashes is reported as failed
and the others still run.
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
import os
import re
import sys
import traceback

import yaml
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import shapely
import shapely.ops
from shapely import STRtree, points
from shapely.geometry import Point, shape

sys.path.insert(0, str(Path(__file__).resolve().parent))

from atlas import belong, people, schema  # noqa: E402
from atlas.common import OUT  # noqa: E402
from atlas.grid import KM_PER_DEG_LAT, km_per_deg_lon  # noqa: E402
from atlas.region import check_expectations  # noqa: E402
from atlas.world import BACKGROUND_NETWORKS, ROOT, load_yaml, SEGMENTED_NETWORKS, World, zone_of  # noqa: E402
from tiles import TILE_LAYERS  # noqa: E402
from cardcheck import check_bilingual, check_names, check_route_structures, check_site_sizes, check_text_records  # noqa: E402

ON_LINE_M = 15  # coordinates are rounded to 4 decimals (up to 11 m), so a highlight may sit this far off its line
JOIN_M = 30  # line ends closer than this meet
MINISTRIES = ("对外事务部", "财政部", "司法部", "公共安全部", "教育、科学和文化部", "交通部", "建设部", "民政部",
              "劳动和社会保障部", "卫生和人类服务部", "自然资源和环境保护部")
# Rendered by the browser's own font (localIdeographFontFamily) rather than from glyph files: CJK ideographs,
# kana and hangul.
LOCAL_GLYPHS = ((0x3040, 0x30FF), (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xAC00, 0xD7AF), (0xF900, 0xFAFF))
LABEL_KEY = re.compile(r"^(name_|ref$|short)")
REAL_REF = r"(I|US|SR)-\d{1,3}|[A-Z]\d{1,2}"
MILITARY_REF = r"MAS-PA\d{4}"
# metres per degree of longitude at the equator and of latitude, for the checks measured in metres
M_PER_DEG_LON, M_PER_DEG_LAT = 111320, 110574


def load(name: str):
    with open(OUT / name, encoding="utf-8") as f:
        return json.load(f)


def metres(coords: np.ndarray, lat0: float) -> np.ndarray:
    return np.asarray(coords, float) * [M_PER_DEG_LON * math.cos(math.radians(lat0)), M_PER_DEG_LAT]


def components(lines: list[list], lat0: float) -> int:
    """Pieces a set of lines falls into, counting ends within JOIN_M as joined."""
    lines = [metres(ln, lat0) for ln in lines if len(ln) > 1]
    parent = list(range(len(lines)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    ends = [(i, p) for i, ln in enumerate(lines) for p in (ln[0], ln[-1])]
    geoms = [shape({"type": "LineString", "coordinates": ln.tolist()}) for ln in lines]
    tree = STRtree(geoms)
    for i, p in ends:
        for j in tree.query(points(p), predicate="dwithin", distance=JOIN_M):
            parent[find(i)] = find(int(j))
    return len({find(i) for i in range(len(lines))})


def parts(geom: dict) -> list[list]:
    return geom["coordinates"] if geom["type"] == "MultiLineString" else [geom["coordinates"]]


def check_routes(ents: dict) -> dict[str, list[str]]:
    """A click lights the route's own drawn lines and the card's district rows light their stretch (segments):
    the two must be the same line, cover the whole route and run unbroken."""
    drawn = defaultdict(list)
    for layer in ("roads", "route-shared", "rail"):
        for f in load(f"{layer}.geojson")["features"]:
            if f["properties"].get("id"):
                drawn[f["properties"]["id"]] += parts(f["geometry"])
    off, broken, unlit, undrawn = [], [], [], []
    for eid, e in ents.items():
        if e.get("kind") != "route" or e.get("network") not in BACKGROUND_NETWORKS:
            continue
        label = f"{e.get('ref') or e['names']['zh']}"
        own = drawn.get(eid, [])
        if not own:
            if e.get("stats", {}).get("length_km"):
                undrawn.append(label)
            continue
        lat0 = float(np.mean([c[1] for ln in own for c in ln]))
        if components(own, lat0) > 1:
            broken.append(f"{label} drawn in {components(own, lat0)} pieces")
        segs = e.get("segments") or []
        lines = [ln for s in segs for ln in s["lines"] if len(ln) > 1]
        if not lines:
            continue
        if (n := components(lines, lat0)) > 1:
            broken.append(f"{label} highlighted in {n} pieces")
        if (d := farthest(lines, own, lat0)) > ON_LINE_M:
            off.append(f"{label} {d:.0f} m")
        if (d := farthest(own, lines, lat0)) > ON_LINE_M:  # rows may light a stretch twice where the route doubles back
            unlit.append(f"{label} {d:.0f} m")
    return {"route rows light the drawn line": off, "routes drawn and lit unbroken": broken,
            "route rows cover the drawn route": unlit, "routes with a length are drawn": undrawn}


def farthest(lines: list[list], onto: list[list], lat0: float) -> float:
    """How far (m) the farthest vertex of `lines` lies from `onto`."""
    tree = STRtree([shape({"type": "LineString", "coordinates": metres(ln, lat0).tolist()}) for ln in onto if len(ln) > 1])
    _, dist = tree.query_nearest(points(metres(np.array([c for ln in lines for c in ln]), lat0)), return_distance=True)
    return float(dist.max())


# Codes from before the World Geographic Code (M168–M172): route numbers S-VD-109, PA-7351, X-RA-001, calling
# codes +8940, ISO 3166-2 style codes VA-40 and CN-NV, six-digit division codes in a codes field.
OLD_CODES = re.compile(r"(?<![A-Za-z0-9-])(?:[SGXP]-[A-Z]{2,3}-\d+|PA-\d{4}|\+89\d\d|\+85[1478]|(?:CN|US)-[A-Z]{2}|(?:VA|KS)-\d\d)(?![A-Za-z0-9])")


def check_codes(ents: dict) -> dict[str, list[str]]:
    """The World Geographic Code (docs/codes.md): a state's or territory's zone is the zone of its capital, its
    serials in a zone and every division's serials under its parent run 01, 02, 03… with no gaps; no text keeps
    a code of the old kinds."""
    bad, gaps, old = [], [], []
    zones = defaultdict(list)
    for eid, e in ents.items():
        c = e.get("codes") or {}
        if "zone" in c:
            cap = ents.get(e.get("capital") or "")
            if not cap or not cap.get("center"):
                bad.append(f"{e['names']['zh']}: capital {e.get('capital')!r} is not a built entity")
                continue
            if zone_of(*cap["center"]) != c["zone"]:
                bad.append(f"{e['names']['zh']}: zone {c['zone']}, capital in {zone_of(*cap['center'])}")
            zones[c["zone"]].append(int(c["numeric"][-2:]))
    kids = defaultdict(list)
    for eid, e in ents.items():
        a = (e.get("codes") or {}).get("admin")
        if a:
            kids[a.rsplit("-", 1)[0]].append(int(a.rsplit("-", 1)[1]))
    for key, nums in [*zones.items(), *kids.items()]:
        if sorted(nums) != list(range(1, len(nums) + 1)):
            gaps.append(f"{key}: {sorted(nums)}")

    def walk(v, eid):
        if isinstance(v, str):
            if m := OLD_CODES.search(v):
                old.append(f"{eid}: {m.group(0)}")
        elif isinstance(v, dict):
            for x in v.values():
                walk(x, eid)
        elif isinstance(v, list):
            for x in v:
                walk(x, eid)
    for eid, e in ents.items():
        walk(e, eid)
    return {"zones are the capitals' zones": bad, "code serials without gaps": gaps, "no old codes": sorted(set(old))}


def check_numbers(ents: dict) -> dict[str, list[str]]:
    """Route numbers run 1, 2, 3… (territorial highways 101, 102…) with no gaps, and no code uses the old OT.
    California's real-world numbers (I-5, US-101, SR-1, county routes such as G4) and Masovoly's People's Army
    road codes (MAS-PA7351, random four digits) are not a sequence."""
    series = defaultdict(list)
    old = []
    for eid, e in ents.items():
        ref = e.get("ref") or ""
        if re.fullmatch(REAL_REF, ref) or re.fullmatch(MILITARY_REF, ref):
            continue
        if m := re.fullmatch(r"(.*?)(\d+)", ref):
            series[(m.group(1), e.get("network"))].append(int(m.group(2)))
        codes = [ref, eid, *map(str, (e.get("codes") or {}).values())]
        if any(re.search(r"(^|[^A-Za-z])OT([^A-Za-z]|$)", c) for c in codes):
            old.append(f"{eid} {ref}")
    gaps = []
    for (prefix, network), nums in sorted(series.items(), key=str):
        start = 101 if network == "territorial_highway" else 1
        if sorted(nums) != list(range(start, start + len(nums))):
            gaps.append(f"{prefix}{network}: {sorted(nums)}")
    return {"route numbers without gaps": gaps, "no OT codes": old}


def check_government(world: World, ents: dict) -> dict[str, list[str]]:
    """Every state and every first-level unit of a state has the buildings world/registry/facilities.yaml lists
    for it (M149; the Chinese territories' and the US states' lists were once written here)."""
    names = {e["names"]["zh"] for e in ents.values() if e.get("kind") == "place"}
    missing = []
    for sid, fac in world.facilities.items():
        missing += [w for w in (x.format(name=ents.get(sid, {}).get("names", {}).get("zh", "")) for x in fac.get("state", [])) if w not in names]
        units = fac.get("units") or {}
        for e in ents.values():
            if e.get("subtype") != "dependency" or sid not in (e.get("ancestors") or []):
                continue
            t = e["names"]["zh"]
            want = [x.format(name=t) for x in [*units.get("all", []), *units.get((e.get("title") or {}).get("zh", ""), [])]]
            if units.get("legislature"):
                L = e.get("legislature", {})
                want += [L.get("court", {}).get("names", {}).get("zh", f"{t}最高法院"), *(f"{t}{m['ministry']['zh']}" for m in L.get("ministers", []))]
            missing += [w for w in want if w not in names]
    return {"government buildings in every territory": missing}



def check_parties(ents: dict) -> dict[str, list[str]]:
    """Every party has a leader's title and a leadership (M131), and no one holds two of its posts: the head of an
    organisation that is a party or a state office of its own may be named on that card too, and a leader outside
    government leads the party's group in the legislature."""
    out = []
    for e in ents.values():
        if e.get("kind") != "party":
            continue
        L = e.get("leadership") or {}
        if not (e.get("leader") or {}).get("title") or len(L.get("core", [])) + len(e.get("departments", [])) < 4 or not L.get("orgs") or "secretary" in e:
            out.append(f"{e['names']['zh']}: no leader's title or leadership")
            continue
        names = [e["leader"]["name"]["en"], *([e["second"]["name"]["en"]] if "second" in e else []),
                 *(d["head"]["name"]["en"] for d in e.get("departments", []) if d["head"]["name"]["en"] != "Identity unknown"),
                 *(x["name"]["en"] for x in L["core"] if x["name"]["en"] != "Identity unknown"
                   and not (x["name"] == e["leader"]["name"] and ("党团" in x["title"]["zh"] or "州议会" in x["title"]["zh"])))]
        if len(names) != len(set(names)):
            out.append(f"{e['names']['zh']}: one person holds two posts")
    return {"every party has a leadership": out}


CN_DIGIT = {"零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
CN_UNIT = {"十": 10, "百": 100, "千": 1000}


def cn_number(s: str) -> float | None:
    """A number written in Chinese or Arabic digits, with 万 and 亿 (二万四千, 4.2万, 3,600); None if it is not one."""
    s = s.replace(",", "")
    try:
        mult = 1
        if s.endswith("亿"):
            s, mult = s[:-1], 100_000_000
        if "万" in s:
            hi, lo = s.split("万", 1)
            return ((cn_number(hi) or 0) * 10_000 + (cn_number(lo) or 0)) * mult
        if re.fullmatch(r"\d+(\.\d+)?", s):
            return float(s) * mult
        total, cur = 0, 0
        for ch in s:
            if ch in CN_DIGIT:
                cur = CN_DIGIT[ch]
            elif ch in CN_UNIT:
                total += (cur or 1) * CN_UNIT[ch]
                cur = 0
            else:
                return None
        return (total + cur) * mult
    except (ValueError, TypeError):
        return None


ORGAN_CHAIN = ("congress", "committee", "politburo", "executive", "standing", "secretariat")


def check_party_structure(ents: dict) -> dict[str, list[str]]:
    """M195–M197: a party's organs larger to smaller down the chain, every department and organ head a person; nobody
    in two parties' or organisations' leaderships; a nation's government posts held by its governing parties; the
    membership the card's text gives within a fifth of the figure."""
    order, people, offices, text = [], {}, [], []
    governing = ("lead", "majority", "coalition", "allied")
    for e in ents.values():
        if e.get("kind") not in ("party", "organization"):
            continue
        chain = [o for o in e.get("organs", []) if o["key"] in ORGAN_CHAIN]
        for big, small in zip(chain, chain[1:]):
            if big["size"] <= small["size"]:
                order.append(f"{e['id']}: {big['names']['zh']} ({big['size']}) is not larger than {small['names']['zh']} ({small['size']})")
        names = [((e.get("leader") or {}) if e["kind"] == "party" else {}).get("name"), (e.get("second") or {}).get("name"), (e.get("head") or {}).get("name")]
        bodies = {x["names"]["zh"] for x in ents.values() if x.get("kind") in ("party", "organization")}
        names += [p["name"] for p in (e.get("leadership") or {}).get("core", [])]
        names += [p["name"] for p in (e.get("leadership") or {}).get("orgs", []) if p["org"]["zh"] not in bodies]  # a wing that is a party of its own
        names += [d["head"]["name"] for d in e.get("departments", []) if d["names"]["zh"] not in bodies] + [o["head"]["name"] for o in e.get("organs", []) if o.get("head")]
        names += [o["name"] for o in e.get("officers", [])]
        for n in {x["zh"] for x in names if x and x.get("zh") and x["zh"] not in ("身份不详", "身份不公开")}:
            people.setdefault(n, set()).add(e["id"])
        if e.get("kind") == "party" and e.get("members"):
            for m in re.finditer(r"党员(?:约|近|超过|逾|已达|有|共)?([0-9.,]+万?|[零一二两三四五六七八九十百千万]+)(?:多)?(?:名|人)?", (e.get("notes") or {}).get("zh", "")):
                v = cn_number(m.group(1))
                if v and v >= 100 and abs(v - e["members"]) > 0.2 * e["members"]:
                    text.append(f"{e['id']}: card says 党员{m.group(1)}, data {e['members']}")
    clash = [f"{n}: {', '.join(sorted(ids))}" for n, ids in people.items() if len(ids) > 1]
    for nid, n in ents.items():
        ex = (n.get("government") or {}).get("executive") or {}
        for o in [ex.get("head"), ex.get("deputy"), *ex.get("ministers", [])]:
            if o and (p := o.get("party")) and ents.get(p, {}).get("standing") not in governing:
                offices.append(f"{nid}: {o.get('ministry', o.get('title', {})).get('zh')} held by {p}, which does not govern")
    return {"party organs larger to smaller (M195)": order, "nobody leads two parties or organisations (M195)": clash,
            "government posts held by governing parties (M195)": offices, "party membership in card text matches data (M195)": text}


OWN_FLAG = re.compile(r"[^。\n]*(?:市旗|党旗|会旗|城旗|区旗|省旗|州旗|队旗|教旗|旗面)[^。\n]*")
FLAG_LOOKS = re.compile(r"[红蓝白黄金绿黑紫橙银]色|[红蓝白黄绿黑紫橙]底|十字|五角星|星星|图案|条纹|徽章|旗徽|镶边")
# Sentences kept on purpose: Viking Port's card tells how the territory's cross came from its own flag (M194).
FLAG_TEXT_KEPT = {"div_m41gwn"}


def check_flag_text(world: World) -> dict[str, list[str]]:
    """M194: a city's, party's or organisation's card says how its flag is used, never what it looks like: the flag's
    own notes (flag_notes) describe it, so the two cannot disagree when the flag is redrawn."""
    items = [(i, d) for i, d in world.divisions.items() if d.get("subtype") == "locality"]
    items += [(p["id"], p) for p in world.politics.get("parties", []) + (world.politics.get("organizations") or [])]
    bad = []
    for i, d in items:
        if i in FLAG_TEXT_KEPT:
            continue
        for k in ("notes", "history"):
            for m in OWN_FLAG.finditer((d.get(k) or {}).get("zh", "")):
                if FLAG_LOOKS.search(m.group(0)):
                    bad.append(f"{i} {k}: {m.group(0)[:60]}")
    return {"cards do not describe their own flag (M194)": bad}


def check_flag_records(world: World, ents: dict) -> dict[str, list[str]]:
    from atlas import flagcheck
    return flagcheck.check(world, ents)


def check_parity(world: World, ents: dict) -> dict[str, list[str]]:
    """Every island of nations carries what Ranova's has (M157): each nation with cities its key offices, backers
    and at least 20 places besides its government buildings; each city its council or appointed body and its
    flower and tree; each party its stance on the island's question (reunification on Ranova, secession on
    Vedra), and a party that holds a fixed seat or none its legal status; each island at least five trunk roads
    and three railways with cards."""
    out = []
    for spec in world.generators:
        if not world.island_rooted(spec):
            continue
        within = {spec["territory"]} | world.region_members(spec)
        nations = {k for k in within if ents.get(k, {}).get("subtype") == "country"}
        if not nations:
            continue
        cities = {k: e for k, e in ents.items() if e.get("subtype") == "locality" and nations & {k, *e.get("ancestors", [])}}
        places: dict[str, int] = {}
        for e in ents.values():
            if e.get("kind") == "place" and e.get("subtype") not in ("government", "court", "station"):
                for a in set(e.get("ancestors", [])) & nations:
                    places[a] = places.get(a, 0) + 1
        for n in sorted(nations):
            if not any(n in e.get("ancestors", []) for e in cities.values()):
                continue  # a government in exile, with no city of its own
            e, name = ents[n], ents[n]["names"]["zh"]
            if not e.get("offices"):
                out.append(f"{name}: no key offices")
            if "backers" not in (e.get("nation") or {}) and "backers" not in e:
                out.append(f"{name}: no backers")
            if places.get(n, 0) < 20:
                out.append(f"{name}: {places.get(n, 0)} places besides government buildings (at least 20)")
        for e in cities.values():
            if not e.get("council"):
                out.append(f"{e['names']['zh']}: no council")
            if not {"flower", "tree"} <= set(e.get("symbols") or {}):
                out.append(f"{e['names']['zh']}: no city flower and tree")
        unelected = {p["id"] for p in world.politics.get("parties", []) if p.get("state")}  # parties that stand in no election
        for e in ents.values():
            if e.get("kind") != "party" or not nations & set(e.get("territories") or []):
                continue
            if not (e.get("reunification") or e.get("secession")):
                out.append(f"{e['names']['zh']}: no stance on the island's question")
            if e["id"] in unelected and not e.get("legal_status"):
                out.append(f"{e['names']['zh']}: no legal status")
        # a road's via lists cities, a railway's its stations: a line belongs to the island when either is in its cities
        lines = [e for e in ents.values() if e.get("kind") == "route" and e.get("notes")
                 and any(v in cities or (ents.get(v) or {}).get("in") in cities
                         or set((ents.get(v) or {}).get("ancestors") or []) & set(cities) for v in e.get("via", []))]
        roads = sum(e.get("network") in ("territorial_highway", "territorial_expressway", "national_expressway") for e in lines)
        rails = sum(e.get("network") in ("intercity_rail", "freight_rail") for e in lines)
        if roads < 5 or rails < 3:
            out.append(f"{ents.get(spec['territory'], {}).get('names', {}).get('zh', spec['territory'])}: {roads} trunk roads and {rails} railways with cards (at least 5 and 3)")
    return {"every island of nations has what Ranova's has": out}


# Per-island floors against Ranova (M167): a new island of nations must not fall far behind the first one.
PARITY_PLACES = 0.6  # places per million people, as a share of Ranova's
PARITY_KINDS = {"hospital": 0.5, "power_station": 0.5, "factory": 0.5, "office": 0.5, "hotel": 0.5, "marketplace": 0.5,
                "school": 0.5, "air_base": 0.5, "heliport": 0.5, "lighthouse": 0.5, "depot": 0.5}
PARITY_SECONDARY_ROADS = 4  # named secondary roads with cards
PARITY_ORGANIZATIONS = 10
PARITY_CARD_ZH = 400  # characters in an airport's or a port's card


def check_island_parity(world: World, ents: dict) -> dict[str, list[str]]:
    """Every island of nations keeps up with Ranova (M167): places per million people, the key kinds of place per
    million (hospitals, power stations, factories, offices, hotels, markets, schools, air bases, heliports,
    lighthouses, depots) at least half Ranova's rate, at least four named secondary roads, ten organisations,
    and every civil airport's and port's card at least 400 characters."""
    islands = {}
    for spec in world.generators:  # an island whose own states are its countries (not China's or the United States')
        within = {spec["territory"]} | world.region_members(spec)
        nations = {k for k in within if ents.get(k, {}).get("subtype") == "country" and not k.startswith("country:")}
        if nations:
            islands[spec["_region"]] = (spec, nations)
    if "ranova" not in islands:
        return {"every island keeps up with Ranova": []}

    def tally(nations):
        pop = sum(ents[n].get("population") or 0 for n in nations) / 1e6
        cities = {k for k, e in ents.items() if e.get("subtype") == "locality" and nations & {k, *e.get("ancestors", [])}}
        mine = [e for e in ents.values() if e.get("kind") == "place" and set(e.get("ancestors", [])) & nations]
        kinds = Counter(e.get("subtype") for e in mine)
        kinds["depot"] += kinds["vehicle_depot"]
        rest = sum(n for k, n in kinds.items() if k not in ("government", "court", "station", "vehicle_depot"))
        roads = [e for e in ents.values() if e.get("kind") == "route" and e.get("network") == "municipal_road" and e.get("notes")
                 and e.get("class") == "secondary" and any(v in cities or v in nations for v in e.get("via", []))]
        orgs = [e for e in ents.values() if e.get("kind") == "organization"
                and (e.get("based") in nations or e.get("based") in cities)]
        short = [e["names"]["zh"] for e in mine if e.get("subtype") in ("airport", "port") and not e.get("military")
                 and len((e.get("notes") or {}).get("zh", "")) < PARITY_CARD_ZH]
        return pop, rest, kinds, len(roads), len(orgs), short

    rpop, rrest, rkinds, *_ = tally(islands["ranova"][1])
    out = []
    for name, (spec, nations) in islands.items():
        pop, rest, kinds, roads, orgs, short = tally(nations)
        island = (spec.get("island_names") or ents.get(spec["territory"], {}).get("names") or {}).get("zh", name)
        if name != "ranova":
            if rest < PARITY_PLACES * rrest / rpop * pop:
                out.append(f"{island}: {rest} places for {pop:.0f} million people (at least {PARITY_PLACES * rrest / rpop * pop:.0f})")
            for k, share in PARITY_KINDS.items():
                need = max(1, round(share * rkinds[k] / rpop * pop))
                if kinds[k] < need:
                    out.append(f"{island}: {kinds[k]} {k} (at least {need})")
        if roads < PARITY_SECONDARY_ROADS:
            out.append(f"{island}: {roads} named secondary roads (at least {PARITY_SECONDARY_ROADS})")
        if orgs < PARITY_ORGANIZATIONS:
            out.append(f"{island}: {orgs} organisations (at least {PARITY_ORGANIZATIONS})")
        out += [f"{island}: {n}'s card is under {PARITY_CARD_ZH} characters" for n in short]
    return {"every island keeps up with Ranova": out}


def check_stations(ents: dict) -> dict[str, list[str]]:
    """A station stands in the district it is named for and listed under."""
    divs = {f["properties"]["id"]: shape(f["geometry"]) for f in load("divisions.geojson")["features"]}
    out = [f"{e['names']['zh']} outside {ents[e['in']]['names']['zh']}" for e in ents.values()
           if e.get("subtype") == "station" and e.get("in") in divs and not divs[e["in"]].contains(Point(e["center"]))]
    return {"stations in their districts": out}


def check_expected(world: World, ents: dict) -> dict[str, list[str]]:
    """The facts the setting fixes (longest river, largest cities), on the merged data."""
    failed = []
    for spec in world.generators:
        tid = spec["territory"]
        # on an island no one state holds, its states' and provinces' land is the region's too
        within = {tid} | (world.region_members(spec) if world.island_rooted(spec) else set())
        mine = {k: e for k, e in ents.items() if within & set(e.get("ancestors", []))}
        failed += check_expectations(spec.get("expect", {}), mine)
    return {"setting's superlatives hold": failed}


def check_glyphs() -> dict[str, list[str]]:
    """Every character of a map label has a glyph: the fetched ranges or the browser's CJK font."""
    src = (ROOT / "scripts" / "fetch-glyphs.mjs").read_text(encoding="utf-8")
    starts = [int(s) for s in re.search(r"const starts = \[([\d, ]+)\]", src).group(1).split(",")]
    ok = [(s, s + 255) for s in starts] + list(LOCAL_GLYPHS)
    bad = Counter()
    # tiles.py packs these layers and removes their GeoJSON: run verify.py before it, or they go unchecked
    packed = [n for n in TILE_LAYERS if not (OUT / f"{n}.geojson").exists()]
    for p in sorted(OUT.glob("*.geojson")):
        for f in load(p.name)["features"]:
            for k, v in f["properties"].items():
                if isinstance(v, str) and LABEL_KEY.match(k):
                    for ch in v:
                        if not any(lo <= ord(ch) <= hi for lo, hi in ok):
                            bad[f"{ch} U+{ord(ch):04X} in {v}"] += 1
    title = "label characters have glyphs" + (f" (not checked, already packed by tiles.py: {', '.join(packed)})" if packed else "")
    return {title: [k for k, _ in bad.most_common()]}


def check_models(ents: dict) -> dict[str, list[str]]:
    """Climate and election results are internally consistent, and every office has its own holder."""
    climate, seats, names = [], [], []
    holders: list[tuple[str, str]] = []
    ministries = len(MINISTRIES)
    for e in ents.values():
        if e.get("nation") and "legislature" not in e:
            g, name = e.get("government", {}), e["names"]["zh"]
            if not (e.get("nation", {}).get("legislature") and g.get("executive") and g.get("judiciary")):
                seats.append(f"{name}: a nation has an executive, a legislature and a judiciary, or says it does without one")
            ex, ju = g.get("executive", {}), g.get("judiciary", {})
            commissioners = {m["name"]["en"] for m in ex.get("ministers", [])} if e["kind"] == "bloc" else set()  # a union's vice-president is one of them
            holders += [(ex[k]["name"]["en"], f"{name} {k}") for k in ("head", "deputy") if k in ex and not (k == "deputy" and ex[k]["name"]["en"] in commissioners)]
            holders += [(m["name"]["en"], f"{name} {m['ministry']['en']}") for m in ex.get("ministers", [])]
            if "name" in ju:
                holders += [(ju["name"]["en"], f"{name} presiding judge"), *((j["en"], f"{name} judge") for j in ju["judges"])]
        if e.get("kind") != "division" or e.get("subtype") not in ("dependency", "locality", "borough"):
            continue
        c = e.get("climate")
        name = e["names"]["zh"]
        ward = e["id"] in WARD_FILES_IDS
        if not c and e["subtype"] != "dependency" and not ward:  # a territory has an overview text; a ward (M238) its city's
            climate.append(f"{name}: none")
        elif c:
            m = c["months"]
            if any(len(m[k]) != 12 for k in ("hi", "lo", "precip")) or any(h < lo for h, lo in zip(m["hi"], m["lo"])) \
                    or min(m["precip"]) < 0 or not min(m["lo"]) <= c["mean_c"] <= max(m["hi"]) \
                    or c["record"]["lo"] > min(m["lo"]) or c["record"]["hi"] < max(m["hi"]):
                climate.append(f"{name}: months, mean or records out of order")
            if c.get("polar_night_days") and abs(e["center"][1]) < 66:
                climate.append(f"{name}: polar night at {e['center'][1]:.1f}°")
        for key in ("legislature", "council", "upper"):
            if not (body := e.get(key) if key != "upper" else e.get("legislature", {}).get("upper")):
                continue
            if body.get("appointed"):
                holders.append((body["head"]["name"]["en"], f"{name} {key} head"))
                continue
            won = {p["id"]: p["seats"] for p in body["parties"]}
            if sum(won.values()) != body["seats"]:
                seats.append(f"{name} {key}: parties hold {sum(won.values())} of {body['seats']} seats")
            if sum(won.get(p, 0) for p in body["government"]) * 2 <= body["seats"]:
                seats.append(f"{name} {key}: government without a majority")
            # an elected governor or mayor need not come from the chamber's majority
            for role in ("speaker",) if body.get("elected") or key == "upper" else ("head", "speaker"):
                if body.get(role, {}).get("party") not in body["government"]:
                    seats.append(f"{name} {key}: the {role}'s party is not in government")
            for role in ("head", "speaker", "deputy"):
                if role in body:
                    holders.append((body[role]["name"]["en"], f"{name} {key} {role}"))
            if "deputy" in body and body["deputy"]["party"] not in body["government"] and not body.get("elected"):
                seats.append(f"{name} {key}: the deputy's party is not in government")
            holders += [(a["name"]["en"], f"{name} {a['names']['en']}") for a in body.get("agencies", [])]
            if key == "legislature":
                cabinet = [body["head"]["party"]] if body.get("elected") else body["government"]
                if body.get("elected"):
                    if not body["head"].get("party") or not 50 <= body["head"]["vote"] <= 100:
                        seats.append(f"{name}: an elected governor has a party and won the general election")
                elif "party" in body.get("governor", {}):  # a premier who is also head of state has no governor
                    seats.append(f"{name}: the governor belongs to no party")
                if (op := body.get("opposition")) and op["party"] in body["government"]:
                    seats.append(f"{name}: the leader of the opposition's party is in government")
                ms = body.get("ministers", [])
                held = {p: sum(m.get("party") == p for m in ms) for p in cabinet}
                experts = sum("party" not in m for m in ms)
                if (len({m["id"] for m in ms}) != len(ms) or len(ms) != ministries or {m["party"] for m in ms if "party" in m} - set(cabinet)
                        or not all(held.values()) or experts > 4 or {c["id"]: c["seats"] for c in body["cabinet"]} != held):
                    seats.append(f"{name}: the cabinet is not the {ministries} ministries, each governing party holding one or more, at most 4 non-partisan")
                if not 6 <= 1 + len(body["court"].get("judges", [])) <= 12:
                    seats.append(f"{name}: the court has {1 + len(body['court'].get('judges', []))} judges, not 6 to 12")
                if "governor" in body:
                    holders.append((body["governor"]["name"]["en"], f"{name} governor"))
                holders.append((body["court"]["name"]["en"], f"{name} chief justice"))
                holders += [(m["name"]["en"], f"{name} {m['ministry']['en']}") for m in ms]
                holders += [(j["en"], f"{name} judge") for j in body["court"].get("judges", [])]
    seen: dict[str, str] = {}
    for who, post in holders:
        if who in seen:
            names.append(f"{who}: both {seen[who]} and {post}")
        seen.setdefault(who, post)
    return {"climate in order": climate, "seats add up, governments hold a majority, offices filled": seats, "no one holds two offices": names}


def check_terrain(manifest: dict) -> dict[str, list[str]]:
    """The terrain archive covers the zooms and bounds the manifest gives the map."""
    from pmtiles.reader import MmapSource, Reader

    dem, bad = manifest["dem"], []
    with open(OUT / dem["url"], "rb") as f:
        h = Reader(MmapSource(f)).header()
    if (h["min_zoom"], h["max_zoom"]) != (dem["minzoom"], dem["maxzoom"]):
        bad.append(f"archive zooms {h['min_zoom']}–{h['max_zoom']}, manifest {dem['minzoom']}–{dem['maxzoom']}")
    box = [h["min_lon_e7"] / 1e7, h["min_lat_e7"] / 1e7, h["max_lon_e7"] / 1e7, h["max_lat_e7"] / 1e7]
    if any(abs(a - b) > 1e-5 for a, b in zip(box, dem["bounds"])):
        bad.append(f"archive bounds {box}, manifest {dem['bounds']}")
    return {"terrain archive matches the manifest": bad}


ROUND_FIT = 0.075  # a border within this share of its radius of a circle, on average, is drawn as one
ROUND_FIT_LARGE = 0.045  # the same for circles wider than ROUND_LARGE_KM, where long straight edges fit loosely
ROUND_LARGE_KM = 60
ROUND_SPAN = math.radians(160)  # over this much of the circle
ROUND_MIN_KM = 5


def check_round_borders(ents: dict) -> dict[str, list[str]]:
    """No border between divisions is a circle or a long arc of one (M110): growing a small division from
    its seed draws a disc, and two weighted-diagram cells meet along a circle, and no real border looks
    like either. The coast is left out; each inland stretch of a division's outline is fitted to a circle."""
    feats = [(f["properties"]["id"], shape(f["geometry"])) for f in load("divisions.geojson")["features"]
             if f["properties"].get("id") in ents]
    ids = {i for i, _ in feats}
    coast = shapely.union_all([g for i, g in feats if ents[i].get("parent") not in ids]).boundary
    bad = []
    for i, g in feats:
        lat0 = g.centroid.y
        kx, ky = km_per_deg_lon(lat0), KM_PER_DEG_LAT
        km = lambda geom: shapely.transform(geom, lambda a: np.column_stack([a[:, 0] * kx, a[:, 1] * ky]))
        x0, y0, x1, y1 = g.bounds
        near = coast.intersection(shapely.box(x0 - 0.05, y0 - 0.05, x1 + 0.05, y1 + 0.05))
        inland = km(g.boundary).difference(km(near).buffer(0.6)) if not near.is_empty else km(g.boundary)
        for ln in shapely.get_parts(shapely.line_merge(inland) if inland.geom_type == "MultiLineString" else inland):
            if ln.geom_type != "LineString" or ln.length < ROUND_MIN_KM:
                continue
            xy = np.array([ln.interpolate(t).coords[0] for t in np.linspace(0, ln.length, max(24, int(ln.length / 0.4)))])
            x, y = xy[:, 0], xy[:, 1]
            c, *_ = np.linalg.lstsq(np.column_stack([x, y, np.ones_like(x)]), x * x + y * y, rcond=None)
            cx, cy = c[0] / 2, c[1] / 2
            r = math.sqrt(max(c[2] + cx * cx + cy * cy, 1e-9))
            fit = float(np.sqrt(np.mean((np.hypot(x - cx, y - cy) - r) ** 2))) / r
            span = abs(float(np.unwrap(np.arctan2(y - cy, x - cx))[-1] - np.arctan2(y[0] - cy, x[0] - cx)))
            if span > ROUND_SPAN and fit < (ROUND_FIT if r < ROUND_LARGE_KM else ROUND_FIT_LARGE):
                bad.append(f"{ents[i]['names']['zh']} ({i}): {math.degrees(span):.0f}° of a {r:.1f} km circle, off by {fit:.1%}")
                break
    return {"no round borders": bad}


SHARED_RAIL_KM = 3  # no railway runs on another's alignment for longer than this (M112)
SHARED_ROAD_KM = 20  # nor a road, beyond the narrow coasts, passes and city approaches the terrain forces


BACK_ALONG_KM = 12  # a route that travels this far and more ...
BACK_RATIO = 4  # ... and comes back within this share of it, across land, doubles back (M125, the owner's rule)
BACK_FLOOR_KM = 0.5
RING_THIN = 0.15  # a ring doubles back only where the loop it runs out and back round is thinner than this (area over along x across); elsewhere its sides face each other across what it rings
HOOK_KM = 2  # an end that turns back on the route for more than this is a hook
HOOK_ANGLE = math.radians(120)


def route_lines(ents: dict) -> dict[str, list]:
    drawn = defaultdict(list)
    for layer in ("roads", "route-shared", "rail"):
        for f in load(f"{layer}.geojson")["features"]:
            if (eid := f["properties"].get("id")) in ents and f["properties"].get("role", "line") == "line":
                drawn[eid] += [ln for ln in parts(f["geometry"]) if len(ln) > 1]
    return drawn


def distinct(lines: list[list], lat0: float) -> list[list]:
    """A route's drawn pieces less those lying wholly along another (a stretch drawn both as its own and as shared)."""
    geoms = sorted(((shapely.LineString(metres(ln, lat0)), ln) for ln in lines), key=lambda t: t[0].length, reverse=True)
    keep, kept = [], []
    for g, ln in geoms:
        dense = shapely.get_coordinates(shapely.segmentize(g, JOIN_M))
        if not kept or float(STRtree(kept).query_nearest(points(dense), return_distance=True)[1].max()) > JOIN_M:
            keep.append(ln)
            kept.append(g)
    return keep


def free_ends(lines: list[list], lat0: float) -> list[np.ndarray]:
    """Ends of a route's drawn pieces that meet no other piece, counting ends within JOIN_M as one."""
    ms = [metres(ln, lat0) for ln in lines]
    tree = STRtree([shape({"type": "LineString", "coordinates": m.tolist()}) for m in ms])
    out = []
    for i, m in enumerate(ms):
        if np.hypot(*(m[0] - m[-1])) <= JOIN_M:
            continue  # a piece closed on itself, like a ring drawn in one
        for p in (m[0], m[-1]):
            if any(j != i for j in tree.query(points(p), predicate="dwithin", distance=JOIN_M)):
                continue
            if all(np.hypot(*(p - q)) > JOIN_M for q in out):
                out.append(p)
    return out


def ordered_xy(lines: list[list], lat0: float) -> np.ndarray | None:
    """The route's drawn line from end to end in metres, when its pieces join into one."""
    merged = shapely.line_merge(shapely.MultiLineString([metres(ln, lat0) for ln in lines]))
    if merged.geom_type != "LineString":
        parts_ = list(merged.geoms)
        xy = list(np.asarray(parts_.pop(0).coords))
        while parts_:
            k, flip, _ = min(((k, f, np.hypot(*(np.asarray(g.coords)[-1 if f else 0] - xy[-1])))
                              for k, g in enumerate(parts_) for f in (False, True)), key=lambda t: t[2])
            if _ > JOIN_M:
                return None
            c = np.asarray(parts_.pop(k).coords)
            xy += list(c[::-1] if flip else c)
        return np.array(xy)
    return np.asarray(merged.coords)


def check_shapes(ents: dict) -> dict[str, list[str]]:
    """A road or railway has one start and one end (a ring none): a branch under the same number is its
    own route. It does not double back on itself across land, nor hook back at an end (M125)."""
    feats = [(f["properties"]["id"], shape(f["geometry"])) for f in load("divisions.geojson")["features"]
             if f["properties"].get("id") in ents]
    ids = {i for i, _ in feats}
    land = shapely.union_all([g for i, g in feats if ents[i].get("parent") not in ids])
    ends, back, hooks = [], [], []
    for eid, lines in route_lines(ents).items():
        e = ents[eid]
        if e.get("kind") != "route":
            continue
        label = f"{e.get('ref') or e['names']['zh']} {e['names']['zh']}" if e.get("ref") else e["names"]["zh"]
        lat0 = float(np.mean([c[1] for ln in lines for c in ln]))
        lines = distinct(lines, lat0)
        n = len(free_ends(lines, lat0))
        if n != (0 if e.get("ring") else 2):
            ends.append(f"{label}: {n} ends")
        if n > 2 or (xy := ordered_xy(lines, lat0)) is None:
            continue
        line = shape({"type": "LineString", "coordinates": xy.tolist()})
        s = np.arange(0, line.length, 500.0)
        p = np.array([line.interpolate(v).coords[0] for v in s])
        worst = None
        for i in range(0, len(p), 2):
            d = np.maximum(np.hypot(*(p[i + 1:] - p[i]).T), BACK_FLOOR_KM * 1000)
            along = s[i + 1:] - s[i]
            if e.get("ring"):
                along = np.minimum(along, line.length - along)
            for k in np.nonzero((along > BACK_ALONG_KM * 1000) & (along > BACK_RATIO * d))[0]:
                j = i + 1 + k
                if worst and along[k] / d[k] <= worst[0]:
                    continue
                if e.get("ring"):
                    loop = p[i:j + 1] if s[j] - s[i] <= line.length / 2 else np.vstack([p[j:], p[:i + 1]])
                    area = 0.5 * abs(float(np.dot(loop[:, 0], np.roll(loop[:, 1], 1)) - np.dot(loop[:, 1], np.roll(loop[:, 0], 1))))
                    if area > RING_THIN * along[k] * d[k]:
                        continue
                kx = M_PER_DEG_LON * math.cos(math.radians(lat0))
                chord = shapely.LineString([(p[i][0] / kx, p[i][1] / M_PER_DEG_LAT), (p[j][0] / kx, p[j][1] / M_PER_DEG_LAT)])
                if chord.length == 0 or chord.intersection(land).length / chord.length > 0.9:
                    worst = (along[k] / d[k], along[k] / 1000, d[k] / 1000, chord.coords[0])
        if worst:
            back.append(f"{label}: back within {worst[2]:.1f} km after {worst[1]:.0f} km, from {worst[3][0]:.3f}, {worst[3][1]:.3f}")
        if e.get("ring"):
            continue
        for end in (xy, xy[::-1]):
            seg = end[:2]
            run = np.cumsum(np.hypot(*np.diff(end, axis=0).T))
            k = int(np.searchsorted(run, HOOK_KM * 1000))
            if k + 2 >= len(end):
                continue
            a, b = end[0] - end[k], end[k] - end[min(len(end) - 1, int(np.searchsorted(run, 3 * HOOK_KM * 1000)))]
            if np.linalg.norm(a) and np.linalg.norm(b) and math.acos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1)) > HOOK_ANGLE:
                hooks.append(f"{label}: hooks back at the end near {seg[0][0] / (M_PER_DEG_LON * math.cos(math.radians(lat0))):.3f}, {seg[0][1] / M_PER_DEG_LAT:.3f}")
    return {"routes have one start and one end": ends, "routes do not double back": back, "route ends do not hook back": hooks}


INTRO_LONG, INTRO_SHORT = 800, 400  # zh characters of a card's intro (M116, the owner's rule)


def intro_length(e: dict) -> int:
    """zh characters of a card's intro, notes and background, whitespace excluded."""
    return sum(len(re.sub(r"\s", "", e[k].get("zh", ""))) for k in ("notes", "background") if isinstance(e.get(k), dict))


ROADS = ("national_expressway", "territorial_expressway", "territorial_highway", "municipal_road")
RAILS = ("intercity_rail", "freight_rail")


def _wheeled(e: dict) -> bool:
    return e.get("network") in RAILS and not e.get("maglev") and (e.get("network") != "freight_rail" or e.get("conventional"))


def _undersea(s: dict) -> bool:
    return "海底" in s["names"]["zh"]


# A wonder's record (the words after 世界最长的 / 世界最快的) -> (what is measured, which routes compete).
# The measure is the route's length, or its longest structure of that kind; speed is the operating speed.
RECORDS = {
    "高速公路": ("length", lambda e: e.get("network") in ("national_expressway", "territorial_expressway")),
    # an expressway whose middle lies north of the Arctic Circle (or south of the Antarctic one)
    "极地高速公路": ("length", lambda e: e.get("network") in ("national_expressway", "territorial_expressway")
                    and abs((e.get("center") or [0, 0])[1]) >= 66.5),
    "铁路": ("length", lambda e: e.get("network") in RAILS),
    "轮轨铁路": ("length", _wheeled),
    "普通铁路": ("length", lambda e: e.get("network") == "intercity_rail" and e.get("conventional")),
    "桥梁": ("bridge", lambda e: True),
    "公路桥": ("bridge", lambda e: e.get("network") in ROADS),
    "铁路桥梁": ("bridge", lambda e: e.get("network") in RAILS),
    "铁路桥": ("bridge", lambda e: e.get("network") in RAILS),
    "轮轨铁路桥": ("bridge", _wheeled),
    "隧道": ("tunnel", lambda e: True),
    "铁路隧道": ("tunnel", lambda e: e.get("network") in RAILS),
    "山岭隧道": ("mountain_tunnel", lambda e: True),
    "防雪棚": ("snow_shed", lambda e: True),
    "铁路防雪棚": ("snow_shed", lambda e: e.get("network") in RAILS),
    "铁路_快": ("speed", lambda e: e.get("network") in RAILS),
}


def _measure(e: dict, what: str) -> float:
    if what == "length":
        return e.get("stats", {}).get("length_km", 0)
    if what == "speed":
        return (e.get("tech") or {}).get("operating_speed_kmh", 0)
    s = (e.get("structures") or {}).get("tunnel" if what == "mountain_tunnel" else what)
    if not s or (what == "mountain_tunnel" and _undersea(s)):
        return 0
    return s["km"]


def check_wonders(ents: dict) -> dict[str, list[str]]:
    """Every world record a route's wonder claims (世界最长的…, 世界最快的铁路) still holds against the build, and the
    length it gives is within 5% of the built one (M140: records went stale as longer lines were built)."""
    routes = [e for e in ents.values() if e.get("kind") == "route" and e.get("network") not in ("arterial_street", "collector_street")]
    bad = []
    for e in routes:
        w = (e.get("wonder") or {}).get("zh", "") if isinstance(e.get("wonder"), dict) else ""
        for clause in w.split("；"):
            m = re.search(r"世界最(长|快)的([^，。；（ ]+)", clause)
            if not m:
                continue
            key = m.group(2) + ("_快" if m.group(1) == "快" else "")
            if key not in RECORDS:  # a record the check cannot measure is a record no one checks
                bad.append(f"{e['names']['zh']}: 「世界最{m.group(1)}的{m.group(2)}」 is not a record verify.py knows (RECORDS)")
                continue
            what, field = RECORDS[key]
            if not field(e):
                bad.append(f"{e['names']['zh']}: 「世界最{m.group(1)}的{m.group(2)}」 does not fit this route")
                continue
            mine = _measure(e, what)
            top = max(routes, key=lambda r: _measure(r, what) if field(r) else -1)
            if _measure(top, what) > mine:
                bad.append(f"{e['names']['zh']}: 「世界最{m.group(1)}的{m.group(2)}」 is {top['names']['zh']} "
                           f"({_measure(top, what):g} against {mine:g})")
            n = re.search(r"约 ?([\d,]+) ?公里(?!每)", clause)
            if n and what != "speed" and mine and abs(float(n.group(1).replace(",", "")) - mine) > 0.05 * mine:
                bad.append(f"{e['names']['zh']}: the wonder says {n.group(1)} km, the build {mine:g} km")
    return {"route wonders hold": bad, "place wonders hold": _place_wonders(ents)}


# Records a natural feature's or a city's wonder claims (M180): the phrase, who may hold it, the figure and its unit.
PLACE_RECORDS = (
    ("世界最大的岛屿", lambda e: e.get("subtype") == "island", lambda e: e.get("stats", {}).get("area_km2_mapped", 0), r"约 ?([\d.]+) ?万平方公里", 1e4),
    ("世界海拔最高的城市", lambda e: e.get("subtype") == "locality", lambda e: e.get("stats", {}).get("elev_center_m", 0), r"海拔约 ?([\d,]+) ?米", 1),
)


def _place_wonders(ents: dict) -> list[str]:
    """Every record an island's or a city's wonder claims still holds, its figure within 5% of the built one."""
    bad = []
    for e in ents.values():
        w = (e.get("wonder") or {}).get("zh", "") if isinstance(e.get("wonder"), dict) else ""
        for phrase, fits, measure, figure, unit in PLACE_RECORDS:
            if phrase not in w:
                continue
            if not fits(e):
                bad.append(f"{e['names']['zh']}: 「{phrase}」 does not fit it")
                continue
            top = max((x for x in ents.values() if fits(x)), key=measure)
            if top is not e:
                bad.append(f"{e['names']['zh']}: 「{phrase}」 is {top['names']['zh']} ({measure(top):g} against {measure(e):g})")
            if (n := re.search(figure, w)) and abs(float(n.group(1).replace(",", "")) * unit - measure(e)) > 0.05 * measure(e):
                bad.append(f"{e['names']['zh']}: the wonder says {n.group(1)}, the build {measure(e):g}")
    return bad


# M238–M239: the wards of the states' cities on Vedra and Ranova, from their own files
WARD_FILES_IDS = {d["id"] for f in sorted((ROOT / "world" / "divisions").glob("*-wards.yaml"))
                  for d in (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("divisions") or []}
WARD_INTRO = 100


def check_intros(ents: dict) -> dict[str, list[str]]:
    """Intro length (M116): nations, territories, cities, parties and wonders at least 800 zh characters;
    districts, expressways and territorial highways at least 400."""
    bad = []
    for e in ents.values():
        if e.get("wonder") or e.get("kind") == "party" or e.get("subtype") in ("country", "dependency", "locality"):
            least = INTRO_LONG
        elif e["id"] in WARD_FILES_IDS:
            least = WARD_INTRO  # M239: a state's city's district or county, a short card beside its city's
        elif e.get("subtype") == "borough" or e.get("network") in SEGMENTED_NETWORKS:
            least = INTRO_SHORT
        else:
            continue
        if (n := intro_length(e)) < least:
            bad.append(f"{e['names']['zh']} ({e['id']}): {n} < {least}")
    return {"intro lengths": bad}


def check_shared(ents: dict) -> dict[str, list[str]]:
    """One name to each stretch (M112, the owner's rule): roads and railways build their own lines. A short
    shared stretch where the terrain leaves one way through is allowed; a long one means a route rides on
    another and should be split."""
    bad = []
    for f in load("route-shared.geojson")["features"]:
        e = ents.get(f["properties"]["id"], {})
        km = sum(float(np.sum(np.hypot(*(np.diff(xy, axis=0) * [km_per_deg_lon(xy[:, 1].mean()), KM_PER_DEG_LAT]).T)))
                 for xy in (np.array(c) for c in parts(f["geometry"])))
        if km > (SHARED_RAIL_KM if e.get("class") == "rail" else SHARED_ROAD_KM):
            bad.append(f"{e.get('names', {}).get('zh', '?')}: {km:.1f} km on another route's alignment")
    return {"no shared alignments": bad}


FETCH_MAX_MB = 100  # one JSON file the site fetches and parses whole (main-thread parse time, memory)
STARTUP_MAX_MB = 160  # all of them together, read before the map is usable (about 41 MB as gzip sends it, M286)
PAGES_MAX_MB = 1000  # GitHub Pages site limit
PAGES_SHARE = 0.7  # what the data may take before tiles.py, leaving room for atlas.pmtiles and the app


def check_warnings() -> dict[str, list[str]]:
    """The build's warnings (sites overlapping, ports off the coast, places outside every town, ...), kept with each
    region's cache so a cached build still reports them (M137, the owner's rule: none may stay)."""
    return {"no build warnings": [f"{w['region'] or 'merge'}: {w['message']}" for w in load("warnings.json")]}


def check_sizes() -> dict[str, list[str]]:
    """Every file the deployed site fetches as JSON stays small enough to parse in the browser, and the
    deployed data fits GitHub Pages with room for the vector tiles. The tile layers' GeoJSON is packed
    by tiles.py and never fetched once deployed, so it is left out of both."""
    tiled = {f"{n}.geojson" for n in TILE_LAYERS}
    fetched = {p.name: p.stat().st_size / 1e6 for p in OUT.iterdir() if p.suffix in (".json", ".geojson") and p.name not in tiled}
    deployed = sum(p.stat().st_size for p in OUT.iterdir() if p.is_file() and p.name not in tiled) / 1e6
    big = [f"{n}: {mb:.0f} MB > {FETCH_MAX_MB} MB" for n, mb in sorted(fetched.items()) if mb > FETCH_MAX_MB]
    if (total := sum(fetched.values())) > STARTUP_MAX_MB:
        big.append(f"all fetched JSON: {total:.0f} MB > {STARTUP_MAX_MB} MB")
    over = [f"deployed data {deployed:.0f} MB > {PAGES_SHARE:.0%} of {PAGES_MAX_MB} MB"] if deployed > PAGES_SHARE * PAGES_MAX_MB else []
    return {"fetched JSON fits the browser": big, "deployed data fits GitHub Pages": over}


def check_yaml_nulls() -> dict[str, list[str]]:
    """No key in world/ is left without a value (M151: an unquoted English text with a comma in a flow mapping,
    such as {zh: …, en: Rise, Kastria}, reads as the key 'Kastria' with no value and loses half the text)."""
    import yaml
    bad = []

    def walk(o, where):
        if isinstance(o, dict):
            text = "zh" in o or "en" in o  # a text map; other maps (generator seeds, costs) may leave a key empty
            for k, v in o.items():
                if v is None and text:
                    bad.append(f"{where}: {str(k)[:60]}")
                walk(v, where)
        elif isinstance(o, list):
            for x in o:
                walk(x, where)
    for f in sorted((ROOT / "world").rglob("*.yaml")):
        walk(load_yaml(f.read_text(encoding="utf-8")), str(f.relative_to(ROOT)))
    return {"no text cut short by a comma": bad}


def check_name_pools() -> dict[str, list[str]]:
    """The name pools (M254, world/names/pools/; rules in docs/names.md): well formed, one Chinese spelling per name,
    Ranovan names spelled by pipeline/atlas/translit.py, no woman's characters in a man's transcribed name."""
    from atlas.pools import errors
    from atlas.naming import Namer, profile_errors
    states = {e["state"] for e in load("entities.json").values() if e.get("kind") == "person" and e.get("state")}
    return {"name pools": errors(), "naming profiles": profile_errors(Namer(), states)}


def check_flags(ents: dict) -> dict[str, list[str]]:
    """No two drawn flags alike (M151): the same layout, division and charge with every colour within 60 (RGB
    distance) of the other's, in order. A unit's capital keeps the unit's design with an emblem of its own."""
    def rgb(h):
        h = h.lstrip("#")
        return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)
    flags = [(e["names"]["zh"], e["flag"]) for e in ents.values() if isinstance(e.get("flag"), dict)]
    groups = defaultdict(list)
    for name, f in flags:
        groups[json.dumps({k: v for k, v in f.items() if "color" not in k}, sort_keys=True)].append((name, f))
    bad = []
    for same in groups.values():
        for i, (na, fa) in enumerate(same):
            ca = [*fa.get("colors", []), fa.get("charge_color") or "#000000"]
            for nb, fb in same[i + 1:]:
                cb = [*fb.get("colors", []), fb.get("charge_color") or "#000000"]
                if len(ca) == len(cb) and all(np.linalg.norm(rgb(x) - rgb(y)) < 60 for x, y in zip(ca, cb)):
                    bad.append(f"{na} and {nb}")
    return {"no two flags alike": bad}


# M161: the drawn flags (cities, provinces, parties, organisations) stay varied: no layout on more than this share of
# them, and no charge on more of them than this share (M201: 3%, since every flag now follows a real-world kind
# with a design record, and a few charges, such as a port's anchor, recur as they do on real sets of city flags).
FLAG_LAYOUT_SHARE = 0.15
FLAG_CHARGE_SHARE = 0.03


def check_flag_variety(ents: dict) -> dict[str, list[str]]:
    """No layout carries more than 15% of the drawn flags and no charge appears on more than 3% of them (M161, M201:
    395 flags had shared 12 layouts, and a third were one charge on a plain field)."""
    flags = [e["flag"] for e in ents.values() if isinstance(e.get("flag"), dict)]
    bad = []
    layouts = Counter(f["layout"] for f in flags)
    for layout, n in layouts.most_common():
        if n > FLAG_LAYOUT_SHARE * len(flags):
            bad.append(f"layout {layout} on {n} of {len(flags)} flags (at most {FLAG_LAYOUT_SHARE:.0%})")
    charges = Counter(c for f in flags for c in {f.get("charge"), *(x["charge"] for x in f.get("extra", []))} if c)
    for name, n in charges.most_common():
        if n > FLAG_CHARGE_SHARE * len(flags):
            bad.append(f"charge {name} on {n} of {len(flags)} flags (at most {FLAG_CHARGE_SHARE:.0%})")
    return {"flags varied": bad}


EXPLORE_ROUTES = {"national_expressway", "territorial_expressway", "territorial_highway", "intercity_rail", "freight_rail", "metro"}


def check_chambers(ents: dict) -> dict[str, list[str]]:
    """Legislatures of more than one chamber (M181): every further chamber has its own building among the state's
    places (where its first chamber has one on the map), a party sits in a chamber only where it holds a group there, and a state whose card speaks of its own
    second chamber (两院, 参议院) has one in its data."""
    out: dict[str, list[str]] = {"chamber building": [], "second chamber": [], "chamber seats": [], "plain institution names": []}
    # A legislature, government or council is named without its place (国民议会, 省议会, 市议会, 领地议会): its own card
    # stands under the place's name, and the site puts the place in front wherever it shows it elsewhere (2026-12-09).
    # The one exception is a regime whose own name is a place's (Brashko's de facto government).
    own_name = {"布拉什科共和国政府（事实政权）"}
    for e in ents.values():
        if e.get("kind") != "division":
            continue
        n = e.get("nation") or {}
        leg = e.get("legislature") or {}
        bodies = [leg, leg.get("upper") or {}, *leg.get("chambers", []), n.get("legislature") or {}, *(n.get("legislature") or {}).get("chambers", []),
                  (e.get("government") or {}).get("executive") or {}, e.get("council") or {}]
        places = {x for x in (e["names"]["zh"], (e.get("short_names") or {}).get("zh")) if x}
        for b in bodies:
            z = (b.get("names") or {}).get("zh")
            if z and z not in own_name and any(z.startswith(pl) for pl in places):
                out["plain institution names"].append(f"{e['names']['zh']}: {z} carries its place's name")
    places: dict[str, set[str]] = {}
    for e in ents.values():
        if e.get("kind") == "place":
            for a in e.get("ancestors") or []:
                places.setdefault(a, set()).add(e["names"]["zh"])
    for e in ents.values():
        if e.get("kind") != "division":
            continue
        fixed = (e.get("nation") or {}).get("legislature") or {}
        leg = e.get("legislature") or (fixed if "groups" in fixed else {})
        if not leg:
            continue
        name = e["names"]["zh"]
        # a chamber's building carries its name, or the one it meets in (sits:); a state whose capital is off the map has none
        mapped = any(leg.get("sits", leg["names"]["zh"]) in n for n in places.get(e["id"], ()))
        for i, c in enumerate(leg.get("chambers", [])):
            if mapped and not any(c.get("sits", c["names"]["zh"]) in n for n in places.get(e["id"], ())):
                out["chamber building"].append(f"{name}: no building for {c['names']['zh']}")
            for g in c["groups"]:
                if (p := g.get("party")) and not any(s.get("chamber") == i and s["at"] == e["id"] for s in ents.get(p, {}).get("seats", [])):
                    out["chamber seats"].append(f"{name} {c['names']['zh']}: {p} holds no seats there")
        if e.get("subtype") == "country" and re.search(r"两院|参议院", (e.get("notes") or {}).get("zh", "")) \
                and not (leg.get("chambers") or leg.get("upper")):
            out["second chamber"].append(f"{name}: its card speaks of a second chamber its legislature does not have")
    return out


PLATE_LEVEL1 = {"latin2": r"[A-Z]{2}", "latin3": r"[A-Z]{3}", "latin2_3": r"[A-Z]{2,3}", "latin1": r"[A-Z]", "hanzi": r"[\u4e00-\u9fff]", "military": r"M[1-9]"}
PLATE_LEVEL2 = {"letter": r"[A-HJ-NP-Z]", "digit": r"[1-9A-HJ-NP-Z]"}


def check_plates(world: World, ents: dict) -> dict[str, list[str]]:
    """Licence plates (M189, world/registry/plates.yaml): every state has a rule; its level-1 units (territories,
    provinces, or cities where there are none) each a code of the state's form, unique in the state; under a
    level-1 unit, where the rule has a second level, every city a code unique under its unit; and the cards show them."""
    from atlas import plates
    states, bad = plates.load(world), []
    for sid, e in ents.items():
        if e.get("kind") == "division" and e.get("subtype") == "country" and sid not in states:
            bad.append(f"{e['names']['zh']}: no licence plate rule")
    for sid, s in states.items():
        name = ents.get(sid, {}).get("names", {}).get("zh", sid)
        if sid not in ents:
            bad.append(f"{sid}: a plate rule for no state")
            continue
        if not all((s.get(k) or {}).get(l) for k in ("rule", "notes") for l in ("zh", "en")):
            bad.append(f"{name}: plate rule and notes in both languages")
        codes, l1, l2 = s.get("codes") or {}, s.get("level1"), s.get("level2", "none")
        if l1 in ("none", "special"):
            if codes or (l1 == "special") != bool(re.fullmatch(r"[A-Z]{2}", str(s.get("special") or ""))):
                bad.append(f"{name}: level1 {l1} has no codes, and special a two-letter code")
            continue
        if l1 not in PLATE_LEVEL1 or l2 not in (*PLATE_LEVEL2, "none"):
            bad.append(f"{name}: level1 {l1}, level2 {l2} unknown")
            continue
        units = [ents[c] for c in ents[sid].get("children", []) if c in ents]
        seen = Counter(str(codes.get(u["id"])) for u in units)
        for u in units:
            c = codes.get(u["id"])
            if c is None or not re.fullmatch(PLATE_LEVEL1[l1], str(c)):
                bad.append(f"{name} {u['names']['zh']}: plate code {c} is not {l1}")
            elif seen[str(c)] > 1:
                bad.append(f"{name} {u['names']['zh']}: plate code {c} used twice")
            if u.get("plate") != (None if c is None else str(c)):
                bad.append(f"{name} {u['names']['zh']}: card shows plate {u.get('plate')}")
            kids = [ents[k] for k in u.get("children", []) if k in ents and ents[k].get("subtype") == "locality"]
            if l2 == "none":
                if any(k["id"] in codes for k in kids):
                    bad.append(f"{name} {u['names']['zh']}: second-level codes without a second level")
                continue
            own = Counter(str(codes.get(k["id"])) for k in kids)
            for k in kids:
                kc = codes.get(k["id"])
                if kc is None or not re.fullmatch(PLATE_LEVEL2[l2], str(kc)) or own[str(kc)] > 1:
                    bad.append(f"{name} {k['names']['zh']}: city plate code {kc} ({l2}, unique in {u['names']['zh']})")
        stray = set(codes) - {u["id"] for u in units} - {k for u in units for k in u.get("children", [])}
        bad += [f"{name}: plate code for {x}, not one of its divisions" for x in sorted(stray)]
    return {"licence plates": bad}




def check_people(world: World, ents: dict) -> dict[str, list[str]]:
    """M203: everyone the cards name is in the person registry, once, under the name the cards give. M204: every
    person card keeps its rules (dates, ages, places, posts, party, rank, titles, honours); M215: everyone in scope has one."""
    reg = {p["id"]: p for p in world.people}
    people.REGISTERED.update(reg)
    rs = people.roles(ents)
    cards = [e for c in world.person_cards if c.get("id") in reg
             for e in people.card_errors(c, reg[c["id"]], rs.get(reg[c["id"]]["en"], []), ents, world.honours)]
    missing = [c.get("id") for c in world.person_cards if c.get("id") not in reg or c.get("id") not in ents]
    out = {"person registry (M203)": people.registry_errors(world.people, ents),
           "person cards (M204)": cards + [f"{m}: card not built (not registered, or the build is older than the card)" for m in missing]}
    # M313: everyone in scope has a card, every listed holder is registered, and a holder named only is no registered
    # person; the builds stop on the same (build.py hold_to_schema), so there is no switch to turn it off here
    out["every seat's holder is what its seat says: carded, registered or a name only (M215, M313)"] = people.seat_errors(world, ents)
    return out


ORDER_PICTURES_COMPLETE = True  # M221 draws them; on once every order has its picture


def check_orders(world: World, ents: dict) -> dict[str, list[str]]:
    """M221: every order is well formed (orders.annotate's problems), no two orders of a state share a ribbon or a name, every order has its picture (the honour lines left untied, counted below, are
    foreign, academic or church honours with no card of their own)."""
    from atlas import orders as O
    work = {k: v for k, v in ents.items() if v.get("kind") != "order"}
    work = json.loads(json.dumps(work))  # annotate marks the honour lines; the built data is left as it is
    bad = O.annotate(world, work)
    by_state: dict[str, list[dict]] = {}
    for e in work.values():
        if e.get("kind") == "order":
            by_state.setdefault(e["order"]["issuer"], []).append(e)
    for sid, os_ in by_state.items():
        for k, label in ((lambda e: json.dumps(e["order"].get("ribbon")), "ribbon"), (lambda e: e["names"]["zh"], "name")):
            c = Counter(k(e) for e in os_)
            bad += [f"{sid}: two orders share a {label} ({[e['names']['zh'] for e in os_ if k(e) == v]})" for v, n in c.items() if n > 1]
        if ORDER_PICTURES_COMPLETE:
            bad += [f"{e['id']} {e['names']['zh']}: no picture (pipeline/tools/medals.py make)" for e in os_ if not e.get("image")]
    n = sum(len(v) for v in by_state.values())
    tied = sum(len(e["holders"]) for v in by_state.values() for e in v)
    print(f"     orders: {n}, honour lines tied to them: {tied}, untied: {len(O.unmatched(work))}")
    return {"orders and decorations (M221)": bad}


def check_forces(world: World, ents: dict) -> dict[str, list[str]]:
    """M229: every force is well formed (military.annotate's problems, run again on the built data), every commander's
    rank is on their state's ladders, and every force with a defence zone is drawn in zones.geojson."""
    from atlas import military as M
    work = json.loads(json.dumps({k: v for k, v in ents.items() if v.get("kind") != "force"}))
    for e in work.values():
        e.pop("garrisons", None)
    bad = M.annotate(world, work) + M.rank_errors(ents)
    zf = OUT / "zones.geojson"
    drawn = {f["properties"].get("id") for f in json.loads(zf.read_text(encoding="utf-8"))["features"]} if zf.exists() else set()
    bad += [f"{e['id']} {e['names']['zh']}: its defence zone is not in zones.geojson" for e in ents.values()
            if e.get("kind") == "force" and e["force"].get("zone") and e["id"] not in drawn]
    forces = [e for e in ents.values() if e.get("kind") == "force"]
    print(f"     forces: {len(forces)} in {len({e['state'] for e in forces})} states, {len(drawn - {None})} defence zones")
    return {"armed forces (M229)": bad}


def check_footholds(ents: dict) -> dict[str, list[str]]:
    """M237: no division holds a foothold on another's land: every piece of a territory, city or district other than
    its largest, and the one holding its centre (its town), stands alone, bordering none of its siblings (the same
    level under the same parent). An island of its own is an ordinary holding; a strip on a neighbour's island is not."""
    G = {f["properties"]["id"]: shape(f["geometry"]).buffer(0) for f in load("divisions.geojson")["features"]}
    parts = lambda g: sorted(list(g.geoms) if g.geom_type.startswith("Multi") else [g], key=lambda p: -p.area)
    bad = []
    for sub in ("dependency", "locality", "borough"):
        ids = [i for i in G if ents.get(i, {}).get("subtype") == sub]
        tree = STRtree([G[i] for i in ids])
        for i in ids:
            c = ents[i].get("center")
            cp = Point(c) if c else None
            for p in parts(G[i])[1:]:
                if cp is not None and p.buffer(1e-4).contains(cp):
                    continue
                nb = next((ids[k] for k in tree.query(p.buffer(1e-6)) if ids[k] != i and ents[ids[k]].get("parent") == ents[i].get("parent")
                           and p.distance(G[ids[k]]) < 1e-6), None)
                if nb:
                    bad.append(f"{i} {ents[i]['names']['zh']}: a piece ({p.area / G[i].area:.1%}) on {ents[nb]['names']['zh']}'s land")
    return {"no division holds a foothold on another's land (M237)": bad}


def check_links(ents: dict) -> dict[str, list[str]]:
    """M247: nothing a card shows is a dead end where a card exists. A person's name in any card's data (an office, a
    party's leadership, a force's command) carries that person's id when someone of that name in that state has a
    card, so the site links it; and every place in a city with wards names the ward it stands in."""
    carded: dict[tuple[str, str], str] = {}
    for e in ents.values():
        if e.get("kind") == "person":
            carded[(e.get("state", ""), e["names"]["zh"])] = e["id"]
    bad = []

    def walk(o, key, eid, states):
        if isinstance(o, dict):
            if key == "name" and isinstance(o.get("zh"), str) and "id" not in o:
                bad.extend(f"{eid}: {o['zh']} has a card ({carded[(st, o['zh'])]}) but is shown without a link" for st in states if (st, o["zh"]) in carded)
            for k, v in o.items():
                walk(v, k, eid, states)
        elif isinstance(o, list):
            for v in o:
                walk(v, key, eid, states)

    for eid, e in ents.items():
        if e.get("kind") == "person":
            continue
        # the card's state (M312), and the states that one is part of: a Chinese territory's card names China's officials too
        st = e.get("state")
        states = [a for a in [st, *(ents.get(st, {}).get("ancestors") or [])] if ents.get(a, {}).get("subtype") == "country" or a == st] if st else []
        walk(e, "", eid, states)
    warded = {e["parent"] for i, e in ents.items() if i in WARD_FILES_IDS}
    bad += [f"{e['id']} {e['names']['zh']}: stands in a city with wards but names none"
            for e in ents.values() if e.get("kind") == "place" and e.get("center") and not e.get("ward")
            and any(a in warded for a in e.get("ancestors") or [])]
    return {"no dead ends where a card exists (M247)": bad}


def check_explore(ents: dict, manifest: dict) -> dict[str, list[str]]:
    """The search box's explore list reaches everything it is meant to (M177), by the rules SearchBox follows: every
    state sits under China, the United States or an island of states (an island region's bounds hold its centre);
    every first-level unit and city under one of those states; every natural feature, organisation and military
    kind in a group its type names (`explore` in schema/enums.json); and every route with a card in a road or rail group (a city road
    with a number as a city road, or on an island of states a secondary road)."""
    listed = lambda enum, group=None: {k for k, row in schema.names(enum).items() if row.get("explore") and group in (None, row["explore"])}  # noqa: E731
    groups = {"military": listed("place_type", "military"), "organizations": listed("org_type", "organizations")}
    bad = []
    natural = listed("natural_type")
    present = Counter(e.get("subtype") for e in ents.values())
    bad += [f"schema/enums.json: no {k} in the data" for k in sorted(natural | groups["military"] | groups["organizations"]) if not present[k]]
    states = set()
    for e in ents.values():
        if e.get("subtype") != "country" or not e.get("bbox"):
            continue
        if e["id"].startswith("country:") or any(r["id"] == e["id"] for r in manifest["regions"]):
            states.add(e["id"])
            continue
        x, y = e.get("center") or (None, None)
        if x is not None and any(ents.get(r["id"], {}).get("subtype") != "dependency" and r["bounds"][0] <= x <= r["bounds"][2] and r["bounds"][1] <= y <= r["bounds"][3] for r in manifest["regions"]):
            states.add(e["id"])
        else:
            bad.append(f"{e['names']['zh']}: a state on no island of the regions")
    units = {e["id"] for e in ents.values() if e.get("subtype") == "dependency" and any(a in states for a in e.get("ancestors") or [])}
    for e in ents.values():
        name, st = e["names"]["zh"], e.get("subtype")
        if e.get("kind") == "division" and st == "dependency" and e["id"] not in units:
            bad.append(f"{name}: a first-level unit under no listed state")
        elif e.get("kind") == "division" and st == "locality" and e.get("parent") not in states | units:
            bad.append(f"{name}: a city under no listed state or unit")
        elif e.get("kind") == "natural" and st not in natural:
            bad.append(f"{name}: no explore group for {st}")
        elif e.get("kind") == "organization" and st == "company":  # M300: listed under the unit its card names, which the list reaches
            if e.get("state") not in states | units:
                bad.append(f"{name}: a company the explore list does not reach (based in no listed state or territory)")
        elif e.get("kind") == "organization" and (st not in groups["organizations"] or not any(a in states for a in e.get("ancestors") or [])):
            bad.append(f"{name}: an organisation the explore list does not reach")
        elif e.get("kind") == "route" and e.get("notes") and e.get("ref") and e.get("network") not in EXPLORE_ROUTES | {"municipal_road"}:
            bad.append(f"{name} ({e['ref']}): a road with a card in no explore group ({e.get('network')})")
    return {"the explore list reaches everything": bad}

LINK_TOKEN = re.compile(people.RULES["link"])


def check_reading_contract(world: World, ents: dict) -> dict[str, list[str]]:
    """M312: what the site's reading layer takes for granted of every card (atlas/belong.py): ancestors nearest
    first, `state` exactly where the rule gives one, an order's issuer, and a card behind every [[id]] link; and the
    pictures its marks are drawn from."""
    import build  # noqa: PLC0415  build.py, beside this file: what it takes from the sources, and its check of it
    return {"every card says where it belongs, one way, and every link has its card (M312)": belong.contract_errors(world, ents),
            "every source key is in the built data as the sources have it (M312)": build.source_key_errors(build.base_entities(world), ents),
            "every person, force, order and company has the picture that stands for it (M312)": belong.picture_errors(ents, OUT.parent)}


def check_markup(ents: dict) -> dict[str, list[str]]:
    """No card text shows link markup to the reader: every [[id]] in the sources became a name or a link the site
    understands, so no stray `[[` or `]]` (a link written with doubled brackets, or with an id of the wrong shape)
    is left in any text of entities.json."""
    bad = []

    def walk(o, eid):
        if isinstance(o, str):
            if "[[" in o or "]]" in o:
                rest = LINK_TOKEN.sub("", o)
                if "[[" in rest or "]]" in rest:
                    at = rest.find("[[") if "[[" in rest else rest.find("]]")
                    bad.append(f"{eid}: …{rest[max(0, at - 12):at + 24]}…")
        elif isinstance(o, dict):
            for v in o.values():
                walk(v, eid)
        elif isinstance(o, list):
            for v in o:
                walk(v, eid)

    for eid, e in ents.items():
        walk(e, eid)
    return {"no stray link brackets in any text": bad}


IMAGE_DIRS = {"portraits": "person", "orders": "order", "conflicts": "conflict", "insignia": "force", "wonders": "wonder", "logos": "company"}


def check_images(ents: dict) -> dict[str, list[str]]:
    """Every picture a card names is a file the site ships (a portrait, medal, painting or insignia that was never
    added to git shows as a broken image), and every file in those folders belongs to a card."""
    public = OUT.parent
    named = {e[k] for e in ents.values() for k in ("portrait", "image", "logo", "logo_mark") if e.get(k)}
    bad = [f"{p}: named by a card, no such file" for p in sorted(named) if not (public / p).is_file()]
    for folder, kind in IMAGE_DIRS.items():
        if (public / folder).is_dir():
            bad += [f"{folder}/{f.name}: no {kind} card uses it" for f in sorted((public / folder).iterdir())
                    if f.is_file() and not f.name.startswith(".") and f"{folder}/{f.name}" not in named]
    return {"every card picture is a file and every picture file has a card": bad}


MISFILED_KM = 2.0  # a site this far inside another division is filed under the wrong one (sites are up to ~2 km long)


def check_place_divisions(ents: dict) -> dict[str, list[str]]:
    """Every place stands in the division it is filed under (`in`): not more than MISFILED_KM inside another division
    of the same level. A place off the coast (in no division) is left alone. This is what a card that says "in X
    county" while the map draws the site in Y county comes down to."""
    shapes: dict[str, list] = {}
    for f in load("divisions.geojson")["features"]:
        did = (f.get("properties") or {}).get("id") or f.get("id")
        if did in ents and f["geometry"]["type"] in ("Polygon", "MultiPolygon"):
            shapes.setdefault(did, []).append(shape(f["geometry"]))
    shapes = {k: shapely.union_all(v) for k, v in shapes.items()}
    bad = []
    for e in ents.values():
        home = (e.get("ancestors") or [None])[0]
        if e.get("kind") != "place" or not e.get("center") or home not in shapes:
            continue
        pt = Point(e["center"])
        if shapes[home].contains(pt):
            continue
        near = shapely.ops.nearest_points(shapes[home], pt)[0]
        km = math.hypot((near.x - pt.x) * km_per_deg_lon(pt.y), (near.y - pt.y) * KM_PER_DEG_LAT)
        if km <= MISFILED_KM:
            continue
        # the same level anywhere under the same state or territory: a neighbouring city's district counts too
        other = next((d for d in shapes if d != home and ents[d].get("subtype") == ents[home].get("subtype")
                      and shapes[d].contains(pt)), None)
        if other:
            bad.append(f"{e['id']} {e['names']['zh']}: filed under {ents[home]['names']['zh']} but stands {km:.0f} km away, in {ents[other]['names']['zh']}")
    return {"every place stands in the division it is filed under": bad}

# M273: what the card of every division of a level carries, wherever it is
CARD_FIELDS = {
    "borough": ("notes", "population", "area_km2", "economy", "demographics", "climate"),
    "locality": ("notes", "population", "area_km2", "economy", "demographics", "climate", "council", "flag", "flag_notes", "symbols"),
    "dependency": ("notes", "population", "economy", "demographics", "climate", "climate_notes", "capital", "flag", "flag_notes", "motto",
                   "symbols", "religion"),
    "country": ("notes", "population", "economy", "demographics", "capital", "flag", "flag_notes", "short_names", "nation", "offices", "plates"),
}
# a field of CARD_FIELDS that is written one of two ways: a capital on the map (its id) or off it (its names, M313)
CARD_FIELD_FORMS = {"capital": ("capital", "capital_name")}
CARD_NOTES_MIN = {"borough": 280, "locality": 800, "dependency": 800, "country": 800}


def check_overlaps(ents: dict) -> list[str]:
    """Pairs of districts of one city drawn over each other (more than a twentieth of the smaller one)."""
    by_city: dict[str, list] = {}
    for f in load("divisions.geojson")["features"]:
        did = (f.get("properties") or {}).get("id") or f.get("id")
        if ents.get(did, {}).get("subtype") == "borough" and f["geometry"]["type"] in ("Polygon", "MultiPolygon"):
            by_city.setdefault(ents[did]["parent"], []).append((did, shape(f["geometry"])))
    bad = []
    for wards in by_city.values():
        for i, (a, pa) in enumerate(wards):
            for b, pb in wards[i + 1:]:
                if pa.intersects(pb) and (share := pa.intersection(pb).area / min(pa.area, pb.area)) > 0.05:
                    bad.append(f"{ents[a]['names']['zh']} and {ents[b]['names']['zh']}: {share:.0%} of the smaller")
    return bad


def check_card_fields(world: World, ents: dict) -> dict[str, list[str]]:
    """Cards of one level are equally full wherever they stand (M273): each has the level's fields and a card's worth
    of text; a district says how it voted, or belongs to a city whose council is appointed; a district's figures
    add up to its city's; and every division whose state issues plates by place shows a whole one (M274)."""
    from atlas import plates
    thin, sums, plate, size, states = [], [], [], [], plates.load(world)
    for did, d in ents.items():
        if d.get("kind") != "division" or d.get("subtype") not in CARD_FIELDS:
            continue
        name, na = f"{did} {d['names']['zh']}", d.get("na") or {}
        lacks = [k for k in CARD_FIELDS[d["subtype"]] if not any(d.get(f) for f in CARD_FIELD_FORMS.get(k, (k,))) and k not in na and not (na and k in ("economy", "demographics", "population"))]
        if len((d.get("notes") or {}).get("zh", "")) < CARD_NOTES_MIN[d["subtype"]]:
            lacks.append(f"{CARD_NOTES_MIN[d['subtype']]} characters of text")
        if d["subtype"] == "borough" and not d.get("election") and not (ents.get(d.get("parent"), {}).get("council") or {}).get("appointed"):
            lacks.append("election")
        if lacks:
            thin.append(f"{name}: no {', '.join(lacks)}")
        kids = [ents[c] for c in d.get("children", []) if c in ents and ents[c].get("economy")]
        if d["subtype"] == "locality" and kids and d.get("economy"):
            total = sum(k["economy"]["gdp_usd"] for k in kids)
            if abs(total / d["economy"]["gdp_usd"] - 1) > 0.02 or sum(k["population"] for k in kids) != d["population"]:
                sums.append(f"{name}: its districts make {total / d['economy']['gdp_usd']:.3f} of its GDP")
        sid = next((a for a in [did, *d.get("ancestors", [])] if a in states), None)
        if d["subtype"] == "borough" and d.get("area_km2") and not 0.2 <= (ratio := d["stats"]["area_km2_mapped"] / d["area_km2"]) <= 2.5:
            size.append(f"{name}: {d['stats']['area_km2_mapped']} km² on the map, {d['area_km2']} on its card ({ratio:.2f})")
        by_place = sid and sid != did and states[sid].get("level1") not in (None, "none")
        text = d.get("plate_sample")
        if bool(by_place) != bool(text) or (text and d.get("plate") and not text.startswith(d["plate"])):
            plate.append(f"{name}: plate {d.get('plate')}, sample {text}")
    for sid, s in states.items():
        if s.get("serial") not in (None, "—") and not (s.get("style") or {}).get("bg"):
            plate.append(f"{sid}: plates with no look (style:)")
    return {"cards of a level are equally full": thin, "districts add up to their city": sums, "whole licence plates": plate,
            "districts have the area their card gives": size, "districts do not overlap": check_overlaps(ents)}


REAL_NUMBERING = {"country:CN", "country:US"}  # their forces keep the numbers they have in the world as it is
# a state whose numbers follow a system of their own, and the words of a force card that explain it
NUMBER_SYSTEMS = {"div_mj41d0": "十位是军区", "div_s07wh5": "番号故意不连着排", "div_r9whm0": "独立旅从第 11 起编"}
FORMATIONS = ("集团军", "军团", "师团", "军", "师", "旅", "联队")


LOGO_TAGS = {"svg", "path", "rect", "circle", "ellipse", "g", "polygon", "polyline", "line"}


def check_logos(ents: dict) -> dict[str, list[str]]:
    """M310: every company has its logo, and the logo files the site serves hold nothing but plain shapes: no script,
    no link, no handler, no outside reference (the marks are written by hand in world/registry/logos; this is the check
    on what was actually committed, whatever drew it)."""
    from xml.etree import ElementTree
    bad = [f"{e['id']} {e['names']['zh']}: no logo (pipeline/tools/logos.py make)" for e in ents.values()
           if e.get("kind") == "organization" and e.get("subtype") == "company" and not (e.get("logo") and e.get("logo_mark"))]
    folder = OUT.parent / "logos"
    for f in sorted(folder.glob("*.svg")) if folder.is_dir() else []:
        text = f.read_text(encoding="utf-8")
        try:
            root = ElementTree.fromstring(text)
        except ElementTree.ParseError as err:
            bad.append(f"logos/{f.name}: not well formed ({err})")
            continue
        tags = {el.tag.split("}")[-1] for el in root.iter()}
        attrs = {k.split("}")[-1].lower() for el in root.iter() for k in el.attrib}
        if tags - LOGO_TAGS or any(k.startswith("on") or k in ("href", "style", "src") for k in attrs) or "url(" in text or "<!" in text or "&" in text:
            bad.append(f"logos/{f.name}: more than plain shapes ({', '.join(sorted(tags - LOGO_TAGS)) or 'an attribute, a reference or an entity'})")
    return {"every company has a logo of plain shapes (M310)": bad}


def check_schema(ents: dict) -> dict[str, list[str]]:
    """M313: the cards' definition holds together, every built card is as its kind's definition says (a type no
    enumeration lists, and so with no name or icon on the site, is one of the faults it finds: M298), and the site's
    generated types and tables are those the definition gives."""
    import subprocess
    stale = []
    try:
        gen = subprocess.run(["node", str(ROOT / "scripts" / "gen-schema.mjs"), "--check"], capture_output=True, text=True, timeout=120)
        if gen.returncode:
            stale = [(gen.stderr or gen.stdout).strip().splitlines()[0]]
    except (OSError, subprocess.TimeoutExpired) as err:
        stale = [f"scripts/gen-schema.mjs --check could not run: {err}"]
    return {"the cards' definition holds together (M313)": schema.definition_errors(),
            "every card is as its kind's definition says (M313)": schema.card_errors(ents),
            "the site's generated types and tables are up to date (M313)": stale}


def check_numbering(ents: dict) -> dict[str, list[str]]:
    """M277: a state that has a 1st and a 3rd brigade has a 2nd, or one of its force cards says what became of it:
    every number up to the highest of a kind of formation is a force with a card or is named in the state's force texts
    (第 6 旅, or a run: 第 1 到第 50 旗队)."""
    cards, texts = {}, {}
    for e in ents.values():
        if e.get("kind") != "force" or e["state"] in REAL_NUMBERING:
            continue
        home = ((ents[e["state"]].get("nation") or {}).get("bloc") or "") if e["names"]["zh"].startswith("联盟") else ""
        if (ents.get(home) or {}).get("nation"):  # a union's joint forces are numbered as one across its members
            e = {**e, "state": home}
        texts[e["state"]] = texts.get(e["state"], "") + re.sub(r"\s", "", (e.get("notes") or {}).get("zh", "")) + "。"
        for name in (e["names"]["zh"], *((e["force"].get("aliases") or {}).get("zh") or [])):
            if m := re.search(rf"第\s*(\d+)\s*([^第]*?)({'|'.join(FORMATIONS)})(?:「[^」]*」)?$", name):
                cards.setdefault((e["state"], m[3]), set()).add(int(m[1]))
    bad = []
    for (state, kind), have in sorted(cards.items()):
        text = texts[state]
        if NUMBER_SYSTEMS.get(state, "\0").replace(" ", "") in text:
            continue
        named = set()
        # 第 8、第 10 师; 第 1 至第 3 山地步兵旅: the numbers of a run that ends in this kind of formation
        for run, word in re.findall(rf"(第\d+(?:(?:、|和|到|至|—|–|-)第?\d+)*)[^第\d，。；]{{0,14}}?({'|'.join(FORMATIONS)})", text):
            if word == kind:
                named |= {int(n) for n in re.findall(r"\d+", run)}
                for a, b in re.findall(r"(\d+)(?:到|至|—|–|-)第?(\d+)", run):
                    named |= set(range(int(a), int(b) + 1))
        if missing := [n for n in range(1, max(have) + 1) if n not in have and n not in named]:
            bad.append(f"{ents[state]['names']['zh']}: 第 {', '.join(map(str, sorted(have)))} {kind}, no card or word of {', '.join(map(str, missing))}")
    return {"formations are numbered without gaps": bad}


def checks(world: World, ents: dict, manifest: dict) -> list:
    """Every check, in the order it is reported. Each returns {title: [offenders]}."""
    return [
        lambda: check_routes(ents), lambda: check_numbers(ents), lambda: check_codes(ents), lambda: check_government(world, ents),
        lambda: check_parity(world, ents), lambda: check_island_parity(world, ents), lambda: check_parties(ents),
        lambda: check_party_structure(ents), lambda: check_flag_text(world), lambda: check_flag_records(world, ents),
        lambda: check_stations(ents), lambda: check_place_divisions(ents), lambda: check_expected(world, ents), check_glyphs,
        lambda: check_models(ents), lambda: check_terrain(manifest), lambda: check_round_borders(ents), lambda: check_shared(ents),
        lambda: check_intros(ents), lambda: check_wonders(ents), lambda: check_text_records(ents), lambda: check_route_structures(ents),
        lambda: check_bilingual(ents), lambda: check_names(ents), lambda: check_site_sizes(world.places), lambda: check_shapes(ents),
        check_yaml_nulls, check_name_pools, lambda: check_flags(ents), lambda: check_flag_variety(ents), check_warnings, check_sizes,
        lambda: check_explore(ents, manifest), lambda: check_chambers(ents), lambda: check_plates(world, ents),
        lambda: check_people(world, ents), lambda: check_orders(world, ents), lambda: check_forces(world, ents),
        lambda: check_footholds(ents), lambda: check_links(ents), lambda: check_markup(ents), lambda: check_images(ents),
        lambda: check_card_fields(world, ents), lambda: check_numbering(ents), lambda: check_schema(ents), lambda: check_logos(ents),
        lambda: check_reading_contract(world, ents),
    ]


_RUN = None


def _run_check(n: int) -> dict[str, list[str]]:
    return _RUN(n)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", metavar="TEXT", help="report only the checks whose title contains this text")
    ap.add_argument("--all", action="store_true", help="list every offender of a failed check, not the first 20")
    args = ap.parse_args()
    world = World()
    ents, manifest = load("entities.json"), load("manifest.json")
    results: dict[str, list[str]] = {}
    todo = checks(world, ents, manifest)

    def run(n: int) -> dict[str, list[str]]:
        try:  # one check that crashes must not hide what the others found
            return todo[n]()
        except Exception:  # noqa: BLE001
            return {f"check {n + 1} crashed": traceback.format_exc().strip().splitlines()[-4:]}

    global _RUN  # noqa: PLW0603  read by the forked workers, which share this process's data without copying it
    _RUN = run
    with ProcessPoolExecutor(min(os.cpu_count() or 4, 6), mp_context=multiprocessing.get_context("fork")) as pool:
        found = list(pool.map(_run_check, range(len(todo))))
    for got in found:
        for title, bad in got.items():
            if title in results:
                raise SystemExit(f"two checks report under the same title: {title}")
            results[title] = bad
    # a crashed check is always shown: its own title is lost, so --only could not find it
    shown = {t: b for t, b in results.items() if not args.only or args.only.lower() in t.lower() or t.endswith("crashed")}
    if not shown:
        sys.exit(f"--only {args.only}: no check has that in its title")
    for what, bad in shown.items():
        print(f"{'ok  ' if not bad else 'FAIL'} {what}" + (f": {len(bad)}\n  " + "\n  ".join(bad if args.all else bad[:20]) if bad else ""))
        if bad and os.environ.get("GITHUB_ACTIONS"):  # shown on the run's summary page
            print(f"::error title=verify: {what}::{len(bad)} offenders, first: {bad[0]}")
    failed = [t for t, b in shown.items() if b]
    print(f"\n{len(shown) - len(failed)} of {len(shown)} checks passed" + (f"; failed: {'; '.join(failed)}" if failed else ""))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
