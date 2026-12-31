"""M316, once: each force states its place in its state's order of precedence (`precedence`).

Until M316 the forces under a force (`force.children`) and the forces at a place (`garrisons`) were listed in the
order the build happened to read them: file name, then place in the file. Within a file that order was written on
purpose (the army before the navy before the air force); across files it was an accident of the batch names. The
files are now filed by state and read in id order (atlas/filing.py), so the order is a field: `precedence`, a
positive integer, unique among a state's forces. This script writes it once, from the order the files gave before
they were re-filed: run it before m316_refile.py.

A line `    precedence: <n>` is put right after each record's `id:` line; no file is loaded and dumped. A record
that has the field is left alone; a state's forces without it are numbered on from its highest.

    .venv/bin/python pipeline/tools/migrations/m316_precedence.py          # report
    .venv/bin/python pipeline/tools/migrations/m316_precedence.py --write

On converted data it finds nothing to do."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "world" / "military"
LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
START = re.compile(r"^( *)- id: *(\S+)\s*$")


def main() -> None:
    write = "--write" in sys.argv[1:]
    files = sorted(FOLDER.glob("*.yaml"))
    docs = {p: (yaml.load(p.read_text(encoding="utf-8"), Loader=LOADER) or {}).get("forces") or [] for p in files}  # noqa: S506
    highest: dict[str, int] = {}
    for recs in docs.values():
        for r in recs:
            if isinstance(r.get("precedence"), int):
                highest[r["state"]] = max(highest.get(r["state"], 0), r["precedence"])
    edits = 0
    for p in files:
        give = {}
        for r in docs[p]:
            if "precedence" not in r:
                highest[r["state"]] = highest.get(r["state"], 0) + 1
                give[r["id"]] = highest[r["state"]]
        if not give:
            continue
        out = []
        for line in p.read_text(encoding="utf-8").split("\n"):
            out.append(line)
            if (m := START.match(line)) and m[2] in give:
                out.append(f"{m[1]}  precedence: {give.pop(m[2])}")
                edits += 1
        if give:
            sys.exit(f"{p.name}: {len(give)} records' id lines were not found as `- id: <id>`")
        if write:
            p.write_text("\n".join(out), encoding="utf-8")
    print(f"{edits} edits" + ("" if write or not edits else " (dry run; --write applies)"))


if __name__ == "__main__":
    main()
