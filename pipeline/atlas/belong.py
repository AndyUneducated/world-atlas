"""Where every card belongs, and what the site's reading layer may take for granted (M312).

The site reads where a card belongs through one function each (src/lib/read/belong.ts: `lineage`, `stateOf`), so the
build writes it one way for every kind of card. How each kind belongs is data, `belongs` in the kind's definition
(schema/kinds/<kind>.json, M313), which the site's test reads too:

- `ancestors`: what the card lies under, nearest first, each step followed by that step's own ancestors (a place's
  city, then the city's province, then its state; a person's state, then what the state lies under). The modules
  that make the entities write it (region.py, politics.py, people.py, orders.py, military.py). A region files the
  routes and natural features that lie in no one city under its root; where that root is not itself the state that
  holds the land (an island of several states, or the claim of a government in exile), `settle` files each under the
  one state its shape lies in, or, when it crosses several, leaves it under the island and lists the states it
  crosses in `spans`. Nothing is left lying in a state that controls no land.
- `state`: the state or territory the card is, or is part of. The state-level bodies are every state (the countries
  of the registry and the states drawn on the map) and the territories of a registry country (China's territories,
  California). A card's state is the nearest of them on its way up:
    - a division, place, natural feature or route belongs where it lies: itself or the nearest of its ancestors;
    - a person, force, party, organisation or order belongs to the body its own record names (its definition's
      `belongs.by`): that body or the nearest state-level body above it. A minister of China has China, an official
      of a Chinese territory the territory, an order of a province the province's state.
  A card with no state-level body on its way up has no `state`: a bloc, a conflict, an order a union of states
  awards, a road or a range that crosses several states of an island (which has `spans` instead). That is no gap.

`contract_errors` is what the site's readers rely on. Both builds stop on any of them, --lint lists them, and
verify.py runs them again on the built data with `picture_errors`."""
from __future__ import annotations

import re
from pathlib import Path

from . import schema
from .people import RULES

LINK = re.compile(RULES["link"])
# how each kind belongs: `belongs` in its definition (schema/kinds/<kind>.json), which the site's test reads too
_BELONGS = {k: d["belongs"] for k, d in schema.load()["kinds"].items()}
LOCATED = tuple(k for k, b in _BELONGS.items() if b["how"] == "located")
STATELESS = tuple(k for k, b in _BELONGS.items() if b["how"] == "stateless")
ANCHORED: dict[str, str] = {k: b["by"] for k, b in _BELONGS.items() if b["how"] == "anchored"}
DECLARED = tuple(k for k in ANCHORED if _BELONGS[k].get("declared"))  # the record names a state or territory itself
STATED = tuple(k for k, b in _BELONGS.items() if b.get("stated"))  # every card of the kind has a state
# the layers that hold the shape of a route or natural feature a region files under its root, by the card's id
SHAPE_LAYERS = ("roads", "rail", "route-shared", "ridges", "rivers-named")
# A state holding less than this share of a shape's length does not hold it: the line only touches the border. Set
# from the data of 2026-12-30: of the 475 such cards, the shares that fall outside a card's main state are 0.002%
# (one road brushing a border), then 0.14%, 0.9%, 2.1% and up without a gap (a plateau's edge, rivers and roads that
# really enter the next state), so the cut lies in the one wide gap, between 0.002% and 0.14%. MARGIN: no share may
# lie within this factor of SLIVER (0.004%–0.1%), so that none is decided by the last digits of a platform's arithmetic.
SLIVER = 0.0002
MARGIN = 5


def anchor(e: dict) -> str | None:
    """The id of the body an anchored card's record names."""
    cur = e
    for key in ANCHORED[e["kind"]].split("."):
        cur = (cur or {}).get(key)
    return cur


def state_level(world) -> set[str]:
    """The ids of the state-level bodies: every state, and the territories of the registry's countries."""
    return set(world.states) | {did for did, d in world.divisions.items() if d.get("parent") in world.countries}


def landless(e: dict) -> bool:
    """A state that controls none of the land it claims (a government in exile): nothing lies in it."""
    return "area" in (e.get("uncontrolled") or [])


def state_of(e: dict, entities: dict, level: set[str]) -> str | None:
    """The state a card belongs to by the rule above, or None. Raises KeyError for a kind with no rule: a new kind
    of card has to say how it belongs (schema/kinds/<kind>.json `belongs`) before it is built."""
    kind = e.get("kind")
    if kind in STATELESS:
        return None
    if kind in LOCATED:
        chain = [] if e.get("spans") else [e["id"], *(e.get("ancestors") or [])]
    else:
        ANCHORED[kind]
        a = anchor(e)
        chain = [a, *((entities.get(a) or {}).get("ancestors") or [])] if a else []
    return next((a for a in chain if a in level), None)


def settle(world, entities: dict, layer) -> list[str]:
    """File each route and natural feature that lies in no one city, on an island of several states, under the state
    its shape lies in, or mark it as spanning several (`spans`, the states by their share of it, largest first).

    A region build files such a card under the region's root. Where the root is the state-level body that holds the
    land (a territory of China) that is the answer; where it is not (an island of states; the whole-island claim of
    a government in exile) the card's shape decides:
      - it lies in one state, and in no other beyond a sliver along the border: under that state;
      - it lies in several: under the island where the region is rooted on one, else under nothing, with `spans`.
    Worked out again from the shapes every time, by --text as by a full build, from the same files (`layer(name)`:
    a layer of public/data), so the answer does not depend on which build last ran.

    A share within MARGIN of SLIVER is refused: whether such a card crosses a border would turn on the last digits of
    a platform's arithmetic. Its line or the border has to be drawn clear of it. A shape that touches no state at all
    is refused too; a feature of the sea (a strait, a bay) is filed by its region under the district it borders and
    never comes here. Returns the problems."""
    import shapely  # noqa: PLC0415
    from shapely.geometry import shape  # noqa: PLC0415
    level = state_level(world)
    holds = lambda i: i in level and not landless(entities.get(i) or {})  # noqa: E731
    # the regions rooted on something that is not the state holding their land, and the states on each
    shared = {g["territory"]: {m for m in world.region_members(g) if holds(m)} for g in world.generators if not holds(g["territory"])}
    region_of = {s: root for root, states in shared.items() for s in states} | {root: root for root in shared}
    for e in entities.values():  # a card settled by an earlier run is taken back to its region's root first
        if e.get("kind") in ("route", "natural") and "spans" in e:
            root = region_of.get(e["spans"][0])
            e["ancestors"] = [root] if root else []
            del e["spans"]
    todo = {eid: e for eid, e in entities.items() if e.get("kind") in ("route", "natural") and eid not in shared
            and (e.get("ancestors") or [None])[0] in region_of}
    if not todo:
        return []
    shapes: dict[str, list] = {}
    for name in SHAPE_LAYERS:
        for f in layer(name):
            fid = (f.get("properties") or {}).get("id")
            if fid in todo and f.get("geometry"):
                shapes.setdefault(fid, []).append(shape(f["geometry"]))
    lands: dict[str, list] = {}
    for f in layer("divisions"):
        fid = (f.get("properties") or {}).get("id")
        if fid in region_of and fid not in shared and f.get("geometry"):
            lands.setdefault(fid, []).append(shape(f["geometry"]))
    lands = {k: shapely.union_all(v) for k, v in lands.items()}
    errors = []
    for eid, e in todo.items():
        root = region_of[e["ancestors"][0]]
        if eid not in shapes:
            if e["ancestors"][0] in shared:  # the region filed it under its root, and nothing says where it lies
                errors.append(f"{eid}: filed under its region's root, and no layer holds its shape to say which state it lies in")
            continue  # a street, under its state: it has no shape in these layers and is not the merge's to file
        geom = shapely.union_all(shapes[eid])
        measure = (lambda g: g.length) if geom.length else (lambda g: 0.0 if g.is_empty else 1.0)  # noqa: E731  a point counts whole
        held = {sid: measure(land.intersection(geom)) for sid, land in lands.items() if sid in shared[root] and land.intersects(geom)}
        on_land = sum(held.values())
        if not on_land:
            errors.append(f"{eid}: its shape lies in no state of its island (a line or feature wholly at sea is filed by its region, not here)")
            continue
        shares = sorted(((v / on_land, sid) for sid, v in held.items() if v), reverse=True)
        if near := [f"{sid} {share:.4%}" for share, sid in shares[1:] if SLIVER / MARGIN <= share <= SLIVER * MARGIN]:
            errors.append(f"{eid}: {', '.join(near)} of it lies across a border, too near the {SLIVER:.2%} that separates a sliver from a "
                          f"crossing to call on every machine alike; draw the line or the border clear of it")
        inside = [sid for share, sid in shares if share > SLIVER]
        if len(inside) == 1:
            e["ancestors"] = [inside[0], *(entities[inside[0]].get("ancestors") or [])]
        else:
            e["ancestors"] = [] if landless(entities.get(root) or {}) else [root]
            e["spans"] = inside
    return errors


def annotate(world, entities: dict) -> None:
    """Write `state` on every entity that has one (and take it off one that has none). A person's and a force's
    is the one their record names, left as written: `contract_errors` says so where that is no state-level body."""
    level = state_level(world)
    for e in entities.values():
        kind = e.get("kind")
        if kind in DECLARED or (kind not in LOCATED and kind not in ANCHORED and kind not in STATELESS):
            continue
        if st := state_of(e, entities, level):
            e["state"] = st
        else:
            e.pop("state", None)


def _tokens(o, out: set[str]) -> None:
    if isinstance(o, str):
        if "[[" in o:
            out.update(LINK.findall(o))
    elif isinstance(o, dict):
        for v in o.values():
            _tokens(v, out)
    elif isinstance(o, list):
        for v in o:
            _tokens(v, out)


def link_errors(entities: dict, skip: set[str] = frozenset()) -> list[str]:
    """Every [[id]] in any text of any card names a card that exists: the site writes a link as its target's name and
    has nothing to write for a target that is not there. `skip`: cards not built yet (--lint before a region's
    first build), whose generated neighbours (streets) have no entity until then."""
    bad = []
    for eid, e in entities.items():
        if eid in skip:
            continue
        found: set[str] = set()
        _tokens(e, found)
        bad += [f"{eid}: links [[{t}]], which is no card (link a card that exists, or name the thing in words)"
                for t in sorted(found) if t not in entities]
    return bad


def contract_errors(world, entities: dict, skip: set[str] = frozenset()) -> list[str]:
    """What the site's readers rely on: a rule for every kind; ancestors nearest first with no step missing and
    nothing lying in a state that holds no land; a place under the division it stands in; `state` exactly where the
    rule gives one, and always on the kinds that always have one; a body behind every anchor; a card behind every
    link. `skip`: cards not built yet (--lint), which have no place on the map to belong to."""
    level, bad = state_level(world), []
    for eid, e in entities.items():
        anc = e.get("ancestors") or []
        kind = e.get("kind")
        if kind not in LOCATED and kind not in ANCHORED and kind not in STATELESS:
            bad.append(f"{eid}: no rule says where a {kind!r} card belongs (schema/kinds/: `belongs`)")
            continue
        if missing := [a for a in anc if a not in entities]:
            bad.append(f"{eid}: ancestors name {missing[0]}, which is no card")
            continue
        if anc and (entities[anc[0]].get("ancestors") or []) != anc[1:]:
            bad.append(f"{eid}: ancestors are not nearest first ({anc[0]} is followed by {anc[1:]}, its own ancestors are "
                       f"{entities[anc[0]].get('ancestors') or []})")
        if kind in LOCATED and (nowhere := [a for a in anc if landless(entities[a])]):
            bad.append(f"{eid}: lies under {nowhere[0]}, a state that holds no land (belong.settle files it under the state that does)")
        if "spans" in e and (kind not in ("route", "natural") or len(e["spans"]) < 2 or any(a not in level or landless(entities.get(a) or {}) for a in e["spans"])):
            bad.append(f"{eid}: spans is for a route or natural feature that crosses two or more states that hold land; it has {e['spans']}")
        if kind == "route" and not anc and "spans" not in e and eid not in skip:
            bad.append(f"{eid}: a route that lies under nothing and spans nothing")
        if kind == "place" and not anc and eid not in skip:
            bad.append(f"{eid}: a place under no division")
        if kind in ANCHORED and anchor(e) not in entities:
            bad.append(f"{eid}: a {kind} names the body it belongs to ({ANCHORED[kind]}); {anchor(e)!r} is no card")
            continue
        want = state_of(e, entities, level)
        if e.get("state") != want:
            bad.append(f"{eid}: state is {e.get('state')}; the nearest state or territory on its way up is {want}")
        elif kind in STATED and not want and eid not in skip:
            bad.append(f"{eid}: a {kind} under no state or territory")
        # the line after a person's name (personPost): there for everyone who is seated or holds a post (M311)
        if kind == "person" and (e.get("roles") or (e.get("person") or {}).get("posts")) and not all((e.get("post") or {}).get(l) for l in ("zh", "en")):
            bad.append(f"{eid}: a person who is seated or holds a post, with no line after their name")
    return bad + link_errors(entities, skip)


def pictures_of(e: dict) -> dict[str, str]:
    """The pictures a card must have (its kind's `pictures`, and those a `when` rule asks of its type): field → how
    the picture is made."""
    d = schema.kind(e["kind"])
    out = dict(d.get("pictures") or {})
    for rule in d.get("when", []):
        if "if" in rule and all(e.get(k) in vs for k, vs in rule["if"].items()):
            out.update(rule.get("pictures") or {})
    return out


def picture_errors(entities: dict, public: Path) -> list[str]:
    """The pictures the site draws a card's mark from (`pictures` in the kind's definition): every person has a
    portrait and its thumbnail, every force an insignia, every order its medal, every company its logo, each a file
    the site ships. The site has nothing to draw in their place. Checked on a finished build (verify.py), not by
    --lint or by the build itself: a card is written, and built, before its picture is drawn."""
    bad = []
    for eid, e in entities.items():
        for key, how in pictures_of(e).items():
            if not e.get(key):
                bad.append(f"{eid}: a {e['kind']} ({e.get('subtype')}) with no {key} ({how})")
            elif not (public / e[key]).is_file():
                bad.append(f"{eid}: its {key}, {e[key]}, is not a file ({how})")
    return bad
