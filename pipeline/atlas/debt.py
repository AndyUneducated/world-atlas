"""Known debt (M314): the one form in which a check may let a known fault stand.

A check that is new, or newly strict, may find faults in content that only its authors can settle. They are not
waved through by a threshold or a switch: each is named, one line a case, in world/registry/debt.yaml under the
class of fault it is, with the date the lists were opened and the stage that must empty them. A check then

- fails on every case that is not on its list (new content cannot add to the debt), and
- fails on every listed case that no longer fails (the list cannot outlive the fault: a fixed case is struck off).

The lists themselves are held (file_errors, with the fact checks of both builds, --lint and verify.py):

- a heading is a class registered here (CLASSES), each with the page in docs/debt/ that says what its cases are and
  what is proposed for them; an unknown heading silences nothing and fails;
- the lists can only shrink: world/registry/debt-ceiling.yaml pins how many cases each class has. A list longer than
  its pin fails; a list shorter than its pin fails until the pin is lowered to it; and a pin may not be higher than
  it is in the commit before (ratchet_errors: verify.py against HEAD, CI against the commit it builds upon), nor a
  class appear there that the commit before did not have;
- `due` names a stage of ROADMAP.md that is not yet done: ticking that stage while a list still has a case fails.

A list that is empty is deleted with its heading and its pin; a class with no heading has no debt."""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "world" / "registry" / "debt.yaml"
CEILING = ROOT / "world" / "registry" / "debt-ceiling.yaml"
# class of fault → the page that lists what is proposed for its cases (and, in its first line, which check finds them)
CLASSES = {
    "award_before_established": "docs/debt/award-years.md",
    "honour_without_grade": "docs/debt/honours.md",
    "honour_without_year": "docs/debt/honours.md",
    "honour_without_inscription": "docs/debt/honours.md",
    "seat_for_another_party": "docs/debt/honours.md",
    "figure_in_prose": "docs/debt/figure-conflicts.md",
    "record_in_prose": "docs/debt/figure-conflicts.md",
    "strength_below_exceeds": "docs/debt/figure-conflicts.md",
}


def _read(path: Path) -> dict:
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}


def _lists() -> dict:
    return _read(FILE).get("checks") or {}


def stages_open() -> set[str]:
    """The stages ROADMAP.md lists that are not ticked (`- M317 …`, not `- M317 ✅`)."""
    text = (ROOT / "ROADMAP.md").read_text(encoding="utf-8")
    return {m.group(1) for m in re.finditer(r"^- (M\d+)(?! ✅)\b", text, re.M)}


def file_errors() -> list[str]:
    """The lists' own form, and that they are what the repository pins them to be."""
    data, pins = _read(FILE), _read(CEILING)
    lists = data.get("checks") or {}
    out = []
    if not lists and not pins:
        return out
    if not isinstance(data.get("opened"), str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data["opened"]):
        out.append("world/registry/debt.yaml: `opened` is the date the lists were opened, 'YYYY-MM-DD'")
    if data.get("due") not in stages_open():
        out.append(f"world/registry/debt.yaml: `due` {data.get('due')!r} is not a stage of ROADMAP.md that is still to do "
                   f"({', '.join(sorted(stages_open())) or 'none is'}): the stage that empties the lists cannot be done while a case stands")
    for name, cases in lists.items():
        where = f"world/registry/debt.yaml: {name}"
        if name not in CLASSES:
            out.append(f"{where} is not a class of debt any check settles (atlas/debt.py CLASSES): it silences nothing")
            continue
        if not (ROOT / CLASSES[name]).exists():
            out.append(f"{where}: {CLASSES[name]}, which says what is proposed for its cases, is not in the repository")
        if not isinstance(cases, list) or not cases or not all(isinstance(c, str) for c in cases):
            out.append(f"{where} is a list of case keys, and is deleted with its pin when it is empty")
            continue
        if len(set(cases)) != len(cases):
            out.append(f"{where} lists a case twice")
        pin = pins.get(name)
        if not isinstance(pin, int):
            out.append(f"{where} has no pin in world/registry/debt-ceiling.yaml")
        elif len(cases) > pin:
            out.append(f"{where} has {len(cases)} cases and is pinned at {pin}: the lists only shrink; a new fault is fixed, not listed")
        elif len(cases) < pin:
            out.append(f"{where} has {len(cases)} cases and is pinned at {pin}: lower its pin in world/registry/debt-ceiling.yaml to {len(cases)}")
    out += [f"world/registry/debt-ceiling.yaml pins {name}, which has no list: delete the pin" for name in pins if name not in lists]
    return out


def ratchet_errors(base: str | None = None) -> list[str]:
    """No pin is higher, and no class newer, than in the commit before: `base` (a git revision), else $DEBT_BASE,
    else HEAD. A base that has no pins yet (the commit that introduced them) holds nothing."""
    base = base or os.environ.get("DEBT_BASE") or "HEAD"
    try:
        got = subprocess.run(["git", "show", f"{base}:world/registry/debt-ceiling.yaml"], cwd=ROOT, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as err:
        return [f"known debt: git could not show the pins of {base} ({err})"]
    if got.returncode:
        return []
    before, now = yaml.safe_load(got.stdout) or {}, _read(CEILING)
    out = [f"world/registry/debt-ceiling.yaml: {name} is pinned at {n}, and was {before[name]} in {base}: the lists only shrink"
           for name, n in now.items() if name in before and n > before[name]]
    out += [f"world/registry/debt-ceiling.yaml: {name} is a class {base} did not have: the lists only shrink" for name in now if name not in before]
    return out


def settle(check: str, failing: dict[str, str]) -> list[str]:
    """What a check reports once its known debt is set aside. `check` is a class registered in CLASSES; `failing`
    maps each failing case's key (stable, and readable on its own: ids, a year) to its message. Returns the messages
    of the cases not listed, and one for each listed case that no longer fails."""
    if check not in CLASSES:
        raise KeyError(f"{check} is not a registered class of debt (atlas/debt.py CLASSES)")
    listed = _lists().get(check) or []
    out = [m for k, m in failing.items() if k not in listed]
    out += [f"world/registry/debt.yaml lists {k} under {check}, which no longer fails: strike it off (and lower its pin)" for k in listed if k not in failing]
    return out


def listed(check: str) -> list[str]:
    return list(_lists().get(check) or [])
