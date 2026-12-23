"""Checks of the sources that need no build: what a new region or state most often forgets, found in seconds
instead of at the end of a build (docs/adding-a-region.md). build.py --lint runs these and then the card checks
of the last steps of a build (forces, people, orders, insignia, conflicts)."""
from __future__ import annotations

from .world import ROOT, World, load_yaml, zone_of

UNBUILT: set[str] = set()  # build.py --lint: entities of the sources the last build does not have yet

# registries with one entry per state drawn on the map: file, the key its states sit under ("" = top level), and
# what a state left out of it silently gets
PER_STATE = (
    ("world/people/honours.yaml", "states", "no titles or honours rules for its people's cards"),
    ("world/people/looks.yaml", "", "portraits drawn with no dress, setting or look of its own"),
    ("world/names/profiles.yaml", "states", "no name profile: its people cannot be named"),
    ("world/registry/plates.yaml", "states", "no number plates"),
)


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
    mapped = sorted(i for i in world.states if i.startswith("div_"))
    for path, key, effect in PER_STATE:
        doc = load_yaml((ROOT / path).read_text(encoding="utf-8")) or {}
        have = doc.get(key) or {} if key else doc
        bad += [f"{sid} {world.entities[sid]['names']['zh']}: not in {path} ({effect})" for sid in mapped if sid not in have]
    return bad
