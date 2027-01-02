"""The people the tools leave out: a list of ids that is kept out of the repository.

A few people's cards are private to the owner. Tools that compare portraits, count names or print lines of cards
skip them, by a list of ids (one per line) that only the owner's machine has. It is read from the path in
$ATLAS_PRIVATE_IDS, else from scratch/m248/villa-ids.txt, which git ignores.

A tool that finds no list stops: going on would compare or print the very people it exists to leave out. On a clone
without the list, --no-private-list says that this is understood. Nothing here prints an id.

The build and the checks (pipeline/build.py, pipeline/verify.py) print findings, and a finding names the card it is
about: `filter_output()` leaves out every line of their output that names a listed id and says how many it left out
(M326; until then their output was piped through `grep -v -F -f` by convention, and a finding about a listed person
vanished while the count above it stayed). Where there is no list (CI, a clone) they print everything, as before.

    some command | python pipeline/tools/private_ids.py     # the same filter for any other output (scripts/gate.sh)
"""
from __future__ import annotations

import atexit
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


def listed() -> set[str]:
    """The ids to leave out where the list is there, and none where it is not: for output that is filtered when it
    can be (`filter_output`), by programs that must run on a clone as well."""
    path = Path(os.environ.get(ENV) or DEFAULT)
    return set(path.read_text(encoding="utf-8").split()) if path.is_file() else set()


class _Filtered:
    """A text stream that passes on whole lines, but for those that name a listed id: those it counts."""

    def __init__(self, stream, ids: set[str], count: list[int]):
        self._stream, self._ids, self._count, self._rest = stream, ids, count, ""

    def write(self, text: str) -> int:
        *lines, self._rest = (self._rest + text).split("\n")
        for line in lines:
            if any(i in line for i in self._ids):
                self._count[0] += 1
            else:
                self._stream.write(line + "\n")
        return len(text)

    def flush(self) -> None:
        self._stream.flush()

    def close_line(self) -> None:
        """The last line, if it did not end."""
        rest, self._rest = self._rest, ""
        if rest:
            self.write(rest + "\n")

    def __getattr__(self, name):
        return getattr(self._stream, name)


def withheld_line(n: int) -> str:
    return f"{n} finding{'s' if n != 1 else ''} withheld: {'they name' if n != 1 else 'it names'} a person whose card is private (each is counted above as any other)"


def filter_output() -> None:
    """From here on, this process's own output (stdout and stderr) leaves out every line that names a listed id, and
    as the process ends it says how many lines it left out. No list: nothing is changed."""
    ids = listed()
    if not ids:
        return
    count = [0]
    out, err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = _Filtered(out, ids, count), _Filtered(err, ids, count)

    def report() -> None:
        for s in (sys.stdout, sys.stderr):
            if isinstance(s, _Filtered):
                s.close_line()
        if count[0]:
            out.write(withheld_line(count[0]) + "\n")
        out.flush()
        err.flush()
    atexit.register(report)


if __name__ == "__main__":
    # a filter for a pipe: every line of stdin but those that name a listed id, then how many were left out
    _ids, _n = listed(), 0
    for _line in sys.stdin:
        if any(i in _line for i in _ids):
            _n += 1
        else:
            sys.stdout.write(_line)
    if _n:
        print(withheld_line(_n))
