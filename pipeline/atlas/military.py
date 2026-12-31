"""Armed forces (M229): an entity for each force in world/military/ (kind force), from a state's armed forces as a
whole (level 0) through its services and independent forces (level 1) and its commands, districts, theatres, fleets
and armies (level 2) to their divisions, brigades and regiments (level 3, since M262). Each force names its commander (whose person card the people step requires), its motto, its
honorary titles and the collective honours it holds (tied to the order cards by orders.annotate), and may give a
defence zone, a list of divisions of its state that the map draws as one area (zones.geojson).

M314: what a force is is written on its record, not read from its name: `branch` (its service: stated, or its type's,
or that of the force above it), `arms` (its own kinds of troops), `echelon` (its type's, or stated), `number` (its
own) and `union` (the union of states whose joint force its tree is). The name is held to the fields where it states
them (name_errors), numbers run without gaps or world/registry/numbering.yaml says why (numbering_errors), and the
forces under a force are not stronger than it (strength_errors)."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import yaml

from . import debt, schema

TYPES = schema.values("force_type")  # the kinds of force: schema/enums.json, with their names
# M240: forces go to level 2 (a division under a district under a service); a force with a defence zone of its own
# may go one level further, a front-line regiment or a garrison holding its own ground. M262: every force may go to
# level 3 (the regiments and battalions of a filled-in division), and none further
MAX_LEVEL = 3
MAX_ZONE_LEVEL = 3
# M262: a force big enough to have subunits has them: armed forces and services of 1,000 or more, level-2 forces of
# 5,000 or more, and in a military power every level-2 force of 1,000 or more. Which states are military powers is
# written on their records (`traits.military_power: true`, M315).
FILL_MIN = {0: 1000, 1: 1000, 2: 5000}
FILL_DEEP = 1000
# M314: what a type gives its forces of itself, what colours a zone and what marks its name are the definition's
# (schema/enums.json: `arms`, `branch`, `echelon`, `zone` on force_type's values; `zone` on force_branch's; `mark` and
# `series` on force_echelon's)
TYPE = schema.names("force_type")
BRANCH = schema.names("force_branch")
ECHELON = schema.names("force_echelon")
ARM = schema.names("force_arm")
NUMBERING = Path(__file__).resolve().parents[2] / "world" / "registry" / "numbering.yaml"
# M315: whether a rank is honorary, former or an enlisted grade is a field of the person's record (`rank_standing`).
# A rank's words are read only to hold them to it: the two notes a card writes after such a rank, each with the
# standing it says (the same fact written twice by the author, so the check compares; it is no source)
STANDING_NOTE = {"（荣誉军衔）": "honorary", "（名誉军衔）": "honorary", "（原衔）": "former"}
ID = re.compile(r"^mil_[0-9a-hjkmnp-tv-z]{6}$")
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
YEAR = re.compile(r"^\d{4}(\.(0[1-9]|1[0-2]))?$")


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
        # M314: what it is, as fields
        if f.get("type") == "service" and not f.get("branch"):
            say("a service states its branch (branch: army, navy, air_force …: schema/enums.json force_branch)")
        if "echelon" in f and (TYPE.get(f.get("type")) or {}).get("echelon"):
            say(f"its type {f['type']} is its echelon; echelon is stated only where the type is not one")
        if "number" in f and not (isinstance(f["number"], int) and f["number"] > 0):
            say("number is its own number, a whole number")
        if "union" in f:
            if p:
                say("union is stated on the top force of a tree (one with no parent); the forces under it follow")
            elif (entities.get(f["union"]) or {}).get("kind") != "bloc" or (entities[st].get("nation") or {}).get("bloc") != f["union"]:
                say(f"union {f['union']} is not the union its state belongs to")
        if "charge" in f and "charges" in f:
            say("charge settles its insignia; charges offers some: write one of the two")
        if "founded" in f and not YEAR.match(str(f["founded"])):
            say("founded is YYYY or 'YYYY.MM'")
        elif "founded" in f and int(str(f["founded"])[:4]) > world_now():
            say(f"founded {f['founded']}, after the present year")
        # where its headquarters is (M313): `hq` the base, a place; `hq_in` the district, city or state; at least one
        if not f.get("hq") and not f.get("hq_in"):
            say("names where its headquarters is: hq (its base, a place) or hq_in (the district, city or state)")
        for key, kind in (("hq", "place"), ("hq_in", "division")):
            if (at := f.get(key)) is None:
                continue
            if (entities.get(at) or {}).get("kind") != kind:
                say(f"{key} {at} is not a {kind} on the map (hq is a place, hq_in a division)")
            elif not _within(entities, at, st):
                say(f"{key} {at} is outside its state")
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
        for k in ("titles", "ranks", "enlisted_ranks"):  # its honours are records (schema/types.json Honour; atlas/orders.py holds them)
            if k in f and not (isinstance(f[k], list) and all(_both(x) for x in f[k])):
                say(f"{k} is a list of zh and en texts")
        if "enlisted_ranks" in f and lv not in (0, 1):
            say("a ladder of enlisted grades belongs to the armed forces or a service")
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
        for n in sorted(have - listed):  # the other way (a listed force without a card) is write_branches', for every state and union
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
        if kids.get(fid) or lv is None or not isinstance(n, int):
            continue
        power = ((world.states.get(f.get("state")) or {}).get("traits") or {}).get("military_power")
        if power is None and lv == 2 and n >= FILL_DEEP:  # only a state that states it is held to either rule
            errors.append(f"{fid} {f['names']['zh']}: its state {f.get('state')} does not say whether it is a military power (traits.military_power)")
            continue
        floor = FILL_DEEP if lv == 2 and power else FILL_MIN.get(lv)
        if floor and n >= floor:
            errors.append(f"{fid} {f['names']['zh']}: {n:,} strong at level {lv} but has no subunits (M262)")
    def up(fid: str):
        """A force and those above it, nearest first."""
        seen = set()
        while fid in by_id and fid not in seen:
            seen.add(fid)
            yield by_id[fid]
            fid = by_id[fid].get("parent")

    for fid, f in by_id.items():
        st = entities.get(f.get("state") or "")
        if not st or st.get("subtype") != "country" or not _both(f.get("names")):
            continue
        hq = entities.get(f.get("hq") or f.get("hq_in") or "") or {}
        body = {k: f[k] for k in schema.shape_keys("ForceFacts") if k in f}  # the record's facts: schema/types.json ForceFacts
        # M314: its branch is the nearest stated or given by a type, from itself upward; its echelon its own; its
        # union that of the top of its tree
        branch = next((b for x in up(fid) if (b := x.get("branch") or (TYPE.get(x.get("type")) or {}).get("branch"))), None)
        if branch is None:
            errors.append(f"{fid} {f['names']['zh']}: no branch: neither it nor any force above it states one or is of a type that gives one "
                          f"(branch: on the top force of its tree; schema/enums.json force_branch)")
            continue
        # a branch may be for some types of force only: `joint` is a joint body's, and a formation under one (a brigade
        # straight under the armed forces) says which service it is rather than take it from above
        own_echelon = f.get("echelon") or (TYPE.get(f.get("type")) or {}).get("echelon")
        if (only := BRANCH[branch].get("types")) and (f.get("type") not in only or own_echelon):
            stated = "states" if f.get("branch") else "would take"
            errors.append(f"{fid} {f['names']['zh']}: {stated} the branch {branch}, which only {', '.join(only)} may be, and no formation: "
                          f"write branch: (army, navy, air_force …) on its record, the service it belongs to")
            continue
        body["branch"] = branch
        # every force is of at least one arm, its own or its type's, and of no arm its branch cannot have
        arms = [*(f.get("arms") or []), *((TYPE.get(f.get("type")) or {}).get("arms") or [])]
        if not arms:
            errors.append(f"{fid} {f['names']['zh']}: of no arm: its type {f.get('type')} gives none and its record states none; write arms: "
                          f"(what kind of troops it is: schema/enums.json force_arm) on its record")
        for a in arms:
            if (ok := (ARM.get(a) or {}).get("branches")) and branch not in ok:
                errors.append(f"{fid} {f['names']['zh']}: arm {a} is for forces of {', '.join(ok)}; its branch is {branch}")
        if echelon := f.get("echelon") or (TYPE.get(f.get("type")) or {}).get("echelon"):
            body["echelon"] = echelon
        if union := [x for x in up(fid)][-1].get("union"):
            body["union"] = union
        body["level"] = level(fid) or 0
        body["parent"] = f.get("parent")
        body["children"] = sorted(kids.get(fid, []), key=lambda k: precedence(by_id[k]))  # M316: the stated order, not the files'
        e = {"id": fid, "kind": "force", "subtype": f.get("type"), "status": "canon", "names": f["names"],
             "state": st["id"], "ancestors": [st["id"], *(st.get("ancestors") or [])],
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
    errors += write_branches(entities)
    # each place a force garrisons names it, the forces in their state's order of precedence
    for fid, f in sorted(by_id.items(), key=lambda kv: precedence(kv[1])):
        if fid not in entities:
            continue
        for g in f.get("garrisons") or []:
            if (entities.get(g) or {}).get("kind") == "place":
                entities[g].setdefault("garrisons", []).append(fid)
    return errors


def write_branches(entities: dict) -> list[str]:
    """M324: the branches a state's card shows under each of its forces come from the force cards, the one place a
    force's branch is written. Until M324 the state's record listed them a second time (`nation.military.forces[]
    .branches`), and a quarter of the lists named a branch no force of the tree had. A force's line is the branch of
    its top force and of every force under it, in the order of the enum; `joint` is left out where a service stands
    in the tree (the services then say what serves in it), and a unit lent in whole from another force adds none. A union's card lists its joint forces, whose cards
    stand under member states: they are found by the union their tree states. Returns the forces a card lists that
    have no card at the top of a tree: without one there is nothing to say what they are."""
    order = schema.values("force_branch")
    tops: dict[tuple[str, str], str] = {}
    for fid, e in sorted(entities.items()):
        if e.get("kind") == "force" and not e["force"].get("parent"):
            tops.setdefault((e["state"], e["names"]["zh"]), fid)
            if e["force"].get("union"):
                tops.setdefault((e["force"]["union"], e["names"]["zh"]), fid)

    def lent(e: dict) -> bool:
        held = e["force"].get("strength_apart") or {}
        return held.get("as") == "double_counted" and held.get("count") == e["force"].get("strength")

    def under(fid: str) -> tuple[set[str], bool]:
        """(the branches of a force and of those under it, whether a service stands among them). A unit all of whose
        people are counted in another force (lent in from another service) adds nothing: it is that force's."""
        out, service = {entities[fid]["force"]["branch"]}, entities[fid].get("subtype") == "service"
        for k in entities[fid]["force"]["children"]:
            if k in entities and not lent(entities[k]):
                more, s = under(k)
                out, service = out | more, service or s
        return out, service
    errors = []
    for eid, e in sorted(entities.items()):
        mil = (e.get("nation") or {}).get("military") if isinstance(e.get("nation"), dict) else None
        if not isinstance(mil, dict) or not mil.get("forces"):
            continue
        rows = []
        for row in mil["forces"]:
            top = tops.get((eid, (row.get("names") or {}).get("zh")))
            if top is None:
                # the row stays as written, without branches: the card is then not as its definition says, and the build stops on it
                errors.append(f"{eid}: its card lists the force {(row.get('names') or {}).get('zh')}, which has no force card at the top of a tree "
                              f"(world/military): its branches are the cards', so a listed force needs its card")
                rows.append(row)
                continue
            have, service = under(top)
            # `joint` says what a joint body is where no service under it says more (a joint staff, a joint command)
            rows.append({**row, "branches": [b for b in order if b in have and (b != "joint" or not service)]})
        # a new block: the source's own record is not written on
        e["nation"] = {**e["nation"], "military": {**mil, "forces": rows}}
    return errors


def precedence(f: dict) -> tuple:
    """Where a force stands in a list of forces (M316): by state, then by its place in the state's order of
    precedence (`precedence` on its record). The forces under a force and the forces at a place are listed so; until
    M316 they stood in the order of the source files' names."""
    return (str(f.get("state")), f["precedence"], f["id"])


def source_errors(world) -> list[str]:
    """M316: every force states its place in its state's order of precedence, and no two of a state the same one. (The
    record's shape, schema/kinds/force.json `source`, already requires the field.)"""
    out, taken = [], {}
    for f in world.forces:
        n = f.get("precedence")
        if not isinstance(n, int) or isinstance(n, bool) or n < 1:
            out.append(f"{f.get('id')}: precedence is a positive whole number, its place among its state's forces (pipeline/new_card.py gives the next)")
        elif (other := taken.setdefault((f.get("state"), n), f.get("id"))) != f.get("id"):
            out.append(f"{f.get('id')}: precedence {n} is {other}'s in the same state: each force of a state has its own")
    return out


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
    """What a zone's colour stands for (M241; from M314 by fields): what its type says of itself (a fleet's or a
    flotilla's is the sea's), else what its branch says (sea for a navy, a coast guard or marines; security for
    guards, gendarmes, militias, border troops, peacekeepers and the like), else land."""
    return TYPE[e["subtype"]].get("zone") or BRANCH[e["force"]["branch"]].get("zone") or "land"


def write_zones(entities: dict, out: Path, divisions: list[dict]) -> int:
    """zones.geojson: each force's defence zone as one area, the union of its divisions' shapes (`divisions`: the
    features of divisions.geojson), with its tier, service and echelon mark (M240, M241). Outer tiers come first, so
    inner ones draw over them; within a tier, in the order of the forces' ids. Returns how many zones were written."""
    from shapely.geometry import mapping, shape  # noqa: PLC0415
    from shapely.ops import unary_union  # noqa: PLC0415

    shapes: dict[str, object] = {}
    for feat in divisions:
        pid = (feat.get("properties") or {}).get("id")
        if pid and feat.get("geometry"):
            shapes.setdefault(pid, []).append(shape(feat["geometry"]))
    feats = []
    for _, e in sorted(entities.items()):
        if e.get("kind") != "force" or not (e["force"].get("zone")):
            continue
        parts = [g.buffer(0) for d in e["force"]["zone"] for g in shapes.get(d, [])]
        if not parts:
            continue
        geom = unary_union(parts).simplify(0.002, preserve_topology=True)
        props = {"id": e["id"], "state": e["state"], "level": e["force"]["level"], "tier": zone_tier(entities, e),
                 "branch": zone_branch(entities, e), "color": e["force"].get("colour"),
                 "name_zh": e["names"]["zh"], "name_en": e["names"]["en"]}
        if "echelon" in e["force"]:
            props["echelon"] = ECHELON[e["force"]["echelon"]]["mark"]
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


def rank_errors(world, entities: dict) -> list[str]:
    """Every commander's card gives a rank from a ladder of their state's armed forces or of the service they serve
    in, so that uniforms and ranks stay one system within a state. A member of a force's staff may bear a rank that
    is no rung of those ladders, and then their record says which kind it is (`rank_standing`, M315): honorary,
    former, or an enlisted grade (the ladders list the officers)."""
    ladders: dict[str, list[str]] = {}
    enlisted: dict[str, list[str]] = {}
    for e in entities.values():
        if e.get("kind") == "force":
            ladders.setdefault(e["state"], []).extend(r["zh"] for r in e["force"].get("ranks") or [])
            enlisted.setdefault(e["state"], []).extend(r["zh"] for r in e["force"].get("enlisted_ranks") or [])
    out = []
    for p in entities.values():
        if p.get("kind") != "person":
            continue
        own, rank_zh = (p.get("person") or {}).get("rank_standing"), ((p.get("person") or {}).get("rank") or {}).get("zh", "")
        said = next((s for note, s in STANDING_NOTE.items() if note in rank_zh), None)
        if own is not None and not rank_zh:
            out.append(f"{p['id']} {p['names']['zh']}: rank_standing {own}, and no rank")
        elif said != own and (said or own in STANDING_NOTE.values()):
            out.append(f"{p['id']} {p['names']['zh']}: rank {rank_zh!r} and rank_standing {own!r} do not agree (an honorary rank is written "
                       f"…（荣誉军衔） with rank_standing: honorary, a former one …（原衔） with rank_standing: former)")
        if not any(r.get("role") in ("commander", "staff") for r in p.get("roles") or []):
            continue
        for r in p["roles"]:
            if r.get("role") not in ("commander", "staff"):
                continue
            st = entities[r["at"]]["state"]
            rank = ((p.get("person") or {}).get("rank") or {}).get("zh", "")
            if r["role"] == "staff" and not rank:  # M248: a civilian on a force's staff (a minister, a chaplain) has none
                continue
            if r["role"] == "staff" and own == "enlisted":
                # a senior enlisted adviser's grade: no rung of the officers' ladder, and one of the enlisted grades
                # the state's forces list (enlisted_ranks), so that the field cannot wave any rank through
                if not any(x in rank for x in enlisted.get(st, [])):
                    out.append(f"{p['id']} {p['names']['zh']}: rank_standing enlisted, and rank {rank} is none of the enlisted grades of "
                               f"{entities[st]['names']['zh']} (enlisted_ranks: on its armed forces or the service)")
                continue
            if r["role"] == "staff" and own:
                continue  # an honorary or a former rank (each held to the note in the rank's words): no rung of the officers' ladder
            if not ladders.get(st):
                out.append(f"{p['id']} {p['names']['zh']}: {entities[st]['names']['zh']} has no rank ladder (ranks: on its armed forces)")
            elif not any(x in rank for x in ladders[st]):
                out.append(f"{p['id']} {p['names']['zh']}: rank {rank or '(none)'} is not on the ladders of {entities[st]['names']['zh']} "
                           f"(a rank of the staff that is no rung of them says which kind it is: rank_standing: honorary | former | enlisted)")
    return out


# ---------------------------------------------------------------- M314: the name, the numbers and the strength held to the fields

ORDINAL = re.compile(r"第\s*([0-9]+|[〇零一二两三四五六七八九十百]+|[IVXLC]+(?![A-Za-z]))")
DIGITS = {c: i for i, c in enumerate("〇一二三四五六七八九")} | {"零": 0, "两": 2}
ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
# the word a numbered formation's Chinese name ends in, and the echelon it says
ECHELON_WORDS = (("集团军", "army"), ("军团", "corps"), ("师团", "division"), ("军", "corps"), ("师", "division"), ("旅", "brigade"),
                 ("团", "regiment"), ("营", "battalion"))


# the word a service's Chinese name ends in, and the branch it says (the longer first: 太空军 is not 空军)
SERVICE_WORDS = (("海军陆战队", "marines"), ("太空军", "space_force"), ("防空军", "air_defence"), ("火箭军", "rocket_force"), ("海军", "navy"),
                 ("空军", "air_force"), ("陆军", "army"))


def written_number(s: str) -> int | None:
    """3, 三, 十二, 一〇一, 一百零一 and XIV as numbers."""
    if s.isdigit():
        return int(s)
    if all(c in ROMAN for c in s):
        return sum(-ROMAN[c] if ROMAN[c] < ROMAN.get(s[i + 1:i + 2], 0) else ROMAN[c] for i, c in enumerate(s))
    if all(c in DIGITS for c in s):
        return int("".join(str(DIGITS[c]) for c in s))
    total, cur = 0, 0
    for c in s:
        if c in DIGITS:
            cur = DIGITS[c]
        elif c == "十":
            total, cur = total + (cur or 1) * 10, 0
        elif c == "百":
            total, cur = total + (cur or 1) * 100, 0
        else:
            return None
    return total + cur


def _forces(entities: dict) -> dict[str, dict]:
    return {k: e for k, e in entities.items() if e.get("kind") == "force"}


def name_errors(world, entities: dict) -> list[str]:
    """A force's name and its fields say the same thing where the name says it. Both are the author's words, so this
    holds one to the other and takes neither from the other: the last 第 N of its Chinese name that is not part of
    the designation of a force above it (第 2 旅第 3 营 under 第 2 旅) is its `number`, and a number is in the name; the
    formation word the name ends in after its number (师, 旅, 营 …) is its echelon."""
    forces = _forces(entities)
    own: dict[str, str | None] = {}  # a force's own designation, from its number on: 第 3 步兵旅

    def designation(fid: str) -> tuple[list[int], str | None]:
        e = forces[fid]
        # a gloss in brackets is another name: its number counts only where the name before it has none
        zh = re.sub(r"（.*$", "", e["names"]["zh"])
        if not ORDINAL.search(zh):
            zh = e["names"]["zh"]
        covered = [False] * len(zh)
        p = e["force"].get("parent")
        while p in forces:
            if p not in own:
                designation(p)
            if own[p] and own[p] in zh:
                i = zh.index(own[p])
                covered[i:i + len(own[p])] = [True] * len(own[p])
            p = forces[p]["force"].get("parent")
        mine = [m for m in ORDINAL.finditer(zh) if not covered[m.start()]]
        own[fid] = re.sub(r"[「（(].*$", "", zh[mine[-1].start():]) if mine else None
        return [written_number(m.group(1)) for m in mine], own[fid]

    out = []
    for fid, e in forces.items():
        numbers, mine = designation(fid)
        say = lambda m, e=e: out.append(f"{e['id']} {e['names']['zh']}: {m}")  # noqa: E731
        n = e["force"].get("number")
        if numbers and n is None:
            say(f"its name gives it the number {numbers[-1]}; write number: {numbers[-1]} on its record (world/military)")
        elif numbers and n != numbers[-1]:
            say(f"number is {n}, its name says {numbers[-1]}")
        elif n is not None and not numbers:
            say(f"number is {n}, and its name gives it none (a number in the name of a force above it is that force's)")
        # a service whose name ends in a service's word is of that branch
        if e["subtype"] == "service":
            word = next((b for w, b in SERVICE_WORDS if e["names"]["zh"].endswith(w)), None)
            if word and e["force"]["branch"] != word:
                say(f"a service whose name ends as a {word}'s does; its branch is {e['force']['branch']}")
        if mine:
            word = next((ech for w, ech in ECHELON_WORDS if mine.endswith(w)), None)
            if word and e["force"].get("echelon") != word:
                say(f"its name ends in a formation word that says {word}; its echelon is {e['force'].get('echelon', 'not stated')} "
                    f"(echelon: {word} on its record, where its type is not that echelon)")
    return out


@lru_cache(maxsize=None)
def numbering() -> dict:
    return (yaml.safe_load(NUMBERING.read_text(encoding="utf-8")) or {}) if NUMBERING.exists() else {}


def numbering_errors(world, entities: dict) -> list[str]:
    """A state's (a union's, for its joint forces) numbered armies, corps, divisions and brigades run from 1 without
    a gap (M277; from M314 over the forces' `number` and echelon): each number up to the highest is a force with a
    card or is listed for that echelon under `absent` in world/registry/numbering.yaml; a state that says its
    numbers follow a `system` of their own is not checked. A number listed as absent that a card bears is an error."""
    forces, table, out = _forces(entities), numbering(), []
    owners = {e["force"].get("union") or e["state"] for e in forces.values()}
    series = [k for k, row in ECHELON.items() if row.get("series")]
    for key, row in table.items():
        where = f"world/registry/numbering.yaml: {key}"
        if not isinstance(row, dict) or set(row) - {"system", "absent", "roads"} or not row:
            out.append(f"{where} gives `system` (zh, en: how its forces' numbers run) or `absent` (echelon: the numbers no card bears), "
                       f"and `roads` where its road numbers are no sequence")
            continue
        if set(row) == {"roads"}:
            continue  # nothing about its forces: its roads' numbers are held by atlas/traits.py
        if key not in owners:
            out.append(f"{where} is not a state or union that has forces")
        if "system" in row and not _both(row["system"]):
            out.append(f"{where}: system says in zh and en how its numbers run")
        for ech, ns in (row.get("absent") or {}).items():
            if ech not in series or not (isinstance(ns, list) and ns and all(isinstance(n, int) and n > 0 for n in ns)):
                out.append(f"{where}: absent lists numbers under one of {', '.join(series)}")
    have: dict[tuple[str, str], dict[int, str]] = {}
    for e in forces.values():
        if "number" in e["force"] and e["force"].get("echelon") in series:
            have.setdefault((e["force"].get("union") or e["state"], e["force"]["echelon"]), {})[e["force"]["number"]] = e["id"]
    for (owner, ech), cards in sorted(have.items()):
        row = table.get(owner) or {}
        if not isinstance(row, dict) or "system" in row:
            continue
        absent = (row.get("absent") or {}).get(ech) or []
        name = entities[owner]["names"]["zh"]
        for n in absent:
            if n in cards:
                out.append(f"world/registry/numbering.yaml: {owner} lists {ech} {n} as absent, and {cards[n]} bears it: strike it off")
        if missing := [n for n in range(1, max(cards) + 1) if n not in cards and n not in absent]:
            out.append(f"{name}: {ech} numbers {', '.join(map(str, sorted(cards)))} have cards; nothing says what became of "
                       f"{', '.join(map(str, missing))} (a card for each, or absent: in world/registry/numbering.yaml)")
    return out


# the reasons a part of a force's strength is held apart that say in which force the people are (`in`)
NAMES_WHERE = ("double_counted", "under_command")


def _named(e: dict) -> list[str]:
    """The forces a force's strength_apart names (`in`: one, or a list)."""
    named = (e["force"].get("strength_apart") or {}).get("in")
    return [named] if isinstance(named, str) else list(named or [])


def strength_errors(world, entities: dict) -> list[str]:
    """The forces directly under a force are together no stronger than it, each counted without the people it says
    the total above leaves out (`strength_apart`, M317: counted in another force, on a roll of their own, reservists).

    - What is held apart is part of the force's strength: more than none, no more than the strength, and written
      only where there is a force above whose total it is left out of.
    - `double_counted` says in which force the people are counted (`in`: one force or several), and no other reason
      does. Each is a force of the same state and is neither the force itself nor in its line above or below. The
      people counted into a force are its own, beside the forces under it: so the forces named together (every set
      of them that shares a force is one pool) are strong enough for the forces under them, each less what it holds
      apart, and all that is counted into them.
    - `under_command` (M324) is a command's reason, and only a force whose type commands may give it (force_type's
      `commands`): a theatre or a unified command commands people who belong to the services it names in `in`. A
      service's people stand in its own formations or in those under a command, so each service named is strong
      enough for both together (the commands' formations by their branch), and the services together for their own
      formations and all the commands command. The two debts of counted_in_exceeds were settled so in M324, by
      lowering the commands' figures and saying where formations' people are counted twice.
    That the people of `separate_roll` and `reserve` are indeed on another roll is the author's word; no figure is
    read for it."""
    forces = _forces(entities)
    out, over = [], {}
    apart = lambda f: (f["force"].get("strength_apart") or {}).get("count", 0)  # noqa: E731
    strength = lambda fid: forces[fid]["force"]["strength"]  # noqa: E731

    def line(fid: str) -> set[str]:
        up = set()
        while (fid := forces[fid]["force"].get("parent")) in forces:
            up.add(fid)
        return up
    into: dict[str, list[str]] = {}  # a force → the forces that count people in it (double_counted)
    commanded: dict[str, list[str]] = {}  # a force → the commands whose people are its people (under_command)
    for fid, e in forces.items():
        if "strength_apart" in e["force"]:
            held = e["force"]["strength_apart"]
            n, at = held["count"], f"{fid} {e['names']['zh']}"
            if not 0 < n <= e["force"]["strength"]:
                out.append(f"{at}: strength_apart.count {n:,} is part of its strength ({e['force']['strength']:,}): more than none, no more than all")
            if not e["force"].get("parent"):
                out.append(f"{at}: strength_apart says how many of its people the force above does not count; it has no force above it")
            named = held.get("in")
            targets = [named] if isinstance(named, str) else list(named or [])
            if held["as"] == "under_command" and not (TYPE.get(e["subtype"]) or {}).get("commands"):
                out.append(f"{at}: strength_apart `as: under_command` is a command's reason, and its type {e['subtype']} is none "
                           f"(schema/enums.json force_type: the types that say `commands`): a formation's people counted elsewhere are double_counted")
            if (held["as"] in NAMES_WHERE) != bool(targets):
                out.append(f"{at}: strength_apart `as: {' | '.join(NAMES_WHERE)}` says in which force its people are counted (`in: mil_…`, or a list), and no other reason does")
            elif bad := [x for x in targets if x not in forces or x == fid or x in line(fid) or fid in line(x) or forces[x].get("state") != e.get("state")]:
                out.append(f"{at}: strength_apart.in {', '.join(bad)}: a force of the same state, and not this force or one above or below it "
                           f"(the people of a force under another are in its strength already)")
            elif len(set(targets)) != len(targets):
                out.append(f"{at}: strength_apart.in names a force twice")
            else:
                for x in targets:
                    (commanded if held["as"] == "under_command" else into).setdefault(x, []).append(fid)
        below = sum(strength(k) - apart(forces[k]) for k in e["force"]["children"])
        if below > e["force"]["strength"]:
            held = sum(apart(forces[k]) for k in e["force"]["children"])
            over[fid] = (f"{fid} {e['names']['zh']}: {e['force']['strength']:,} strong, and the {len(e['force']['children'])} forces under it "
                         f"are {below:,} together" + (f" ({held:,} more are held apart)" if held else "")
                         + ": raise its strength, lower theirs, or, where one's people are counted elsewhere, say so on that force (strength_apart: {count, as})")
    out += debt.settle("strength_below_exceeds", over)

    def pools(counted: dict[str, list[str]]) -> set[frozenset]:
        """The forces named together by one counting force are one pool, and pools that share a force are one."""
        pool_of: dict[str, set[str]] = {}
        for fid in sorted({f for fs in counted.values() for f in fs}):
            named = forces[fid]["force"]["strength_apart"]["in"]
            merged = set([named] if isinstance(named, str) else named)
            for x in list(merged):
                merged |= pool_of.get(x, set())
            for x in merged:
                pool_of[x] = merged
        return {frozenset(p) for p in pool_of.values()}
    short = {}
    # under_command (M324): a command's people are the services' it names, placed under its command. Every person of a
    # service stands in one formation, the service's own or one under a command, so the sums are whole: each service
    # is strong enough for its own formations and those of its branch directly under the commands (by their `branch`),
    # and the services together for their own formations and all that the commands command.
    for pool in pools(commanded):
        commands = sorted({f for x in pool for f in commanded.get(x, [])})
        own = {x: sum(strength(k) - apart(forces[k]) for k in forces[x]["force"]["children"]) + sum(apart(forces[f]) for f in into.get(x, []))
               for x in pool}
        have, counted = sum(strength(x) for x in pool), sum(apart(forces[f]) for f in commands)
        names = "、".join(forces[x]["names"]["zh"] for x in sorted(pool))
        said = f"strength_apart `as: under_command` of {', '.join(commands[:4])}{' …' if len(commands) > 4 else ''}"
        key = " ".join(sorted(pool))
        if sum(own.values()) + counted > have:
            short[key] = (f"{names}: {have:,} strong together; their own formations are {sum(own.values()):,} and {counted:,} of their people are said to be "
                          f"under commands ({said}): together more than they have. Lower the commands' figures (a service's people are in its own "
                          f"formations or under a command, not both)")
            continue
        for x in sorted(pool):
            branch = forces[x]["force"]["branch"]
            under = sum(strength(k) - apart(forces[k]) for f in commands if x in _named(forces[f]) for k in forces[f]["force"]["children"]
                        if forces[k]["force"]["branch"] == branch)
            if own[x] + under > strength(x):
                short[key] = (f"{forces[x]['names']['zh']}: {strength(x):,} strong; its own formations are {own[x]:,} and the formations of its branch "
                              f"({branch}) directly under the commands that name it {under:,} ({said}): together more than it has. Lower the "
                              f"commands' formations, or, where a formation's people are another's, say so on it (strength_apart)")
                break
    for pool in pools(into):
        counting = sorted({f for x in pool for f in into.get(x, [])})
        have = sum(strength(x) for x in pool)
        under = sum(strength(k) - apart(forces[k]) for x in pool for k in forces[x]["force"]["children"])
        counted = sum(apart(forces[f]) for f in counting)
        if under + counted > have:
            names = "、".join(forces[x]["names"]["zh"] for x in sorted(pool))
            short[" ".join(sorted(pool))] = (f"{names}: {have:,} strong together; the forces under them are {under:,} and {counted:,} more are counted in them "
                                             f"(strength_apart.in of {', '.join(counting[:4])}{' …' if len(counting) > 4 else ''}): the people counted in a force are its own, "
                                             f"beside the forces under it. Raise the strengths, lower the counts, or name the forces they are really counted in")
    return out + debt.settle("counted_in_exceeds", short)
