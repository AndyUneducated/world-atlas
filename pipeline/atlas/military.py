"""Armed forces (M229): an entity for each force in world/military/ (kind force), from a state's armed forces as a
whole (level 0) through its services and independent forces (level 1) to its commands, districts, theatres, fleets
and armies (level 2). Each force names its commander (whose person card the people step requires), its motto, its
honorary titles and the collective honours it holds (tied to the order cards by orders.annotate), and may give a
defence zone, a list of divisions of its state that the map draws as one area (zones.geojson)."""
from __future__ import annotations

import json
import re
from pathlib import Path

TYPES = ("armed_forces", "service", "guard", "special", "border", "coast_guard", "gendarmerie", "militia", "peacekeeping",
         "theatre", "district",
         "command", "fleet", "army", "corps", "division", "brigade", "flotilla", "air_command",
         "regiment", "battalion", "garrison", "sector", "other")
# M240: forces go to level 2 (a division under a district under a service); a force with a defence zone of its own
# may go one level further, a front-line regiment or a garrison holding its own ground. M262: every force may go to
# level 3 (the regiments and battalions of a filled-in division), and none further
MAX_LEVEL = 3
MAX_ZONE_LEVEL = 3
# M262: a force big enough to have subunits has them: armed forces and services of 1,000 or more, level-2 forces of
# 5,000 or more, and in the military powers every level-2 force of 1,000 or more. Checked for the states listed in
# FILLED while the work goes state by state; None checks every state
FILL_MIN = {0: 1000, 1: 1000, 2: 5000}
FILL_DEEP = 1000
POWERS = {"country:CN", "country:US", "div_mxk885", "div_srn7wv", "div_s07wh5", "div_rbcxzz", "div_r9whm0"}
FILLED: set[str] | None = {"div_srn7wv"}
# M241: how a zone is coloured, by the service that holds it, and the echelon mark its name carries
SEA_TYPES = {"fleet", "flotilla", "coast_guard"}
SECURITY_TYPES = {"guard", "gendarmerie", "militia", "border", "peacekeeping"}
ECHELON = {"army": "XXXX", "corps": "XXX", "division": "XX", "brigade": "X", "regiment": "III", "battalion": "II"}
HONORARY = re.compile(r"（(?:荣誉|名誉)军衔）|（原衔）")
ENLISTED = re.compile(r"军士|士官|准尉|Sergeant|Petty Officer|Warrant Officer|Sergeant Major|Master Chief")
NAVY = re.compile(r"海军|Navy|Naval|舰队|Fleet|水师")
ID = re.compile(r"^mil_[0-9a-hjkmnp-tv-z]{6}$")
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
YEAR = re.compile(r"^\d{4}(\.(0[1-9]|1[0-2]))?$")
KEYS = ("id", "state", "parent", "type", "names", "aliases", "founded", "hq", "zone", "garrisons", "strength", "equipment",
        "commander", "offices", "motto", "titles", "honours", "ranks", "uniform", "flag", "colour", "notes")


def _both(t) -> bool:
    return isinstance(t, dict) and all(isinstance(t.get(k), str) and t[k].strip() for k in ("zh", "en"))


def _within(entities: dict, eid: str, state: str) -> bool:
    e = entities.get(eid) or {}
    return eid == state or state in (e.get("ancestors") or [])


def annotate(world, entities: dict) -> list[str]:
    """Add the force entities. Returns the problems found (the build warns them; verify fails on them)."""
    errors: list[str] = []
    forces = getattr(world, "forces", [])
    by_id: dict[str, dict] = {}
    for f in forces:
        fid = f.get("id", "")
        if not ID.match(str(fid)) or fid in by_id:
            errors.append(f"force id {fid!r} malformed or used twice")
            continue
        by_id[fid] = f

    def level(fid: str, seen=()) -> int | None:
        f = by_id[fid]
        p = f.get("parent")
        if not p:
            return 0
        if p not in by_id or p in seen:
            return None
        up = level(p, (*seen, fid))
        return None if up is None else up + 1

    names: dict[tuple[str, str], str] = {}
    for fid, f in by_id.items():
        say = lambda m, fid=fid, f=f: errors.append(f"{fid} {(f.get('names') or {}).get('zh', '')}: {m}")  # noqa: E731
        if extra := set(f) - set(KEYS):
            say(f"unknown keys {sorted(extra)}")
        st = f.get("state")
        if (entities.get(st or "") or {}).get("subtype") != "country":
            say(f"state {st} is not a state")
            continue
        if not _both(f.get("names")):
            say("names need zh and en")
            continue
        for k in ("notes", "motto", "equipment"):
            if not _both(f.get(k)):
                say(f"{k} needs zh and en")
        if f.get("type") not in TYPES:
            say(f"type {f.get('type')!r} is not one of {', '.join(TYPES)}")
        p = f.get("parent")
        if p and p not in by_id:
            say(f"parent {p} is not a force")
        elif p and by_id[p].get("state") != st:
            say(f"parent {p} serves another state")
        lv = level(fid)
        if lv is None:
            say("its parents run in a circle")
        elif lv > MAX_ZONE_LEVEL or (lv > MAX_LEVEL and not f.get("zone")):
            say(f"level {lv}: forces go down to level {MAX_LEVEL}")
        if "founded" in f and not YEAR.match(str(f["founded"])):
            say("founded is YYYY or 'YYYY.MM'")
        elif "founded" in f and int(str(f["founded"])[:4]) > world_now():
            say(f"founded {f['founded']}, after the present year")
        hq = f.get("hq")
        if not hq or hq not in entities:
            say(f"hq {hq} is not on the map")
        elif not _within(entities, hq, st):
            say(f"hq {hq} is outside its state")
        for d in f.get("zone") or []:
            if (entities.get(d) or {}).get("kind") != "division":
                say(f"zone {d} is not a division")
            elif not _within(entities, d, st):
                say(f"zone {d} is outside its state")
        for g in f.get("garrisons") or []:
            e = entities.get(g) or {}
            if e.get("kind") != "place":
                say(f"garrison {g} is not a place")
            elif not _within(entities, g, st):
                say(f"garrison {g} is outside its state")
        if not isinstance(f.get("strength"), int) or f["strength"] <= 0:
            say("strength is a whole number of people")
        c = f.get("commander")
        if not (isinstance(c, dict) and _both(c.get("title")) and _both(c.get("name"))):
            say("commander gives a title and a name (zh, en)")
        for k in ("offices",):
            for i, o in enumerate(f.get(k) or []):
                if not (isinstance(o, dict) and _both(o.get("title")) and _both(o.get("name"))):
                    say(f"{k}[{i}] gives a title and a name (zh, en)")
        for k in ("titles", "honours", "ranks"):
            if k in f and not (isinstance(f[k], list) and all(_both(x) for x in f[k])):
                say(f"{k} is a list of zh and en texts")
        if "ranks" in f and lv not in (0, 1):
            say("a rank ladder belongs to the armed forces or a service")
        u = f.get("uniform")
        if u is not None and not (_both(u) and isinstance(u.get("prompt"), str) and u["prompt"].strip()):
            say("uniform gives zh, en and a prompt for the portrait painter")
        if "colour" in f and not HEX.match(str(f["colour"])):
            say("colour is #RRGGBB")
        if f.get("zone") and "colour" not in f:
            say("a force with a defence zone gives its colour")
        al = f.get("aliases") or {}
        if not isinstance(al, dict) or set(al) - {"zh", "en"} or not all(isinstance(v, list) and all(isinstance(x, str) for x in v) for v in al.values()):
            say("aliases give lists of zh and en names")
            al = {}
        # an other name links the force wherever a text gives it, so it names one force only; two states' forces may
        # share a name (a coast guard), which then links neither
        for lang in ("zh", "en"):
            for n in al.get(lang) or []:
                if (lang, n) in names and names[(lang, n)] != fid:
                    say(f"other name {n} is also {names[(lang, n)]}: an other name links one force")
                names[(lang, n)] = fid
        if f.get("flag") is not None:
            from .world import World  # noqa: PLC0415  the flag rules live with the world's other flags
            errors += [f"{fid}: flag {m}" for m in World._flag_errors(f, drawn_ok=True)]

    # a state with force cards gives one at the top for each force its card lists, under the same name
    tops: dict[str, set[str]] = {}
    for f in by_id.values():
        if not f.get("parent") and _both(f.get("names")):
            tops.setdefault(f.get("state"), set()).add(f["names"]["zh"])
    for st, have in tops.items():
        listed = {x["names"]["zh"] for x in (((entities.get(st) or {}).get("nation") or {}).get("military") or {}).get("forces") or []}
        for n in sorted(listed - have):
            errors.append(f"{st}: its card lists the force {n}, which has no force card at the top (no parent)")
        for n in sorted(have - listed):
            errors.append(f"{st}: the force {n} has no parent but is not among the forces its state's card lists")

    # an other name may not be another force's own name either (it would then link neither)
    for fid, f in by_id.items():
        for lang in ("zh", "en"):
            for n in ((f.get("aliases") or {}).get(lang) or []) if isinstance(f.get("aliases"), dict) else []:
                for oid, o in by_id.items():
                    if oid != fid and (o.get("names") or {}).get(lang) == n:
                        errors.append(f"{fid}: other name {n} is the name of {oid}")

    # M240: a zone lies inside the zone of the nearest force above it that has one; sibling zones do not overlap
    def covers(zone: set, did: str) -> bool:
        seen = set()
        while did and did not in seen:
            if did in zone:
                return True
            seen.add(did)
            did = (world.divisions.get(did) or {}).get("parent")
        return False

    for fid, f in by_id.items():
        z = set(f.get("zone") or [])
        if not z:
            continue
        up = by_id.get(f.get("parent") or "")
        while up and not up.get("zone"):
            up = by_id.get(up.get("parent") or "")
        if up and (out := [d for d in z if not covers(set(up["zone"]), d)]):
            errors.append(f"{fid} {f['names']['zh']}: its defence zone reaches outside {up['names']['zh']}'s: {', '.join(out)}")
    zoned: dict[str, list[dict]] = {}
    for f in by_id.values():
        if f.get("zone"):
            zoned.setdefault(f.get("parent") or f"top:{f.get('state')}", []).append(f)
    for group in zoned.values():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                za, zb = set(a["zone"]), set(b["zone"])
                if any(covers(za, d) for d in zb) or any(covers(zb, d) for d in za):
                    errors.append(f"{a['id']} {a['names']['zh']} / {b['id']} {b['names']['zh']}: sibling defence zones overlap")

    # one entity per force that names its state
    kids: dict[str, list[str]] = {}
    for fid, f in by_id.items():
        if f.get("parent") in by_id:
            kids.setdefault(f["parent"], []).append(fid)
    for fid, f in by_id.items():
        lv, n = level(fid), f.get("strength")
        if kids.get(fid) or lv is None or not isinstance(n, int) or (FILLED is not None and f.get("state") not in FILLED):
            continue
        floor = FILL_DEEP if lv == 2 and f.get("state") in POWERS else FILL_MIN.get(lv)
        if floor and n >= floor:
            errors.append(f"{fid} {f['names']['zh']}: {n:,} strong at level {lv} but has no subunits (M262)")
    for fid, f in by_id.items():
        st = entities.get(f.get("state") or "")
        if not st or st.get("subtype") != "country" or not _both(f.get("names")):
            continue
        hq = entities.get(f.get("hq") or "") or {}
        body = {k: f[k] for k in ("type", "founded", "hq", "zone", "garrisons", "strength", "equipment", "commander", "offices",
                                   "motto", "titles", "honours", "ranks", "uniform", "colour", "aliases") if k in f}
        body["level"] = level(fid) or 0
        body["parent"] = f.get("parent")
        body["children"] = sorted(kids.get(fid, []), key=lambda k: list(by_id).index(k))
        e = {"id": fid, "kind": "force", "subtype": f.get("type"), "status": "canon", "names": f["names"],
             "state": st["id"], "ancestors": [*(st.get("ancestors") or []), st["id"]],
             "notes": f.get("notes"), "force": body}
        if f.get("flag") is not None:
            e["flag"] = f["flag"]
        if hq.get("center"):
            e["center"] = hq["center"]
        boxes = [entities[d]["bbox"] for d in f.get("zone") or [] if (entities.get(d) or {}).get("bbox")]
        if boxes:
            e["bbox"] = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
        elif hq.get("bbox"):
            e["bbox"] = hq["bbox"]
        entities[fid] = e
    # each place a force garrisons names it; each state lists its armed forces
    for fid, f in by_id.items():
        if fid not in entities:
            continue
        for g in f.get("garrisons") or []:
            if (entities.get(g) or {}).get("kind") == "place":
                entities[g].setdefault("garrisons", []).append(fid)
    return errors


def world_now() -> int:
    from .people import NOW  # noqa: PLC0415
    return NOW


def _chain(entities: dict, e: dict):
    """A force and the forces above it, nearest first."""
    while e:
        yield e
        e = entities.get(e["force"].get("parent") or "")


def zone_tier(entities: dict, e: dict) -> int:
    """A zone's tier (M240): 1, and one more for each force above it that holds a zone of its own (at most 3)."""
    return min(3, sum(1 for f in _chain(entities, e) if f["force"].get("zone")))


def zone_branch(entities: dict, e: dict) -> str:
    """The service a zone's colour stands for (M241): sea for a fleet, flotilla or coast guard or anything in a navy;
    security for guards, gendarmes, militias, border troops and peacekeepers; land for the rest."""
    for f in _chain(entities, e):
        t = f["force"]["type"]
        if t in SEA_TYPES or (t == "service" and NAVY.search(f["names"]["zh"] + " " + f["names"]["en"])):
            return "sea"
        if t in SECURITY_TYPES:
            return "security"
    return "land"


def write_zones(entities: dict, out: Path) -> int:
    """zones.geojson: each force's defence zone as one area, the union of its divisions' shapes in divisions.geojson,
    with its tier, service and echelon mark (M240, M241). Outer tiers come first, so inner ones draw over them.
    Returns how many zones were written."""
    from shapely.geometry import mapping, shape  # noqa: PLC0415
    from shapely.ops import unary_union  # noqa: PLC0415

    src = out / "divisions.geojson"
    shapes: dict[str, object] = {}
    if src.exists():
        for feat in json.loads(src.read_text(encoding="utf-8"))["features"]:
            pid = (feat.get("properties") or {}).get("id")
            if pid and feat.get("geometry"):
                shapes.setdefault(pid, []).append(shape(feat["geometry"]))
    feats = []
    for e in entities.values():
        if e.get("kind") != "force" or not (e["force"].get("zone")):
            continue
        parts = [g.buffer(0) for d in e["force"]["zone"] for g in shapes.get(d, [])]
        if not parts:
            continue
        geom = unary_union(parts).simplify(0.002, preserve_topology=True)
        props = {"id": e["id"], "state": e["state"], "level": e["force"]["level"], "tier": zone_tier(entities, e),
                 "branch": zone_branch(entities, e), "color": e["force"].get("colour"),
                 "name_zh": e["names"]["zh"], "name_en": e["names"]["en"]}
        if mark := ECHELON.get(e["force"]["type"]):
            props["echelon"] = mark
        feats.append({"type": "Feature", "geometry": mapping(geom), "properties": props})
    feats.sort(key=lambda f: f["properties"]["tier"])
    # a label inside each zone; a point names its zone as label_of, so the selection outline takes only the area
    for f in list(feats):
        pt = shape(f["geometry"]).representative_point()
        props = {k: v for k, v in f["properties"].items() if k != "id"}
        feats.append({"type": "Feature", "geometry": mapping(pt), "properties": {**props, "label_of": f["properties"]["id"]}})
    with open(out / "zones.geojson", "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "features": feats}, fh, ensure_ascii=False, separators=(",", ":"))
    return len(feats) // 2


def rank_errors(entities: dict) -> list[str]:
    """Every commander's card gives a rank from a ladder of their state's armed forces or of the service they serve
    in, so that uniforms and ranks stay one system within a state."""
    ladders: dict[str, list[str]] = {}
    for e in entities.values():
        if e.get("kind") == "force":
            ladders.setdefault(e["state"], []).extend(r["zh"] for r in e["force"].get("ranks") or [])
    out = []
    for p in entities.values():
        if p.get("kind") != "person" or not any(r.get("role") in ("commander", "staff") for r in p.get("roles") or []):
            continue
        for r in p["roles"]:
            if r.get("role") not in ("commander", "staff"):
                continue
            st = entities[r["at"]]["state"]
            rank = ((p.get("person") or {}).get("rank") or {}).get("zh", "")
            if r["role"] == "staff" and not rank:  # M248: a civilian on a force's staff (a minister, a chaplain) has none
                continue
            if r["role"] == "staff" and ENLISTED.search(rank + " " + ((p.get("person") or {}).get("rank") or {}).get("en", "")):
                continue  # a senior enlisted adviser's grade: the ladders list the officers
            if r["role"] == "staff" and HONORARY.search(rank):
                continue  # an honorary or former rank (a sultan's, a retired officer's) is not the force's ladder
            if not ladders.get(st):
                out.append(f"{p['id']} {p['names']['zh']}: {entities[st]['names']['zh']} has no rank ladder (ranks: on its armed forces)")
            elif not any(x in rank for x in ladders[st]):
                out.append(f"{p['id']} {p['names']['zh']}: rank {rank or '(none)'} is not on the ladders of {entities[st]['names']['zh']}")
    return out
