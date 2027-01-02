"""The Linux build is the truth (M316, docs/platforms.md): the record of what it generated, and the checks against it.

The deployed site is built by CI on Linux. A build on another system (a Mac) draws a slightly different map: its C
library and its GEOS differ in the last digit, and where a decision hangs on that digit a street is laid or named
otherwise. On 2026-12-30 three district notes linked streets that only the Mac's build had, and CI failed. What is
platform-dependent is therefore recorded as the Linux build makes it, and every machine checks against that record:

    world/registry/linux-build.json   (committed)
      made       what made it: system, processor, C library, Python, numpy, scipy, shapely, GEOS, Pillow (cache.machine);
                 the commit; and `inputs`, the key of what the map was made of (mapstage.inputs_key)
      generated  {id: zh name} of every card the map stage makes that is no source record (streets, feeder roads,
                 metro lines and stations, detected landforms …)
      figures    {id: {field: value}} of every card that competes for a record (atlas/figures.py RECORDS): the fields
                 the records are measured by (lengths, longest structures, areas, heights, speeds)

Every build writes what it made itself in the same form to .cache/map/build-record.json, as the map stage ends (so it
is there even when a later check stops the build). CI uploads that file on every run and fails when the committed
record is not what it built (`pipeline/tools/machines.py check`); `machines.py pull` brings the uploaded one into the
repository, `machines.py adopt <file>` one built in the Linux container (npm run data:linux).

Against the committed record, on every machine:
- reference_errors: an id in a source record (a [[link]] in text, or a field) that names a generated card names one
  the Linux build has. A street only this machine generates cannot be linked.
- figures.Standing measures records by the record's figures, so a record a card claims is judged as CI will judge it.
  A card that competes and has no figure in the record is an error that says what to run: the map has changed since
  the record was made, and a record is not judged on two machines' numbers.

Nothing here reads prose for a fact; the old pins (card numbers copied from a Linux build by hand, M141; three cards'
longest structures, M314) are gone with it."""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import cache, schema

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "world" / "registry" / "linux-build.json"
BUILT = cache.CACHE_DIR / "map" / "build-record.json"
# an id as a field's whole value, and as text names it in a [[link]]: by the one grammar of ids (schema/card.json `ids`)
ID_WORD = re.compile(schema.ids()["loose"])
LINK = re.compile(r"\[\[(" + schema.ids()["loose"] + r")(?:\|[^\]]*)?\]\]")


def made(inputs: str) -> dict:
    """What is building, and of what: the machine (cache.machine: what a build's last digits depend on), the commit
    the tree stands at, and the key of the map's inputs (mapstage.inputs_key)."""
    import subprocess  # noqa: PLC0415
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=30).stdout.strip() or None
    except (OSError, subprocess.TimeoutExpired):
        commit = None
    return {**cache.machine(), "commit": commit, "inputs": inputs}


def record(sources: set[str], cards: dict, inputs: str) -> dict:
    """The record of a map: `cards` as the map stage leaves them, `sources` the ids of the source records, `inputs`
    the key of what the map was made of."""
    return {"made": made(inputs),
            "generated": {eid: (cards[eid].get("names") or {}).get("zh", "") for eid in sorted(cards) if eid not in sources},
            "figures": measured(cards)}


def measured(cards: dict) -> dict[str, dict]:
    """The figures of a record: of every card that competes for a record, the fields its records are measured by.
    Which cards compete, and by what, is said by the cards' code (atlas/figures.py RECORDS), which is no input of the
    map (cache.APART): so these are read off a map's cards each time its record is written (mapstage.write_record),
    never kept from the day the map was made."""
    from . import figures  # noqa: PLC0415
    paths = sorted({r.figure for r in figures.RECORDS.values()})
    kinds = {r.kind for r in figures.RECORDS.values()}
    out = {}
    for eid in sorted(cards):
        e = cards[eid]
        if e.get("kind") not in kinds:
            continue
        row = {p: v for p in paths if isinstance(v := figures._value(e, tuple(p.split("."))), (int, float)) and not isinstance(v, bool)
               and any(r.figure == p and r.kind == e["kind"] and r.fits(e) for r in figures.RECORDS.values())}
        if row:
            out[eid] = row
    return out


def dump(rec: dict, path: Path) -> None:
    """One line a card, so that a diff of the record shows the cards that changed."""
    lines = ["{", f' "made": {json.dumps(rec["made"], ensure_ascii=False, sort_keys=True)},']
    for key in ("generated", "figures"):
        rows = [f'  {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False, sort_keys=True)}' for k, v in rec[key].items()]
        lines.append(f' "{key}": {{\n' + ",\n".join(rows) + "\n }" + ("," if key == "generated" else ""))
    lines.append("}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


_READ: dict | None = None


def read() -> dict | None:
    """The committed record (None before the first one is brought in)."""
    global _READ  # noqa: PLW0603
    if _READ is None and RECORD.exists():
        _READ = json.loads(RECORD.read_text(encoding="utf-8"))
    return _READ


def pinned() -> dict[str, dict]:
    """The Linux build's figures, by card."""
    return (read() or {}).get("figures") or {}


def same(a: dict, b: dict) -> bool:
    """Two records say the same of the map (who made them aside)."""
    return a["generated"] == b["generated"] and a["figures"] == b["figures"]


def differences(mine: dict, theirs: dict, limit: int = 12) -> list[str]:
    """What one record has that the other has not, in words: counts, and the first few."""
    out = []
    only_mine = [k for k in mine["generated"] if k not in theirs["generated"]]
    only_theirs = [k for k in theirs["generated"] if k not in mine["generated"]]
    renamed = [k for k in mine["generated"] if k in theirs["generated"] and mine["generated"][k] != theirs["generated"][k]]
    if only_mine:
        out.append(f"{len(only_mine)} generated cards only here: " + ", ".join(f"{k} {mine['generated'][k]}" for k in only_mine[:limit]))
    if only_theirs:
        out.append(f"{len(only_theirs)} generated cards only there: " + ", ".join(f"{k} {theirs['generated'][k]}" for k in only_theirs[:limit]))
    if renamed:
        out.append(f"{len(renamed)} generated cards named otherwise: " + ", ".join(renamed[:limit]))
    off = [(k, p) for k in sorted(set(mine["figures"]) | set(theirs["figures"])) for p in sorted(set(mine["figures"].get(k, {})) | set(theirs["figures"].get(k, {})))
           if mine["figures"].get(k, {}).get(p) != theirs["figures"].get(k, {}).get(p)]
    if off:
        out.append(f"{len(off)} figures differ: " + ", ".join(f"{k} {p} {mine['figures'].get(k, {}).get(p)} / {theirs['figures'].get(k, {}).get(p)}" for k, p in off[:limit]))
    return out


def form_errors() -> list[str]:
    """The committed record is there and is a Linux build's."""
    rec = read()
    if rec is None:
        return ["world/registry/linux-build.json is not there: bring in the record of a Linux build (python pipeline/tools/machines.py pull, "
                "or adopt after npm run data:linux)"]
    out = []
    if (rec.get("made") or {}).get("system") != "Linux":
        out.append(f"world/registry/linux-build.json was made on {(rec.get('made') or {}).get('system')}: the record is a Linux build's (the deployed one)")
    if not isinstance(rec.get("generated"), dict) or not isinstance(rec.get("figures"), dict):
        out.append("world/registry/linux-build.json: `generated` and `figures` are maps by card id")
    return out


def _ids(value, found: set[str]) -> None:
    """Every card id a source value names: a string that is an id, and each [[id]] or [[id|words]] in a text."""
    if isinstance(value, str):
        if ID_WORD.fullmatch(value):
            found.add(value)
        elif "[[" in value:
            found.update(LINK.findall(value))
    elif isinstance(value, dict):
        for v in value.values():
            _ids(v, found)
    elif isinstance(value, (list, tuple)):
        for v in value:
            _ids(v, found)


def reference_errors(world, generated_here: set[str]) -> list[str]:
    """An id a source record names (in a [[link]] or as a field's value) that is a generated card here or in the
    record is one the Linux build has. `generated_here`: the ids of this machine's map that are no source record.
    A source may only point at what the deployed build will have: a street only this machine lays cannot be linked."""
    rec = read()
    if rec is None:
        return []
    linux = rec["generated"]
    from . import figures  # noqa: PLC0415
    bad = []
    for _, rid, src in figures.sources(world):
        found: set[str] = set()
        _ids(src, found)
        for target in sorted(found):
            if target in generated_here and target not in linux:
                bad.append(f"{rid}: names {target}, a card this machine generates and the Linux build (world/registry/linux-build.json) does not: "
                           f"the deployed map has no such card. Name one both have (python pipeline/tools/machines.py diff lists what differs), "
                           f"or, if the map changed, bring in the new record first (machines.py pull or adopt)")
    return bad
