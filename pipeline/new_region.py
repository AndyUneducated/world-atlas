"""Start a new region: the skeleton files, named as the pipeline expects, with fresh ids and the codes worked out.

    python pipeline/new_region.py <region> --zh 岛名 --en "Island Name" --lonlat -120 30 [--like vedra] [--dry-run]

<region> is the short name every file of the region carries (lower case, e.g. `tavro`). The region is an island of
states rooted on the island itself (a natural feature), as Vedra is. Written:

    world/generator/<region>.yaml           the generator: frame, a placeholder landmass, the general settings of --like
    world/features/<region>-natural.yaml    the island's own card (the region's root)
    world/divisions/<region>.yaml           empty, with a commented state to copy
    world/climate.yaml                      a territories entry copied from --like, to adjust
    docs/regions/<region>-design.md         the design note to fill in before any data

Nothing existing is overwritten. What comes next, step by step: docs/adding-a-region.md.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

from atlas.world import ROOT, World, zone_of  # noqa: E402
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


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("region")
    ap.add_argument("--zh", required=True, help="the island's Chinese name")
    ap.add_argument("--en", required=True, help="the island's English name")
    ap.add_argument("--lonlat", nargs=2, type=float, required=True, metavar=("LON", "LAT"), help="the frame's centre")
    ap.add_argument("--like", default="vedra", help="the region whose general settings and climate to start from")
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
# Copy a state of world/divisions/vedra.yaml for every field a state card carries (codes, flag, traits, nation …);
# ids come from `python pipeline/new_id.py div N`. `python pipeline/build.py --lint` lists what is still missing.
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
