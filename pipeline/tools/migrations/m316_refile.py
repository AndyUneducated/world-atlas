"""M316, once: person cards and forces are filed by state (atlas/filing.py, world/registry/files.yaml).

Until M316 the files of world/people/cards and world/military were named after the batch they were written in
(…-fill-3.yaml, …-staff-1.yaml, m277-A.yaml, organisation-heads.yaml), and some held people of several states. Now a
record's file follows from its `state`: <stem>-<n>.yaml, the stem from the registry. This script moves the files:

- A file already named so, with records of that state only and no more than the limit, is not touched.
- Another file whose records are all of one state is renamed whole (git mv, not a byte of it changed) to that state's
  next free number. Over the limit, it is split like the next kind, into as many files as it takes.
- A file with records of several states is split: each state's records, in the order they stand in, go to that state's
  next free number, and the old file is removed (git rm).

The files are taken in the order of their old names; the next free number is one above the highest in use.

Text is moved, never loaded and dumped. A record is the text from its `  - id:` line up to the next record's. The
comment lines directly above that line, no deeper than its dash, introduce it and go with it (a heading over several
records therefore goes with the first of them); a deeper `#` line is part of the record above, which may be a text.
Blank lines between two records are not part of either: one is written between any two. What stands above the
file's key (the comment that says what was written and by which rules) opens every file split out of it.

Before anything is written, and again on the files as they then are, the script proves that the records are the same:
the text of each by digest, counted, and that every file parses and holds what its name says. It prints file names and
counts, and no text. It must be run in a git checkout, on the repository it stands in.

    .venv/bin/python pipeline/tools/migrations/m316_refile.py          # report
    .venv/bin/python pipeline/tools/migrations/m316_refile.py --write  # rename and split

On converted data it finds nothing to do."""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORLD = ROOT / "world"
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas import filing  # noqa: E402

LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
START = re.compile(r"  - id:")
LEAD = re.compile(r" {0,2}#|\s*$")  # a line that may stand above a record and go with it: a comment no deeper than the dash, a blank


def take_apart(text: str, key: str, name: str) -> tuple[str, list[str]]:
    """A file's text as (what stands above its records, its key's line included; each record's text)."""
    lines = text.splitlines(keepends=True)
    at = next((i for i, line in enumerate(lines) if line.rstrip() == f"{key}:"), None)
    if at is None:
        sys.exit(f"{name}: no line `{key}:`; nothing written")
    starts = [i for i in range(at + 1, len(lines)) if START.match(lines[i])]
    cuts = []
    for i in starts:
        while i - 1 > at and LEAD.match(lines[i - 1]):
            i -= 1
        cuts.append(i)
    if starts and cuts[0] != at + 1:
        sys.exit(f"{name}: text between `{key}:` and its first record; nothing written")
    blocks = ["".join(lines[a:b]).strip("\n") + "\n" for a, b in zip(cuts, [*cuts[1:], len(lines)])]
    return "".join(lines[:at + 1]), blocks


def digests(blocks: list[str]) -> Counter:
    return Counter(hashlib.sha256(b.encode()).hexdigest() for b in blocks)


def load(text: str, key: str) -> list[dict]:
    return (yaml.load(text, Loader=LOADER) or {}).get(key) or []  # noqa: S506 (a safe loader)


def plan(kind: str, stems: dict[str, str]) -> tuple[list, Counter, int]:
    """What is to be done in one folder: [(old file, [(new file, its text, or None for a plain rename)])]; the digests
    of all its records; how many of its files stay."""
    f = filing.FOLDERS[kind]
    files = sorted((WORLD / f.path).glob("*.yaml"))
    texts = {p: p.read_bytes().decode("utf-8") for p in files}
    parts, states, high, stay = {}, {}, Counter(), set()
    before: Counter = Counter()
    for p in files:
        parts[p] = take_apart(texts[p], f.key, p.name)
        rows = load(texts[p], f.key)
        if len(rows) != len(parts[p][1]) or any(load(f"{f.key}:\n{b}", f.key) != [r] for b, r in zip(parts[p][1], rows)):
            sys.exit(f"{p.name}: the records found in its text are not those it loads as; nothing written")
        states[p] = [r.get("state") for r in rows]
        if not rows or (lost := set(states[p]) - set(stems)):
            sys.exit(f"{p.name}: {f'no file stem for {sorted(map(str, lost))} in world/{filing.REGISTRY}' if rows else 'no records'}; nothing written")
        before += digests(parts[p][1])
        if (at := filing.parse(p.name)) and {stems[s] for s in states[p]} == {at[0]} and len(rows) <= f.limit:
            stay.add(p)
        if at:  # a number in use, by a file that stays or by one still to be moved, is not free
            high[at[0]] = max(high[at[0]], at[1])
    moves = []
    for p in files:
        if p in stay:
            continue
        head, blocks = parts[p]
        out = []
        for sid in dict.fromkeys(states[p]):
            mine = [b for b, s in zip(blocks, states[p]) if s == sid]
            for i in range(0, len(mine), f.limit):
                high[stems[sid]] += 1
                out.append((filing.path_of(WORLD, kind, stems[sid], high[stems[sid]]), head + "\n".join(mine[i:i + f.limit])))
        moves.append((p, [(out[0][0], None)] if len(out) == 1 else out))
    return moves, before, len(stay)


def prove(kind: str, texts: dict[Path, str], before: Counter, stems: dict[str, str]) -> None:
    """The files as they are to be, or are: the same records, text for text, each in a file of its state."""
    f = filing.FOLDERS[kind]
    after: Counter = Counter()
    for p, text in texts.items():
        blocks, rows = take_apart(text, f.key, p.name)[1], load(text, f.key)
        at = filing.parse(p.name)
        if len(blocks) != len(rows) or len(rows) > f.limit or not at or {stems[r["state"]] for r in rows} != {at[0]}:
            sys.exit(f"{p.name}: would not hold what its name says")
        after += digests(blocks)
    if after != before:
        sys.exit(f"world/{f.path}: the records would not be the same: {sum((before - after).values())} lost, {sum((after - before).values())} new")


def git(*args: str) -> None:
    subprocess.run(["git", "-C", str(ROOT), *args], check=True, stdout=subprocess.DEVNULL)


def main() -> None:
    write = "--write" in sys.argv
    stems = filing.read_stems(WORLD)
    plans = {kind: plan(kind, stems) for kind in filing.FOLDERS}
    for kind, (moves, before, _stay) in plans.items():
        f = filing.FOLDERS[kind]
        gone = {old for old, _ in moves}
        new = {p: p.read_bytes().decode("utf-8") for p in (WORLD / f.path).glob("*.yaml") if p not in gone}
        for old, out in moves:
            for p, text in out:
                if p in new or p.exists():
                    sys.exit(f"{p.name}: taken; nothing written")
                new[p] = old.read_bytes().decode("utf-8") if text is None else text
        prove(kind, new, before, stems)
    total = 0
    for kind, (moves, before, stay) in plans.items():
        f = filing.FOLDERS[kind]
        renamed = moved = 0
        for old, out in moves:
            print(f"world/{f.path}/{old.name} -> {', '.join(p.name for p, _ in out)}")
            if out[0][1] is None:
                renamed += 1
            else:
                moved += sum(len(take_apart(text, f.key, p.name)[1]) for p, text in out)
            if not write:
                continue
            if out[0][1] is None:
                git("mv", str(old), str(out[0][0]))
                continue
            for p, text in out:
                p.write_bytes(text.encode("utf-8"))
            git("add", *(str(p) for p, _ in out))
            git("rm", "-q", "-f", str(old))
        if write:
            prove(kind, {p: p.read_bytes().decode("utf-8") for p in (WORLD / f.path).glob("*.yaml")}, before, stems)
        split = len(moves) - renamed
        print(f"world/{f.path}: {sum(before.values())} records; {stay} files stay, {renamed} renamed, {split} split into "
              f"{sum(len(out) for _, out in moves) - renamed} ({moved} records); {stay + sum(len(out) for _, out in moves)} files after")
        total += len(moves)
    print(f"{total} {'edits made' if write else 'edits to make (run with --write)'}")


if __name__ == "__main__":
    main()
