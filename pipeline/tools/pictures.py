"""The pictures' recipes (M316, atlas/pictures.py): what each was made from, and which are out of date.

    python pipeline/tools/pictures.py status                      # how many of each family have a recipe, are older than theirs, stale, missing
    python pipeline/tools/pictures.py stale [family]              # the stale ones: family, id, the inputs that changed
    python pipeline/tools/pictures.py accept <id> --because "…"   # a stale picture that is still right: say why
    python pipeline/tools/pictures.py seen <id> --by "…" --saw "…" # a picture just drawn: who looked at it, and what they saw (M327)

A stale picture is settled in one of two ways: draw it again (`make <id>` of its tool, which writes its recipe anew),
or, after looking at it and at what changed on the card, accept it: the recipe then holds the inputs as they are now,
and that they were looked at, by the reason given. Either way it is struck off world/registry/debt.yaml if it is listed there. Ids and the
names of inputs are all that is ever printed. Reads the last build (a person's roles, their force's uniform)."""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
import private_ids  # noqa: E402
from atlas import debt, pictures, seen  # noqa: E402
from atlas.world import World  # noqa: E402


def cards() -> dict:
    return json.loads((ROOT / "public" / "data" / "entities.json").read_text(encoding="utf-8"))


def status() -> None:
    world, ents = World(), cards()
    faults, stale = pictures.survey(world, ents)
    print(f"{'':10} {'pictures':>9} {'recipe':>8} {'before':>8} {'stale':>7} {'missing':>8}")
    for family in pictures.FAMILIES:
        recipes, there = pictures.read(family)[0], pictures.files(family)
        made = [r["made"] for r in recipes.values()]
        missing = pictures.described(family, world, ents)[0].keys() - there.keys()
        print(f"{family:10} {len(there):9} {made.count('recipe'):8} {made.count('before-recipes'):8} "
              f"{sum(f == family for f, _ in stale.values()):7} {len(missing):8}")
    print("before: drawn before recipes were kept (M316); missing: described, and not drawn")
    if faults:
        print("\n".join(faults))
        sys.exit(1)


def list_stale(family: str | None) -> None:
    for pid, (fam, names) in pictures.survey(World(), cards())[1].items():
        if family in (None, fam):
            print(fam, pid, ", ".join(names))


def accept(pid: str, because: str) -> None:
    if not because.strip():
        sys.exit("--because says why the picture is still right")
    faults, stale = pictures.survey(World(), cards())
    if mine := [f for f in faults if f.split(":")[0].split()[-1] == pid]:
        sys.exit("\n".join(mine))
    if pid not in stale:
        sys.exit(f"{pid}: no picture of this id is stale")
    family, names = stale[pid]
    recipes, _ = pictures.read(family)
    inputs = pictures.described(family, World(), cards())[0][pid]
    entry = recipes[pid]
    entry["fields"] = pictures.digests(inputs)
    entry["accepted"] = [*entry.get("accepted", []), {"fields": names, "because": because.strip(), "on": datetime.date.today().isoformat()}]
    pictures.write(family, recipes)
    print(f"{family} {pid}: accepted ({', '.join(names)})")
    if (key := pictures.case(pid, names)) in debt.listed("picture_stale"):
        print(f"strike \"{key}\" off picture_stale in world/registry/debt.yaml and lower its pin in debt-ceiling.yaml")


def seen_it(pid: str, by: str, saw: str) -> None:
    """Record that the picture of this id, as it stands, was looked at beside its card (atlas/seen.py)."""
    keys = [f"{family}/{pid}" for family in pictures.FAMILIES if pid in pictures.read(family)[0]]
    if not keys:
        sys.exit(f"{pid}: no picture of this id has a recipe")
    if pid in private_ids.listed():  # nothing of a private card is written into a committed file
        saw = "looked at beside its card (the card is private: nothing of it is written here)"
    for key in keys:
        try:
            seen.record(key, by, saw, datetime.date.today().isoformat())
        except ValueError as err:
            sys.exit(str(err))
        print(f"{key}: recorded as looked at")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("stale").add_argument("family", nargs="?", choices=list(pictures.FAMILIES))
    a = sub.add_parser("accept")
    a.add_argument("id")
    a.add_argument("--because", required=True)
    a = sub.add_parser("seen")
    a.add_argument("id")
    a.add_argument("--by", required=True, help="who looked")
    a.add_argument("--saw", required=True, help="what was looked for and found, in words")
    args = ap.parse_args()
    private_ids.filter_output()
    if args.cmd == "seen":
        seen_it(args.id, args.by, args.saw)
    elif args.cmd == "status":
        status()
    elif args.cmd == "stale":
        list_stale(args.family)
    else:
        accept(args.id, args.because)


if __name__ == "__main__":
    main()
