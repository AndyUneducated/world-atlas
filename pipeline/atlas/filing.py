"""Which file a record is kept in (M316): a person's card and a force's record follow from their `state`.

    world/people/cards/<stem>-<n>.yaml    person cards (`cards:`)
    world/military/<stem>-<n>.yaml        forces (`forces:`)

<stem> is the file stem of the record's state, written in world/registry/files.yaml (data: no code derives it from a
name); <n> is a positive integer. A record may stand in any numbered file of its state. A new one goes into the file
with the highest number, and into the next number when that one is full, so a file with a higher one after it is
never added to; a record never moves once it is filed. Nothing reads an order out of the names: World reads both
folders in the order of the records' ids.

`pipeline/new_card.py` says which file a new record goes into; `errors` below (build.py --check) refuses any other.
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import yaml


class Folder(NamedTuple):
    path: str   # under world/
    key: str    # the one key of each file: the list of records
    limit: int  # how many records a file holds at most


# The limits keep a file short enough to read and to review; they are stated here and nowhere else in code.
FOLDERS = {"person": Folder("people/cards", "cards", 120), "force": Folder("military", "forces", 60)}

REGISTRY = "registry/files.yaml"  # under world/: {files: {<state id>: <stem>}}
# Words of small letters and digits joined by hyphens, the last with a letter in it: what follows a file name's last
# hyphen is then always its number, and never the end of a stem.
STEM = re.compile(r"(?:[a-z0-9]+-)*[0-9]*[a-z][a-z0-9]*")
NAME = re.compile(rf"({STEM.pattern})-([1-9][0-9]*)\.yaml")


def parse(name: str) -> tuple[str, int] | None:
    """A file name taken apart: (stem, number), or None when it is not <stem>-<n>.yaml."""
    m = NAME.fullmatch(name)
    return (m[1], int(m[2])) if m else None


def read_stems(root: Path) -> dict[str, str]:
    """The registry: state id → file stem."""
    p = root / REGISTRY
    return ((yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("files") or {}) if p.exists() else {}


def read(root: Path, loader) -> dict[str, dict[Path, dict]]:
    """Every file of the two folders as loaded: {kind: {path: document}}."""
    return {kind: {p: yaml.load(p.read_text(encoding="utf-8"), Loader=loader) or {} for p in sorted((root / f.path).glob("*.yaml"))}  # noqa: S506 (a safe loader)
            for kind, f in FOLDERS.items()}


def records(kind: str, docs: dict[Path, dict]) -> list[dict]:
    """The records of one kind in the order of their ids, whatever files they are in."""
    return sorted((r for d in docs.values() for r in d.get(FOLDERS[kind].key) or []), key=lambda r: str(r.get("id")))


def path_of(root: Path, kind: str, stem: str, n: int) -> Path:
    return root / FOLDERS[kind].path / f"{stem}-{n}.yaml"


def places(world, kind: str, state: str, count: int = 1) -> list[tuple[Path, int]]:
    """Where `count` new records of a state go: [(file, how many of them)]. The file with the highest number while it
    has room, then the next numbers. The state must have a stem."""
    f, stem = FOLDERS[kind], world.file_stems[state]
    have = {at[1]: len(d.get(f.key) or []) for p, d in world.filed[kind].items() if (at := parse(p.name)) and at[0] == stem}
    n = max(have, default=1)
    out = []
    while count > 0:
        if (take := min(count, f.limit - have.get(n, 0))) > 0:
            out.append((path_of(world.root, kind, stem, n), take))
            count -= take
        n += 1
    return out


def stem_errors(world) -> list[str]:
    """The registry: each key a state or territory, once; each stem well formed and one state's only."""
    out, where = [], f"world/{REGISTRY}"
    p = world.root / REGISTRY
    tree = yaml.compose(p.read_text(encoding="utf-8"), Loader=yaml.SafeLoader) if p.exists() else None
    for k, v in tree.value if tree else []:
        if k.value == "files" and isinstance(v, yaml.MappingNode):
            out += [f"{where}: {i} is listed {n} times" for i, n in Counter(x.value for x, _ in v.value).items() if n > 1]
    for sid, stem in world.file_stems.items():
        if (world.entities.get(sid) or {}).get("subtype") not in ("country", "dependency"):
            out.append(f"{where}: {sid} is no state or territory")
        if not (isinstance(stem, str) and STEM.fullmatch(stem)):
            out.append(f"{where}: {sid}: the stem {stem!r} is not words of small letters and digits joined by hyphens, the last with a letter in it")
    for stem, n in Counter(map(str, world.file_stems.values())).items():
        if n > 1:
            out.append(f"{where}: the stem {stem} is given to {', '.join(s for s, v in world.file_stems.items() if v == stem)}: each state has its own")
    return out


def errors(world) -> list[str]:
    """Every person card and force stands in a file of its state, and the two folders hold nothing else. Names files,
    states and counts, and no text of a record."""
    out = stem_errors(world)
    of = {stem: sid for sid, stem in world.file_stems.items()}
    called = lambda sid: f"{sid} ({((world.entities.get(sid) or {}).get('names') or {}).get('en', 'no such state')})"  # noqa: E731
    unnamed: Counter = Counter()
    for kind, f in FOLDERS.items():
        ask = f"python pipeline/new_card.py {kind} <state id> says which file a record goes into"
        seen: dict[str, str] = {}
        for p in sorted((world.root / f.path).rglob("*")):
            if p.is_dir() or p.name.startswith("."):
                continue
            rel = p.relative_to(world.root.parent).as_posix()
            at = parse(p.name) if p.parent == world.root / f.path else None
            if at is None:
                out.append(f"{rel}: a file of world/{f.path}/ is named <stem>-<n>.yaml, the stem of its state (world/{REGISTRY}) and a number from 1; {ask}")
            elif at[0] not in of:
                out.append(f"{rel}: no state has the file stem {at[0]} (world/{REGISTRY}); {ask}")
            if (doc := world.filed[kind].get(p)) is None:
                continue
            if set(doc) != {f.key}:
                out.append(f"{rel}: its one key is `{f.key}:`; it has {', '.join(map(str, doc)) or 'none'}")
            rows = doc.get(f.key) or []
            strays: Counter = Counter()
            for r in rows:
                rid, sid = str(r.get("id")), str(r.get("state"))
                if rid in seen:
                    out.append(f"{rel}: {rid} is already in {seen[rid]}: a record is written once")
                seen.setdefault(rid, rel)
                if sid not in world.file_stems:
                    unnamed[sid] += 1
                elif at and at[0] in of and of[at[0]] != sid:
                    strays[sid] += 1
            for sid, n in strays.items():
                out.append(f"{rel}: holds {n} of {called(sid)}, whose files are {world.file_stems[sid]}-<n>.yaml; it is a file of {called(of[at[0]])}")
            if len(rows) > f.limit:
                out.append(f"{rel}: holds {len(rows)}, over the {f.limit} a file of world/{f.path}/ holds; the last {len(rows) - f.limit} go into the next number")
    for sid, n in sorted(unnamed.items()):
        out.append(f"{called(sid)} has {n} person cards or forces and no file stem: add `{sid}: <stem>` to world/{REGISTRY}")
    return out


def register(root: Path, state: str, stem: str) -> None:
    """Add a state's stem to the registry, at its end (pipeline/new_card.py, new_region.py). Refuses a malformed or a taken one."""
    stems = read_stems(root)
    if not STEM.fullmatch(stem):
        raise ValueError(f"the stem {stem!r} is not words of small letters and digits joined by hyphens, the last with a letter in it")
    if state in stems or stem in stems.values():
        raise ValueError(f"{state} or the stem {stem} is in world/{REGISTRY} already")
    p = root / REGISTRY
    text = p.read_text(encoding="utf-8")
    p.write_text(f"{text.rstrip()}\n  {state}: {stem}\n", encoding="utf-8")
    assert read_stems(root) == {**stems, state: stem}, "the registry does not read back as written"
