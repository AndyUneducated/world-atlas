"""A picture drawn again carries a record that someone looked at it (M327).

A recipe (atlas/pictures.py) says what a picture was made from; nothing said that anyone had looked at what came out.
In M322 two portraits were redrawn from a wording that spoiled them and went on to the site unseen. From M327 a
picture that is drawn or redrawn is looked at beside its card, and the look is recorded in
world/registry/pictures-seen.yaml, one line a picture:

    portraits/per_abc123: {"file": "<the digest its recipe gives of the image>", "on": "2027-01-01", "by": "<who looked>", "saw": "<what was looked for and found>"}

`pipeline/tools/pictures.py seen <id> --by … --saw …` writes the line. The check (errors) holds, against the commit
before ($DEBT_BASE, else HEAD, as the debt ratchet does):

  - the file's form: every line names a picture that has a recipe, and says when, by whom and what was seen;
  - a record is of the image that stands: its `file` is the digest the picture's recipe gives. A picture redrawn
    after it was looked at has a new digest, and so is looked at again;
  - every picture whose image is not the one the commit before had (a new picture, or one drawn again) has a record;
  - a record the commit before had, of an image that still stands, is still there.

No record is made up for the pictures drawn before M327: the third rule reads a change against the commit before, so
it asks only of pictures made from here on, and the 6,000-odd older ones stand as they are. A picture entered as
`before-recipes` is no new drawing and needs none. What this does not prove is that the look was a good one: it proves
that a person or an agent put their name to having looked, at this image, and says what they looked for.

The module is not among those the map is made with."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REL = "world/registry/pictures-seen.yaml"
FILE = ROOT / REL
RECIPES = "world/registry/pictures"
FAMILIES = ("portraits", "medals", "paintings", "logos")
KEYS = ("file", "on", "by", "saw")
MIN_SAW = 12  # letters a `saw` has at least: "ok" is not what was looked for


def parse(text: str, name: str = REL) -> tuple[dict[str, dict], list[str]]:
    """({family/id: record}, what is wrong with the file's form)."""
    out: dict[str, dict] = {}
    bad = []
    for n, row in enumerate(text.splitlines(), 1):
        if not row or row.startswith("#"):
            continue
        key, _, body = row.partition(": ")
        try:
            entry = json.loads(body)
        except ValueError:
            bad.append(f"{name} line {n}: a record is one line, `<family>/<id>: {{…}}` in JSON (pipeline/tools/pictures.py seen writes it)")
            continue
        if key in out:
            bad.append(f"{name}: {key} has two records")
        if (not isinstance(entry, dict) or tuple(entry) != KEYS or not all(isinstance(v, str) for v in entry.values())
                or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", entry["on"]) or not entry["by"].strip() or len(entry["saw"].strip()) < MIN_SAW):
            bad.append(f"{name}: {key} says file, on (YYYY-MM-DD), by and saw (what was looked for and found, in words), in that order")
            continue
        out[key] = entry
    if list(out) != sorted(out):
        bad.append(f"{name}: the records are in the order of their keys")
    return out, bad


def images(texts: dict[str, str]) -> dict[str, tuple[str, str]]:
    """family/id → (the digest of its image, how it was made), from recipe files given as text ({family: text})."""
    out = {}
    for family, text in texts.items():
        for row in text.splitlines():
            pid, sep, body = row.partition(": ")
            if sep and not row.startswith("#"):
                try:
                    entry = json.loads(body)
                except ValueError:
                    continue  # atlas/pictures.py reports a recipe that is not one
                out[f"{family}/{pid}"] = (str(entry.get("file")), str(entry.get("made")))
    return out


def compare(now: dict[str, tuple[str, str]], records: dict[str, dict], before: dict[str, tuple[str, str]] | None,
            records_before: dict[str, dict]) -> list[str]:
    """The four rules, on what stands now and (None where that commit has no recipes) what the commit before had."""
    out = []
    for key, r in records.items():
        if key not in now:
            out.append(f"{REL}: {key} is no picture that has a recipe")
        elif r["file"] != now[key][0]:
            out.append(f"{REL}: {key} was looked at as another image than the one that stands (it was drawn again since): look at it and record it again")
    if before is None:
        return out
    for key, (digest, made) in sorted(now.items()):
        if made != "before-recipes" and digest != before.get(key, (None, ""))[0] and key not in records:
            out.append(f"{REL}: {key} was drawn since the commit before and nobody has recorded looking at it "
                       f"(pipeline/tools/pictures.py seen {key.split('/')[1]} --by … --saw …)")
    for key, r in sorted(records_before.items()):
        if key in now and now[key][0] == r.get("file") and key not in records:
            out.append(f"{REL}: the record that {key} was looked at is gone, and the image it was of still stands")
    return out


def today() -> tuple[dict[str, tuple[str, str]], dict[str, dict], list[str]]:
    texts = {f: p.read_text(encoding="utf-8") for f in FAMILIES if (p := ROOT / RECIPES / f"{f}.yaml").exists()}
    records, bad = parse(FILE.read_text(encoding="utf-8")) if FILE.exists() else ({}, [f"{REL} is missing"])
    return images(texts), records, bad


def errors(base: str | None = None) -> list[str]:
    base = base or os.environ.get("DEBT_BASE") or "HEAD"
    now, records, bad = today()

    def show(path: str) -> str | None:
        got = subprocess.run(["git", "show", f"{base}:{path}"], cwd=ROOT, capture_output=True, text=True, timeout=30)
        return None if got.returncode else got.stdout

    try:
        texts = {f: t for f in FAMILIES if (t := show(f"{RECIPES}/{f}.yaml")) is not None}
        old = show(REL)
    except (OSError, subprocess.TimeoutExpired) as err:
        return [*bad, f"{REL}: git could not show the pictures of {base} ({err})"]
    return bad + compare(now, records, images(texts) if texts else None, parse(old)[0] if old else {})


def record(key: str, by: str, saw: str, on: str) -> None:
    """Write (or write anew) the record of one picture, of the image its recipe gives today."""
    now, records, bad = today()
    if bad:
        raise ValueError("\n".join(bad))
    if key not in now:
        raise KeyError(f"{key} has no recipe")
    records[key] = {"file": now[key][0], "on": on, "by": by.strip(), "saw": saw.strip()}
    if problem := parse(f"{key}: {json.dumps(records[key], ensure_ascii=False)}")[1]:
        raise ValueError("\n".join(problem))
    head = [row for row in FILE.read_text(encoding="utf-8").splitlines() if row.startswith("#")]
    rows = [f"{k}: {json.dumps(records[k], ensure_ascii=False)}" for k in sorted(records)]
    tmp = FILE.with_name(FILE.name + ".tmp")
    tmp.write_text("\n".join([*head, *rows]) + "\n", encoding="utf-8")
    tmp.replace(FILE)
