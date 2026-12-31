"""Which file a new person card or force goes into (M316; the rule: docs/engineering.md 「源文件按国家归档」).

    python pipeline/new_card.py person <state id>           # the file the state's next person card goes into
    python pipeline/new_card.py person <state id> 40        # the files its next forty go into, with how many in each
    python pipeline/new_card.py force <state id>            # likewise a force
    python pipeline/new_card.py person <state id> --stem republic-of-somewhere   # a state or territory new to the files

The records of a state are kept in world/people/cards/<stem>-<n>.yaml and world/military/<stem>-<n>.yaml, the stem from
world/registry/files.yaml. New records go into the file with the highest number, and into the next number when that one
is full; such a file is created here, with its header and no record yet. Records on file never move. A state that has
no stem yet is given one with --stem, which writes it into the registry. Ids: python pipeline/new_id.py.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from atlas import filing  # noqa: E402
from atlas.world import ROOT, World  # noqa: E402

RULES = {"person": "docs/people-research.md", "force": "docs/military.md"}
WHAT = {"person": "Person cards", "force": "Armed forces"}


def stemmed(world: World, state: str, stem: str | None) -> None:
    """See that the state has a file stem: the one it has, or `stem`, written into the registry. Exits when it cannot."""
    if (world.entities.get(state) or {}).get("subtype") not in ("country", "dependency"):
        sys.exit(f"{state} is not a state or territory (a division of subtype country or dependency)")
    have = world.file_stems.get(state)
    if have is None and stem is None:
        sys.exit(f"{state} has no file stem in world/{filing.REGISTRY}: give one with --stem (its English name in small letters and hyphens)")
    if have is None:
        try:
            filing.register(world.root, state, stem)
        except ValueError as e:
            sys.exit(str(e))
        world.file_stems[state] = stem
        print(f"world/{filing.REGISTRY}: {state}: {stem}")
    elif stem not in (None, have):
        sys.exit(f"{state} has the file stem {have}; a stem stays as it is")


def header(world: World, kind: str, state: str) -> str:
    names = world.entities[state]["names"]
    return f"# {WHAT[kind]} of {names['en']} ({names['zh']}, {state}). Rules: {RULES[kind]}.\n{filing.FOLDERS[kind].key}:\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=list(filing.FOLDERS))
    ap.add_argument("state", help="the id of the record's `state`")
    ap.add_argument("count", nargs="?", type=int, default=1, help="how many records are to be written (default 1)")
    ap.add_argument("--stem", help="the file stem of a state or territory that has none yet")
    args = ap.parse_args()
    if args.count < 1:
        ap.error("count is 1 or more")
    world = World()
    stemmed(world, args.state, args.stem)
    for path, n in filing.places(world, args.kind, args.state, args.count):
        if new := not path.exists():
            path.write_text(header(world, args.kind, args.state), encoding="utf-8")
        print(f"{path.relative_to(ROOT)}: {n}{' (created)' if new else ''}")
    if args.kind == "person":  # M318: a career is a list of records; a card written now is typed
        print("career: one line an entry, {when, kind, step, line, tier, abroad, body, rank, zh, en}: kind on every entry (born first), line on a post, "
              "tier in the forces, security, government and justice, step on every post after the first, body on the entry that answers a row of "
              "posts. Rules: docs/people-research.md 第六节「履历」; check: python pipeline/tools/people.py careers <file>")
    if args.kind == "force":  # M316: a force states its place in its state's order of precedence; the next free ones
        taken = [f["precedence"] for f in world.forces if f.get("state") == args.state]
        first = max(taken, default=0) + 1
        print(f"precedence: {first}" + (f" to {first + args.count - 1}" if args.count > 1 else "")
              + " (after the state's others; to stand earlier, renumber: the numbers only order the lists)")


if __name__ == "__main__":
    main()
