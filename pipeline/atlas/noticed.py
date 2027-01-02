"""Noticed, and not changed (M328): the register of what was seen and left, world/registry/noticed.yaml.

Whoever works on the atlas sees things that are not theirs to settle that day: two cards that disagree, a name
written two ways, code nobody calls. Until M328 each was a clause at the end of an entry of DECISIONS.md ("看到了
没改的", "留给用户的") or a line of a note under scratch/, and some waited from M313 to M322; the notes have since
been deleted. They are a file now, one line a thing:

    <key>: {"what": "<what was seen>", "where": ["<card id or file>", …], "who": "owner", "opened": "M327", "due": "M329"}

key     lower-case words joined by hyphens, never used twice: DECISIONS.md names it when the thing is ruled on
what    what was seen, in a sentence (either language); it does not say what should be done
where   the cards (by id) or the files of the repository it stands in, at least one
who     who must decide: `owner` (visible to a reader, a matter of taste, or costly to undo) or `coordinator`
opened  the milestone in which it was seen
due     the milestone by which it is ruled on: one that ROADMAP.md has not ticked. Ticking it with the line still
        here fails (as `due` of world/registry/debt.yaml does)

The hold is the hold of known debt, turned round: debt may only shrink, and this may not shrink unseen. Against the
commit before ($DEBT_BASE, else HEAD, as atlas/debt.py's ratchet reads it):

  - a line that commit had and this tree has not is named, by its key, in text DECISIONS.md did not have in that
    commit: the ruling and the removal are one commit;
  - a line that stays says what it said (a changed line is a ruling too: its key is named the same way);
  - a new line may come in freely.

What it does not prove: that the sentence in DECISIONS.md which names the key is a ruling and not a mention; that
everything noticed was entered; that `who` is right. A line may be moved to a later `due`, with a sentence in
DECISIONS.md saying why: the register cannot stop that, it can only make it visible.

The module is not among those the map is made with."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REL = "world/registry/noticed.yaml"
FILE = ROOT / REL
RULINGS = "DECISIONS.md"
KEYS = ("what", "where", "who", "opened", "due")
WHO = ("owner", "coordinator")
KEY = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)+")  # two words at least: a key is searched for in DECISIONS.md
MIN_WHAT = 12


def parse(text: str, name: str = REL) -> tuple[dict[str, dict], list[str]]:
    """({key: item}, what is wrong with the file's form)."""
    out: dict[str, dict] = {}
    bad = []
    for n, row in enumerate(text.splitlines(), 1):
        if not row or row.startswith("#"):
            continue
        key, _, body = row.partition(": ")
        try:
            item = json.loads(body)
        except ValueError:
            bad.append(f"{name} line {n}: an item is one line, `<key>: {{…}}` in JSON")
            continue
        if key in out:
            bad.append(f"{name}: {key} is listed twice")
        if (not KEY.fullmatch(key) or not isinstance(item, dict) or tuple(item) != KEYS
                or not isinstance(item["what"], str) or len(item["what"].strip()) < MIN_WHAT
                or not isinstance(item["where"], list) or not item["where"] or not all(isinstance(w, str) and w.strip() for w in item["where"])
                or item["who"] not in WHO
                or not all(isinstance(item[k], str) and re.fullmatch(r"M\d+", item[k]) for k in ("opened", "due"))
                or int(item["opened"][1:]) > int(item["due"][1:])):
            bad.append(f"{name}: {key if KEY.fullmatch(key) else f'line {n}'} says what (a sentence), where (card ids or files, at least one), "
                       f"who ({' or '.join(WHO)}), opened and due (M…, due not before opened), in that order, under a key of two or more "
                       f"lower-case words joined by hyphens")
            continue
        out[key] = item
    if list(out) != sorted(out):
        bad.append(f"{name}: the items are in the order of their keys")
    return out, bad


def stages_done(roadmap: str) -> set[str]:
    """The stages ROADMAP.md has ticked (`- M317 ✅ …`)."""
    return {m.group(1) for m in re.finditer(r"^- (M\d+) ✅", roadmap, re.M)}


def names(text: str, key: str) -> int:
    """How many times a text names a key, whole (not as the beginning or the end of a longer one)."""
    return len(re.findall(rf"(?<![a-z0-9-]){re.escape(key)}(?![a-z0-9-])", text))


def form_errors() -> list[str]:
    """The file's form, and that no item is due at a stage that is done."""
    if not FILE.exists():
        return [f"{REL} is missing (an empty register is a file with its heading)"]
    items, bad = parse(FILE.read_text(encoding="utf-8"))
    done = stages_done((ROOT / "ROADMAP.md").read_text(encoding="utf-8"))
    return bad + [f"{REL}: {key} is due at {item['due']}, which ROADMAP.md has ticked: it is ruled on (and {RULINGS} names it), or the stage is not done"
                  for key, item in items.items() if item["due"] in done]


def compare(now: dict[str, dict], before: dict[str, dict] | None, rulings: str, rulings_before: str) -> list[str]:
    """The hold, on what stands now and what the commit before had (None where that commit had no register)."""
    out = []
    for key, was in sorted((before or {}).items()):
        if now.get(key) == was or names(rulings, key) > names(rulings_before, key):
            continue
        out.append(f"{REL}: {key} {'is gone' if key not in now else 'no longer says what it said'}, and {RULINGS} has no new text that names "
                   f"`{key}`: a thing noticed leaves the register, or changes, only with its ruling, in the same commit")
    return out


def shrink_errors(base: str | None = None) -> list[str]:
    base = base or os.environ.get("DEBT_BASE") or "HEAD"
    if not FILE.exists():
        return []  # form_errors says so
    now = parse(FILE.read_text(encoding="utf-8"))[0]

    def show(path: str) -> str | None:
        got = subprocess.run(["git", "show", f"{base}:{path}"], cwd=ROOT, capture_output=True, text=True, timeout=30)
        return None if got.returncode else got.stdout

    try:
        old, rulings_before = show(REL), show(RULINGS)
    except (OSError, subprocess.TimeoutExpired) as err:
        return [f"{REL}: git could not show the register of {base} ({err})"]
    if old is None:
        return []  # the commit that brings the register in holds nothing
    return compare(now, parse(old)[0], (ROOT / RULINGS).read_text(encoding="utf-8"), rulings_before or "")
