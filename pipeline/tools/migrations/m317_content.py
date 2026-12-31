"""M317, once: the content contradictions the M314–M316 checks listed as debt are settled in the sources.

Every edit is one replacement inside one record: `{id, old, new}` says that in the source record with that id the
text `old` becomes `new`. The decisions are data, in the files beside this script:

- m317_honours.yaml      grades for 291 honours, `ungraded` for 18 orders, the four small cases, the orders whose text
                         the rulings changed (docs/debt/honours.md as it stood at 3ab7eda8)
- m317_award_years.yaml  four orders' `established`, the years of 62 awards, the three found along the way
- m317_figures.yaml      figures and records in prose, `strength_apart` for 33 forces, posts, one birth year
- m317_rest.yaml         district notes that linked a street of another district, road words, lengths written twice

    .venv/bin/python pipeline/tools/migrations/m317_content.py          # report
    .venv/bin/python pipeline/tools/migrations/m317_content.py --write

A record is found by its id among the block records of world/ (`  - id: …` to the next line indented no deeper); an
edit names its `file` only where no record holds the text (a comment, a key of the file itself). An edit is made
where `old` stands exactly once in the record; it is done already where `new` stands and `old` (unless `new` holds
it) does not; anything else stops the script before a file is written. Each file is then loaded both ways: outside
the records it edits, the data must be what it was. On converted data it finds nothing to do.

The script prints file names and counts, never a record's text."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m313_lib import ROOT, WORLD  # noqa: E402

HERE = Path(__file__).resolve().parent
DECISIONS = ("m317_honours.yaml", "m317_award_years.yaml", "m317_figures.yaml", "m317_rest.yaml")
ENTRY = re.compile(r"^( *)- id: ([a-z]+_[0-9a-z]+)\b.*$", re.M)


def records(text: str) -> dict[str, tuple[int, int]]:
    """id → the span of each block record of a file: from its `- id:` line to the next line that is indented no
    deeper than its dash (blank lines apart)."""
    out = {}
    for m in ENTRY.finditer(text):
        depth = len(m.group(1))
        end = len(text)
        for n in re.finditer(r"^( *)\S", text[m.end():], re.M):
            if len(n.group(1)) <= depth:
                end = m.end() + n.start()
                break
        out.setdefault(m.group(2), (m.start(), end))
    return out


def by_id(data, found: dict | None = None) -> dict:
    """Every mapping with an `id` in a loaded file, by id."""
    found = {} if found is None else found
    if isinstance(data, dict):
        if isinstance(data.get("id"), str):
            found.setdefault(data["id"], data)
        for v in data.values():
            by_id(v, found)
    elif isinstance(data, list):
        for v in data:
            by_id(v, found)
    return found


def replace(body: str, old: str, new: str, what: str) -> tuple[str, int]:
    """One edit on a record's (or a file's) text → (the text after, how many edits made: 0 where it is done)."""
    there, done = body.count(old), new in body if new else old not in body
    if old in new:
        if done:
            return body, 0
    elif not there:
        if done:
            return body, 0
        sys.exit(f"{what}: neither the old text nor the new is there; nothing written")
    if there != 1:
        sys.exit(f"{what}: the old text stands {there} times, not once; nothing written")
    return body.replace(old, new), 1


def main() -> None:
    write = "--write" in sys.argv
    edits = [e for name in DECISIONS for e in yaml.safe_load((HERE / name).read_text(encoding="utf-8"))["edits"]]
    texts = {p: p.read_text(encoding="utf-8") for p in sorted(WORLD.rglob("*.yaml"))}
    where: dict[str, list[Path]] = {}
    for p, text in texts.items():
        for i in records(text):
            where.setdefault(i, []).append(p)
    new, counts, touched = dict(texts), {}, {}
    for n, e in enumerate(edits):
        what = f"edit {n} ({e.get('id') or e.get('file')})"
        if "id" in e:
            files = [p for p in where.get(e["id"], []) if "file" not in e or p == WORLD / e["file"]]
            if len(files) != 1:
                sys.exit(f"{what}: {len(files)} files hold a record with that id; nothing written")
            path = files[0]
            a, b = records(new[path])[e["id"]]
            body, k = replace(new[path][a:b], e["old"], e["new"], what)
            new[path] = new[path][:a] + body + new[path][b:]
            touched.setdefault(path, set()).add(e["id"])
        else:
            path = WORLD / e["file"]
            new[path], k = replace(new[path], e["old"], e["new"], what)
            touched.setdefault(path, set())
        counts[path] = counts.get(path, 0) + k
    total = 0
    for path, k in sorted(counts.items()):
        if not k:
            continue
        before, after = by_id(yaml.safe_load(texts[path])), by_id(yaml.safe_load(new[path]))
        if set(before) != set(after) or any(before[i] != after[i] for i in before if not _under(i, touched[path], before, after)):
            sys.exit(f"{path.relative_to(ROOT)}: a record the edits do not name would change; nothing written")
        print(f"{path.relative_to(ROOT)}: {k}")
        total += k
    if write:
        for path, k in counts.items():
            if k:
                path.write_text(new[path], encoding="utf-8")
    print(f"{total} {'edits made' if write else 'edits to make (run with --write)'}")


def _under(i: str, named: set[str], before: dict, after: dict) -> bool:
    """Whether record `i` is one the edits name, or holds one (a division's record holds its children's)."""
    return i in named or any(j in by_id(before[i]) for j in named)


if __name__ == "__main__":
    main()
