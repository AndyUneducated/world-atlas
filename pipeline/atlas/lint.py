"""Checks of the sources that need no build: what a new region or state most often forgets, found in seconds
instead of at the end of a build (docs/adding-a-region.md). build.py --lint runs these and then the card checks
of the last steps of a build (forces, people, orders, insignia, conflicts)."""
from __future__ import annotations

from .world import ROOT, World, zone_of


def source_errors(world: World) -> list[str]:
    bad = []
    names = sorted(g["_region"] for g in world.generators)
    # features are gathered by file prefix (world/features/<region>-*.yaml), so one region's name must not open another's
    bad += [f"region {b}: its name starts with region {a}'s, so {a} would take its world/features/{b}-*.yaml"
            for a in names for b in names if a != b and b.startswith(a + "-")]
    territories = (world.climate or {}).get("territories") or {}
    for g in world.generators:
        region, tid = g["_region"], g["territory"]
        units = [d for d in world.region_members(g) if d != tid and d in world.divisions]
        if not units:
            bad.append(f"region {region}: no state or city yet (states: in world/generator/{region}.yaml, their cards in "
                       f"world/divisions/{region}.yaml): it cannot be built")
        if tid not in territories:
            bad.append(f"region {region}: world/climate.yaml has no territories entry for {tid}, so none of its districts gets a climate")
        if not list((ROOT / "world" / "features").glob(f"{region}-*.yaml")):
            bad.append(f"region {region}: no world/features/{region}-*.yaml (its rivers, peaks and coast are named there)")
        if owner := g.get("ref_owner"):
            zone = zone_of(*g["frame"]["origin_lonlat"])
            if not str(owner).startswith(zone):
                bad.append(f"region {region}: ref_owner {owner} does not start with {zone}, the zone its frame is centred in (docs/codes.md)")
        elif g.get("states"):
            bad.append(f"region {region}: an island of states needs ref_owner, its landmass code (docs/codes.md)")
    return bad  # the registries with an entry per state are held by atlas/traits.py, in --check (M315)


STREETS = ("arterial", "collector")  # the classes of network (schema/enums.json network, `class`) that are a city's streets


def street_link_errors(world: World, cards: dict) -> list[str]:
    """M317: a division's text links a city street only where the street runs. A street's card says where that is:
    `via`, the city (or the districts) it runs through, and its ancestors, the divisions it lies inside. A link is
    held where the linking division is one the street runs through or lies inside (the city itself, its state, its
    province: a street of theirs), or is a district of a city the street runs through (its parent is in `via`).
    A city that links a street of another city of the same state is refused, as a district is: being under the same
    state is not having the street. (A street is known by a number made of its city and its name, so a link written
    for 'the street of that name here' can come to point at a street of the same name in another town when streets
    are regenerated; 17 districts' notes did.)
    The named limit: a street's card names its city, not the districts of the city it passes through, so a
    district's link to a street elsewhere in its own city is not seen; whether the street crosses this district
    is geometry, which differs by a hair between machines. Links from cards that are not divisions are not held."""
    import re  # noqa: PLC0415
    from . import figures, schema  # noqa: PLC0415
    street = {n for n, row in schema.names("network").items() if row.get("class") in STREETS}
    link = re.compile(r"\[\[(rte_[0-9a-z]{6})\]\]")
    out = []
    for did, rec in world.divisions.items():
        if did not in cards:
            continue
        seen = set()
        for box, key, at, _lang in figures.texts(rec):
            for sid in link.findall(box[key]):
                s = cards.get(sid) or {}
                via = s.get("via") or []
                if s.get("network") in street and sid not in seen and not (did in via or did in (s.get("ancestors") or []) or rec.get("parent") in via):
                    seen.add(sid)
                    towns = "、".join(cards[v]["names"]["zh"] for v in via if v in cards)
                    out.append(f"{did} {rec['names']['zh']} {at}: links {sid} {s['names']['zh']}, a street of {towns}, which does not run in this division or in the city it is a "
                               f"district of: link a street that runs here, or name the street without a link")
    return out
