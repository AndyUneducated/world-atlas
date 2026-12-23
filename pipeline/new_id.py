"""Mint ids that are not in use, for any kind of card.

    python pipeline/new_id.py rte        # one id
    python pipeline/new_id.py poi 5      # five ids
    python pipeline/new_id.py per 40     # people, forces (mil), conflicts (cfl), parties (pty) … likewise

Prefixes: div nat rte poi bld (the map), pty org (politics), per (people), mil (forces), ord (orders), cfl (conflicts).
"""
from __future__ import annotations

import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from atlas.world import B32, ID_PATTERN, World  # noqa: E402


def mint(prefix: str, taken: set[str]) -> str:
    while True:
        eid = f"{prefix}_" + "".join(secrets.choice(B32) for _ in range(6))
        if eid not in taken:
            taken.add(eid)
            return eid


def taken_ids(world: World) -> set[str]:
    """Every id the sources use: the map's entities, parties and organisations, and the registered people, forces,
    orders and conflicts, which are not map entities until a build makes their cards."""
    from atlas import conflicts  # noqa: PLC0415
    cards = [*world.people, *world.person_cards, *world.forces, *world.orders, *conflicts.load()]
    return set(world.entities) | {c["id"] for c in cards if c.get("id")}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    prefix, count = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1
    if not (ID_PATTERN.match(f"{prefix}_000000") or prefix == "ord"):
        sys.exit(f"unknown prefix '{prefix}'")
    taken = taken_ids(World())
    for _ in range(count):
        print(mint(prefix, taken))


if __name__ == "__main__":
    main()
