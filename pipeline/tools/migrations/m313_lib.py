"""What the M313 migrations share: edit YAML sources in place, by the position of each node, and prove the result.

A source file is never loaded and dumped (that would rewrite every line of it): it is composed into nodes, each
of which knows where in the text it starts and ends, the edits are made on those spans alone, and the file is then
loaded both ways and compared: the new text must hold exactly what `expect` makes of the old data. A script that
cannot prove that writes nothing.
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORLD = ROOT / "world"


def nodes(node, path: tuple = ()):
    """Every (path, key node or None, value node) under a composed node; a list item's step is "[]"."""
    if isinstance(node, yaml.MappingNode):
        for k, v in node.value:
            p = (*path, k.value)
            yield p, k, v
            yield from nodes(v, p)
    elif isinstance(node, yaml.SequenceNode):
        for v in node.value:
            p = (*path, "[]")
            yield p, None, v
            yield from nodes(v, p)


def span(node) -> tuple[int, int]:
    return node.start_mark.index, node.end_mark.index


def rewrite(path: Path, edits_of, expect, write: bool) -> int:
    """Edit one file. edits_of(root node, text) → [(start, end, new text)]; expect(old data) → the data the new
    file must hold. Returns how many edits; exits if the edited file would not hold what is expected."""
    old = path.read_text(encoding="utf-8")
    root = yaml.compose(old, Loader=yaml.SafeLoader)
    if root is None:
        return 0
    edits = sorted(edits_of(root, old), reverse=True)
    if not edits:
        return 0
    new = old
    last = len(old) + 1
    for start, end, text in edits:
        if end > last:
            sys.exit(f"{path.name}: two edits overlap; nothing written")
        new, last = new[:start] + text + new[end:], start
    want, got = expect(yaml.safe_load(old)), yaml.safe_load(new)
    if got != want:
        sys.exit(f"{path.relative_to(ROOT)}: the edited file would not hold what the migration means; nothing written")
    if write:
        path.write_text(new, encoding="utf-8")
    return len(edits)


def sources(*globs: str) -> list[Path]:
    return sorted(p for g in globs for p in WORLD.glob(g))


def option(flag: str, default: Path) -> Path:
    """The path given after `flag` on the command line, else the default."""
    if flag not in sys.argv:
        return default
    at = sys.argv.index(flag) + 1
    if at == len(sys.argv) or sys.argv[at].startswith("--"):
        sys.exit(f"{flag} takes a path")
    return Path(sys.argv[at])


def run(doc: str, files: list[Path], edits_of, expect) -> None:
    """The command line every migration has: report, or --write."""
    write = "--write" in sys.argv
    total = 0
    for path in files:
        n = rewrite(path, edits_of, expect, write)
        if n:
            print(f"{path.relative_to(ROOT)}: {n}")
        total += n
    print(f"{total} {'edits made' if write else 'edits to make (run with --write)'}")
