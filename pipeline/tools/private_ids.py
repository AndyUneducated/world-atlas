"""The people the tools leave out: a list of ids that is kept out of the repository.

A few people's cards are private to the owner. Tools that compare portraits, count names or print lines of cards
skip them, by a list of ids (one per line) that only the owner's machine has. It is read from the path in
$ATLAS_PRIVATE_IDS, else from scratch/m248/villa-ids.txt, which git ignores.

A tool that finds no list stops: going on would compare or print the very people it exists to leave out. On a clone
without the list, --no-private-list says that this is understood. Nothing here prints an id.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENV = "ATLAS_PRIVATE_IDS"
DEFAULT = ROOT / "scratch" / "m248" / "villa-ids.txt"
FLAG = "--no-private-list"
FLAG_HELP = "run without the list of people to leave out: everyone is compared, counted and printed"


def read(path: Path | None = None) -> set[str]:
    """The ids to leave out, from `path` if a tool was given one. Without a list the program ends, unless FLAG is
    on its command line (a tool with a parser declares it: add_argument(FLAG, action="store_true", help=FLAG_HELP))."""
    if FLAG in sys.argv[1:]:
        return set()
    path = path or Path(os.environ.get(ENV) or DEFAULT)
    ids = set(path.read_text(encoding="utf-8").split()) if path.is_file() else set()
    if not ids:
        sys.exit(f"no list of the people to leave out ({path} is missing or empty). It names the people whose cards are private,\n"
                 f"so that this tool does not compare or print them, and it is not in the repository. Give its path in ${ENV},\n"
                 f"or run with {FLAG} to go on without it.")
    return ids
