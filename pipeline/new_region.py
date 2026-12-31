"""Start a new region: the skeleton files, named as the pipeline expects, with fresh ids and the codes worked out.

    python pipeline/new_region.py <region> --zh 岛名 --en "Island Name" --lonlat -120 30 --like <region> [--dry-run]

<region> is the short name every file of the region carries (lower case, e.g. `tavro`). The region is an island of
states rooted on the island itself (a natural feature), as Vedra is. Written:

    world/generator/<region>.yaml           the generator: frame, a placeholder landmass, the general settings of --like
    world/features/<region>-natural.yaml    the island's own card (the region's root)
    world/divisions/<region>.yaml           empty, with a commented state to copy
    world/climate.yaml                      a territories entry copied from --like, to adjust
    docs/regions/<region>-design.md         the design note to fill in before any data

Nothing existing is overwritten. What comes next, step by step: docs/adding-a-region.md.

Once a state of the region is written, the skeleton of its armed forces, in the shape the build holds forces to
(M314: what a force is is written as fields, never read from its name):

    python pipeline/new_region.py forces <state id> --stem republic-of-somewhere --zh 某国国防军 --en "Defence Force of Somewhere" --strength 12000 [--dry-run]

gives the state its file stem (world/registry/files.yaml, M316; leave --stem out if it has one) and writes
world/military/<stem>-1.yaml: the armed forces as a whole (level 0), one service under it that states its
`branch`, and one numbered brigade under that with its `arms` and its `number`, each with a fresh id. The armed forces get the
strength given, `regular: true`, and a rank ladder graded up to the highest grade their state's band allows (M324: the
state's record must already say `nation.regime`; world/registry/rank-bands.yaml). Every text is
TODO; `build.py --check` holds the records' form and `build.py --lint` (on a build that has the state) lists what the
forces as cards still lack (docs/military.md).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

from atlas import filing, schema  # noqa: E402
from atlas.world import ROOT, World, zone_of  # noqa: E402
from new_card import stemmed  # noqa: E402
from new_id import mint, taken_ids  # noqa: E402

GENERAL = ("hydrology", "coast", "relief", "landcover")  # settings a new region starts from --like's
PLACED = {"hydrology": ("lakes", "named_rivers"), "landcover": ("dry_zones", "wet_zones")}  # but not what --like placed


def landmass_code(world: World, zone: str) -> str:
    """The next free landmass letter in a zone (docs/codes.md): N05A, N05B …"""
    used = {str(g.get("ref_owner")) for g in world.generators}
    return next(zone + c for c in "ABCDEFGHJKLMNPQRSTUVWXYZ" if zone + c not in used)


def generator(region: str, zh: str, en: str, root: str, owner: str, lon: float, lat: float, like: dict, seed: int) -> str:
    frame = like["frame"]
    w, h = frame["size_km"]
    general = {k: {a: b for a, b in like[k].items() if a not in PLACED.get(k, ())} for k in GENERAL if k in like}
    return f"""# Procedural generator parameters for {en} ({zh}). Design: docs/regions/{region}-design.md.
# The root is the island itself (a natural feature): no one state holds it. Each state is laid out with its cities
# as the last level. Positions and lengths are in design km in a local equal-area frame, from its south-west
# corner; frame.scale converts them to real km. Started by pipeline/new_region.py from {like['_region']}'s settings.
territory: {root}
called:  # what card text calls this region where it states the scope of a record ({{{{record:…@region}}}}, docs/schema.md)
  word: {{ zh: 全岛, en: on the island }}
  name: {{ zh: {zh}, en: on {en} }}
  its: {{ zh: 全岛, en: "island's" }}
  also:  # other words for it, each with the form a token writes in its place; typed before a record's name they are refused
    zh: {{ 岛上: word, 本岛: word }}
ref_owner: {owner}  # the landmass (docs/codes.md): feeder roads {owner}-X1 …
states: []   # TODO the states (subtype country) or first-level units (dependency) of world/divisions/{region}.yaml

seed: {seed}
frame:
  origin_lonlat: [{lon}, {lat}]   # the frame's centre
  size_km: [{w}, {h}]             # design km
  scale: {frame.get('scale', 1)}
  resolution_km: {frame.get('resolution_km', 0.5)}

land:
  # TODO the coast: outlines (a path of design-km points, weight, soft_km) and/or Gaussian lobes
  # [cx, cy, rx, ry, rotation_deg, weight]. This placeholder is one oval in the middle of the frame.
  lobes:
    - [{w / 2:.0f}, {h / 2:.0f}, {w / 5:.0f}, {h / 7:.0f}, -30, 1]
  coast_noise: {{ amplitude: 0.12, scale_km: 36, octaves: 6, detail_amplitude: 0.06, detail_scale_km: 5 }}

terrain:
  max_elevation_m: 2500
  ridges: []   # TODO {{ feature: nat_…, path: [[x, y], …], height_m: …, width_km: … }} for each named range
  plains: []

# From here to `streets`: {like['_region']}'s settings, to adjust to this island's latitude and climate.
{yaml.safe_dump(general, allow_unicode=True, sort_keys=False, default_flow_style=False).rstrip()}

streets:
  core_people_per_km2: {like.get('streets', {}).get('core_people_per_km2', 9000)}
  # TODO only: [city ids whose streets are drawn]; nation_naming: how each state names its streets

layout:
  cities: {{}}      # TODO state or unit id: [x, y] (design km), the anchor its cities are laid out round
  districts: {{}}   # TODO city id: [dx, dy], from its unit's anchor, in units of 0.42 √(unit area) / scale
"""


# the usual officers' ladder, lowest first: the rungs below general, and each general officers' rung by its grade
# (schema/enums.json general_grade). A state that calls a rung otherwise renames it; the grade stays what the rung is.
LADDER_BELOW = (("少尉", "Second Lieutenant"), ("中尉", "Lieutenant"), ("上尉", "Captain"), ("少校", "Major"), ("中校", "Lieutenant Colonel"), ("上校", "Colonel"))
LADDER_GENERALS = {"brigadier": ("准将", "Brigadier General"), "major_general": ("少将", "Major General"), "lieutenant_general": ("中将", "Lieutenant General"),
                   "general": ("上将", "General"), "army_general": ("大将", "Army General"), "marshal": ("元帅", "Marshal"),
                   "grand_marshal": ("大元帅", "Grand Marshal")}


def ladder_skeleton(world: World, state: str, strength: int) -> str:
    """The `ranks:` block a new state's armed forces are born with (M324): the usual ladder up to the highest grade
    the band of its regime and regular strength allows, each rung of general officers graded. A state that calls
    its ranks otherwise renames the rungs and keeps the grades: a title of its own is graded by what it stands for."""
    from atlas import ranks  # noqa: PLC0415
    regime = ranks.stated(world, state)[0]
    if regime not in schema.values("regime"):
        sys.exit(f"{state} does not yet say what family its regime is of: write nation.regime ({' | '.join(schema.values('regime'))}) on its "
                 f"record first (docs/military.md「将官和兵力」)")
    band = ranks.band(regime, strength)
    order = ranks.grades()
    upto = order[:order.index(band["top"]) + 1] if band["top"] else []
    lo, hi = band["generals"]
    say = lambda g: g or "below general"  # noqa: E731
    head = (f"    # its band (world/registry/rank-bands.yaml: regime {regime}, {strength:,} regular troops): its highest rank is of a grade from "
            f"{say(band['floor'])} to {say(band['top'])},\n    # and it has {lo}–{hi} general officers among its people ({band['ratio'][0]}–{band['ratio'][1]} "
            f"per thousand). build.py --check holds both, so its\n    # general officers need their cards before it passes; the strength is "
            f"nation.military.active, the sum of its forces that say regular: true\n")
    rungs = [f"      - {{zh: {zh}, en: {en}}}\n" for zh, en in LADDER_BELOW]
    rungs += [f"      - {{zh: {LADDER_GENERALS[g][0]}, en: {LADDER_GENERALS[g][1]}, grade: {g}}}\n" for g in upto]
    why = "" if upto else "    ranks_ungraded: below_general   # its ladder has no rung that stands for a general officer's grade, and says so\n"
    return head + why + "    ranks:                     # lowest first; a rung that stands for a general officer's grade states it, whatever it is called\n" + "".join(rungs)


def forces_skeleton(state: str, zh: str, en: str, ids: list[str], strength: int, ladder: str) -> str:
    """A state's first three forces, in the shape of M314: the type says what it can (the armed forces as a whole are
    joint and a command), a service states its branch, a formation its arms and its own number. M324: the armed
    forces state their strength and bear a rank ladder that is within the state's band (ladder_skeleton)."""
    top, service, brigade = ids
    person = "{title: {zh: TODO, en: TODO}, name: {zh: TODO, en: TODO}}"
    common = f"""    founded: "TODO"            # YYYY or 'YYYY.MM'
    hq_in: {state}             # or hq: the base (a place)
    strength: 0                # TODO; the forces under a force are together no stronger than it. People of a lower force whom the
                               # total above does not count: strength_apart: {{count: N, as: separate_roll | reserve}} on that force, or
                               # {{count: N, as: double_counted, in: <the force or [forces] they are counted in>}}; a command whose
                               # people are the services': {{count: N, as: under_command, in: [the services]}} (docs/military.md)
    commander: {person}
    offices: []
    motto: {{zh: TODO, en: TODO}}
    equipment: {{zh: TODO, en: TODO}}
    notes: {{zh: TODO, en: TODO}}
"""
    todo = "    strength: 0                # TODO; the"
    if todo not in common:
        raise SystemExit("new_region.py: the template's strength line is not where forces_skeleton expects it")
    top_common = common.replace(todo, f"    strength: {strength}{' ' * max(1, 17 - len(str(strength)))}# the")
    return f"""# Armed forces of {state} ({en}). Rules: docs/military.md. What a force is is written as fields: `branch` (its service:
# stated, or its type's, or that of the service above it), `arms` (its own kinds of troops), `echelon` (where its
# type is not one), `number` (its own; the name must say the same) and `union` (a union's joint force, on the top
# force); and `precedence`, its place among the state's forces. `python pipeline/build.py --check` holds the records'
# form, and `--lint` (once the state's region has been built) the forces as cards; ids: `python pipeline/new_id.py mil N`.
forces:
  - id: {top}
    precedence: 1              # its place among the state's forces (M316): lists of forces are in this order; each its own number
    state: {state}
    type: armed_forces         # its type says it: branch joint, arm command. Its name is the one the state's card lists
    regular: true              # its people are counted in the state's regular strength (nation.military.active is the sum of the top-level
                               # forces that say true); false for a militia, a reserve, part-time volunteers, or a force counted apart
    names: {{zh: {zh}, en: {en}}}
{ladder}{top_common}
  - id: {service}
    precedence: 2
    state: {state}
    parent: {top}
    type: service
    branch: army               # a service always states its branch (schema/enums.json force_branch)
    names: {{zh: {zh}陆军, en: "{en} Army"}}
{common}
  - id: {brigade}
    precedence: 3              # the next free one: python pipeline/new_card.py force <state>
    state: {state}
    parent: {service}
    type: brigade              # its type is its echelon; its branch is its service's
    arms: [infantry]           # what kind of troops it is itself (schema/enums.json force_arm): never inherited
    number: 1                  # its own number, as its name says it
    names: {{zh: 第 1 步兵旅, en: 1st Infantry Brigade}}
{common}"""


def scaffold_forces(argv: list[str]) -> None:
    ap = argparse.ArgumentParser(prog="new_region.py forces", description="The skeleton of a state's armed forces (M314 shape).")
    ap.add_argument("state", help="the state's id (a division of subtype country)")
    ap.add_argument("--stem", help="the state's file stem, if world/registry/files.yaml has none yet: its English name in small letters and hyphens")
    ap.add_argument("--zh", required=True, help="the armed forces' name in zh, as the state's card lists it")
    ap.add_argument("--en", required=True)
    ap.add_argument("--strength", required=True, type=int, help="how many people the armed forces have (the state's regular strength): the rank ladder is written for the band this puts the state in")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    world = World()
    if (world.states.get(args.state) or {}).get("subtype") != "country":
        sys.exit(f"{args.state} is not a state (a division of subtype country)")
    if any(f.get("state") == args.state for f in world.forces):
        sys.exit(f"{args.state} has forces already; python pipeline/new_card.py force {args.state} says which file a further one goes into")
    if args.dry_run and args.state not in world.file_stems and args.stem:
        world.file_stems[args.state] = args.stem  # shown, not registered
    stemmed(world, args.state, args.stem)
    ((out, _),) = filing.places(world, "force", args.state, 3)
    taken = taken_ids(world)
    if args.strength < 1:
        sys.exit("--strength is how many people the armed forces have, a whole number above 0")
    body = forces_skeleton(args.state, args.zh, args.en, [mint("mil", taken) for _ in range(3)], args.strength, ladder_skeleton(world, args.state, args.strength))
    if args.dry_run:
        print(f"would write {out.relative_to(ROOT)}\n{body}")
    else:
        out.write_text(body, encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)}; next: docs/military.md, then python pipeline/build.py --check and, on a build that has the state, --lint")


def main():
    if sys.argv[1:2] == ["forces"]:
        return scaffold_forces(sys.argv[2:])
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("region")
    ap.add_argument("--zh", required=True, help="the island's name in zh")
    ap.add_argument("--en", required=True, help="the island's English name")
    ap.add_argument("--lonlat", nargs=2, type=float, required=True, metavar=("LON", "LAT"), help="the frame's centre")
    ap.add_argument("--like", required=True, help="the region whose general settings and climate to start from (a generator's name)")
    ap.add_argument("--dry-run", action="store_true", help="print what would be written")
    args = ap.parse_args()
    world = World()
    names = [g["_region"] for g in world.generators]
    region, (lon, lat) = args.region, args.lonlat
    if not re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)?", region):
        sys.exit("region: lower-case letters and digits, at most one hyphen (e.g. tavro, cn-xx)")
    if clash := [n for n in names if n == region or n.startswith(region + "-") or region.startswith(n + "-")]:
        sys.exit(f"region {region} clashes with {clash[0]}: files are gathered by the prefix '<region>-'")
    if args.like not in names:
        sys.exit(f"--like: no region {args.like} (have {', '.join(names)})")
    like = next(g for g in world.generators if g["_region"] == args.like)
    root = mint("nat", taken_ids(world))
    owner = landmass_code(world, zone_of(lon, lat))
    seed = max(int(g.get("seed", 0)) for g in world.generators) + 1
    files = {
        f"world/generator/{region}.yaml": generator(region, args.zh, args.en, root, owner, lon, lat, like, seed),
        f"world/features/{region}-natural.yaml": f"""# Natural features of {args.en} ({args.zh}). The first is the island itself, the region's root: no one state holds
# it (world/generator/{region}.yaml). Geometry comes from the generator; rivers, peaks, capes and bays are added here
# with `detect:` after the first build (see .cache/candidates-{root}.json and docs/adding-a-region.md).
# A card's text does not type what the build measures: write {{{{stats.area_km2_mapped~100}}}}, {{{{stats.elevation_m}}}},
# {{{{stats.length_km~10}}}} and, for a record the card declares (records:), {{{{record:largest_island@region}}}} (docs/schema.md).
features:
  - id: {root}
    subtype: island
    status: generated
    names: {{zh: {args.zh}, en: {args.en}}}
    notes:
      zh: "TODO {args.zh}的概况。"
      en: "TODO An overview of {args.en}."
""",
        f"world/divisions/{region}.yaml": f"""# Administrative divisions of {args.en} ({args.zh}). Design: docs/regions/{region}-design.md.
# A state is `subtype: country` with no parent; its cities are `subtype: locality` with `parent: <state id>`.
# Copy a state of world/divisions/{args.like}.yaml for every field a state card carries (codes, flag, traits, nation …);
# ids come from `python pipeline/new_id.py div N`. `python pipeline/build.py --check` lists what is still missing
# (it needs no build; `--lint`, which checks the cards, needs the region built once: docs/adding-a-region.md).
#
# What a state does differently is written on its own record, never in code (M315; docs/schema.md 「国家和地区的特性」;
# `python pipeline/build.py --check` names the state and the trait when one is missing):
#   road_system: trunk            every state: what it calls the classes of its roads (schema/enums.json road_system)
#   street_names: {{people: <language>, words: <language>}}
#                                 a state the generator's streets.nation_naming names: whose names its streets bear
#   traits: {{…, military_power: false}}  every state: true for a military power (its level-2 forces are filled in
#                                 from 1,000 strong), false for the rest; leaving it out is refused
#   nation: {{regime: electoral, …}}       every state that has forces or people's cards: the family of its regime (schema/enums.json
#                                 regime). Its general officers are held to the band of that regime and of its regular strength
#                                 (world/registry/rank-bands.yaml), whatever its ranks are called; its people's careers to the
#                                 shares of that family (world/people/careers.yaml, M318: how many cross departments, go
#                                 abroad, lose an election, are investigated and return). A territory that is a state-level
#                                 body has no nation block and writes `regime:` on its own record
#   founded: 2017                 every state-level body: the year the present state was founded (M318). No post and no
#                                 career entry held in it starts earlier; a party says its own `founded` (world/politics.yaml)
#   a state whose people were driven from their homes by a war on its soil is added to `conditions.war_torn.states` of
#                                 world/people/careers.yaml (it must be on a side of a conflict card): more of them have been in exile
#   nation: {{military: {{active: N, …}}}}  the sum of its top-level forces that say regular: true (the check holds the two together)
#   nation: {{military: {{rank_inflation: {{zh, en}}}}}}  only a state whose ranks are inflated on purpose: the sentence its card shows;
#                                 it must then be above its band. Its card does not list a force's branches: the build
#                                 writes them from the force cards (M324)
#   unit_type: province           every first-level unit of a state (schema/enums.json unit_type): its kind names its
#                                 card, its capital and its emblems
# A state's names (M323; `--check` holds them, atlas/traits.py name_errors):
#   names: {{zh, en}}             the full name says the same in both: a word for what kind of body it is or what it
#                                 says of itself (共和国 / Republic, 国家 / National, 联合会 / Federation …) that stands in
#                                 one stands in the other. A word of that kind the table lacks is added to it
#                                 (schema/card.json generic_name_words.terms). A land's name that holds such a word
#                                 (an island called …岛) is read whole when it is the short name, so write one
#   short_names: {{zh, en}}       a shorter form of the full name, made of it: the zh one of its characters in their
#                                 order, the en one of its words. An epithet the full name lacks is not a short name
# and one entry for each state in world/registry/files.yaml (the stem its people's and forces' files are named by:
# `python pipeline/new_card.py` and `new_region.py forces` write it), world/people/honours.yaml (pomp, cult), world/people/looks.yaml,
# world/names/profiles.yaml (langs), world/registry/plates.yaml and world/registry/flag-system.yaml. A language the
# region brings has a row in world/names/languages.yaml that states every key (null where it has no such word).
# No code names the region or a state of it: what is its own goes on these records (pipeline/atlas/codecheck.py).
divisions: []
""",
        f"docs/regions/{region}-design.md": f"""# {args.zh}（{args.en}）设计稿

> 状态：草稿。定稿并经用户同意后再写数据。流程见 [adding-a-region.md](../adding-a-region.md)。

## 位置与大小

- 根：岛屿自然地物 `{root}`，陆块码 `{owner}`，框架中心 {lon}°, {lat}°。
- 面积、形状、与其他地区的距离：TODO

## 国家

| 国家 | 政体 | 人口 | 面积 | 语言 | 一句话 |
|---|---|---|---|---|---|
| TODO | | | | | |

## 地形与气候

TODO

## 语言与命名

TODO（新语言要先登记，见 adding-a-region.md 第 2 步）

## 冲突与关系

TODO
""",
    }
    climate = ROOT / "world" / "climate.yaml"
    terr = (world.climate.get("territories") or {}).get(like["territory"]) or {}
    entry = f"  {root}:  # {args.en}: TODO copied from {args.like}, adjust to its latitude, winds and sea\n" + "".join(
        f"    {k}: {yaml.safe_dump(v, default_flow_style=True).strip().removesuffix('...').strip()}\n" for k, v in terr.items())
    text = climate.read_text(encoding="utf-8")
    lines = text.split("\n")
    at = lines.index("profiles:")  # the territories block ends above profiles and the comment that introduces it
    while lines[at - 1].startswith("#"):
        at -= 1
    while not lines[at - 1].strip():
        at -= 1
    if existing := [p for p in files if (ROOT / p).exists()]:
        sys.exit(f"already there, nothing written: {', '.join(existing)}")
    for path, body in files.items():
        print(f"{'would write' if args.dry_run else 'wrote'} {path}")
        if args.dry_run:
            print("    " + body.replace("\n", "\n    ").rstrip())
        else:
            (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
            (ROOT / path).write_text(body, encoding="utf-8")
    print(f"{'would add' if args.dry_run else 'added'} to world/climate.yaml:\n{entry}")
    if not args.dry_run:
        climate.write_text("\n".join(lines[:at]) + "\n" + entry + "\n".join(lines[at:]), encoding="utf-8")
    print(f"root {root}, landmass {owner}, seed {seed}. Next: docs/adding-a-region.md (step 1, the design note).")


if __name__ == "__main__":
    main()
