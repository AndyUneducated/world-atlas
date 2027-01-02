"""Known debt (M314): the one form in which a check may let a known fault stand.

A check that is new, or newly strict, may find faults in content that only its authors can settle. They are not
waved through by a threshold or a switch: each is named, one line a case, in world/registry/debt.yaml under the
class of fault it is, with the date the lists were opened and the stage that must empty them. A check then

- fails on every case that is not on its list (new content cannot add to the debt), and
- fails on every listed case that no longer fails (the list cannot outlive the fault: a fixed case is struck off).

The lists themselves are held (file_errors, a row of atlas/checks.py: every command runs it):

- a heading is a class registered here (CLASSES), each with the page in docs/debt/ that says what its cases are and
  what is proposed for them; an unknown heading silences nothing and fails;
- the lists can only shrink, case by case (M324: no case the commit before did not list, so one cannot be struck
  off and another entered in its place), and a class comes in only with a check of its own that the commit before
  did not have (SETTLED_BY): world/registry/debt-ceiling.yaml pins how many cases each class has. A list longer than
  its pin fails; a list shorter than its pin fails until the pin is lowered to it; and a pin may not be higher than
  it is in the commit before (ratchet_errors: verify.py against HEAD, CI against the commit it builds upon), nor a
  class appear there that the commit before did not have, unless its CLASSES did not register it either: a class comes
  in together with its check, once, with the faults that check finds that day. One that was emptied is still
  registered, and cannot come back;
- `due` names a stage of ROADMAP.md that is not yet done: ticking that stage while a list still has a case fails.

A list that is empty is deleted with its heading and its pin; a class with no heading has no debt.

A counted class (COUNTED, M316) has no list here: the data its check reads already says which cases are in it, and a
second list of them would be the same fact twice. Only their number is held, by the same pin and the same ratchet;
`due` is the lists', and does not bind it."""
from __future__ import annotations

import ast
import os
import re
import subprocess
from types import SimpleNamespace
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
    "counted_in_exceeds": "docs/debt/figure-conflicts.md",
    "picture_stale": "docs/debt/pictures.md",
    "rank_out_of_band": "docs/debt/ranks.md",
    "career_rank_order": "docs/debt/ranks.md",
    "rank_word_foreign": "docs/debt/ranks.md",
    "picture_before_recipes": "docs/debt/pictures.md",
    "career_untyped": "docs/debt/careers.md",
    "post_before_founded": "docs/debt/careers.md",
    "succession_clash": "docs/debt/careers.md",
}


# A class that comes in after M324 comes in with a check of its own: the title under which atlas/checks.py registers
# the check that settles it. ratchet_errors refuses a new class whose check the commit before already had (an old
# check's new faults are fixed, not listed) and file_errors one whose check is not registered at all.
SETTLED_BY = {
    "rank_out_of_band": "a state's general officers are within the band of its regime and regular strength (M324)",
    "career_rank_order": "the ranks a career states rise with its years and do not pass the card's rank (M324)",
    "rank_word_foreign": "English text names a rank as the state's own ladder does (M324)",
    "career_untyped": "every typed career passes the rules of a career (M318)",
    "post_before_founded": "no post starts before its body was founded (M318)",
    "succession_clash": "a seat's former holders follow one another (M318)",
}
CHECKS = Path(__file__).resolve().parent / "checks.py"


def _pictures_before_recipes(show=None) -> set[str] | None:
    """The cases of picture_before_recipes: today's, or with `show` (path → that file's text in another commit, None
    where it has none) that commit's; None where that commit has no recipe files at all."""
    from . import pictures  # noqa: PLC0415 (it settles its stale pictures here)
    if show is None:
        return pictures.before_recipes()
    texts = {family: text for family in pictures.FAMILIES if (text := show(f"world/registry/pictures/{family}.yaml")) is not None}
    return pictures.before_recipes_in(texts) if texts else None


# the classes whose cases are kept in the data itself → (what gives the cases, today's or another commit's; where they
# are kept). Their pin is the number of cases, and the ratchet holds the cases themselves: none that the commit before
# did not have (a count alone would let one picture be redrawn and another entered by hand in its place).
COUNTED = {"picture_before_recipes": (_pictures_before_recipes, "world/registry/pictures/*.yaml, `made: before-recipes`")}


def counted(name: str, cases_of, kept: str) -> None:
    """Register a counted class from the module whose data holds its cases (M318: atlas/careers.py registers
    career_untyped). The class is one of CLASSES; `cases_of(show=None)` gives its cases, today's or another commit's
    (as _pictures_before_recipes does); `kept` says where they are kept. The module registers itself when it is
    imported, and atlas/checks.py imports every module that has a check: so this module does not import the
    modules of the cards stage, and an edit to one of them does not make the map out of date (atlas/cache.py
    takes a function's own imports for the map's code too). A class pinned and not registered fails loudly
    (file_errors: a pin without a list)."""
    if name not in CLASSES:
        raise KeyError(f"{name} is not a registered class of debt (atlas/debt.py CLASSES)")
    COUNTED[name] = (cases_of, kept)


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
    if lists:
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
        if name in COUNTED:
            out.append(f"{where} is counted, not listed: its cases are kept in {COUNTED[name][1]}")
            continue
        if name in SETTLED_BY and f'"{SETTLED_BY[name]}"' not in CHECKS.read_text(encoding="utf-8"):
            out.append(f"{where}: the check that settles it ({SETTLED_BY[name]!r}, atlas/debt.py SETTLED_BY) is not registered in atlas/checks.py")
        if not (ROOT / CLASSES[name]).exists():
            out.append(f"{where}: {CLASSES[name]}, which says what is proposed for its cases, is not in the repository")
        if not isinstance(cases, list) or not cases or not all(isinstance(c, str) for c in cases):
            out.append(f"{where} is a list of case keys, and is deleted with its pin when it is empty")
            continue
        if len(set(cases)) != len(cases):
            out.append(f"{where} lists a case twice")
        out += _pin_errors(where, len(cases), pins.get(name))
    for name, (cases_of, kept) in COUNTED.items():
        if name in SETTLED_BY and f'"{SETTLED_BY[name]}"' not in CHECKS.read_text(encoding="utf-8"):
            out.append(f"{kept}: {name}: the check that settles it ({SETTLED_BY[name]!r}, atlas/debt.py SETTLED_BY) is not registered in atlas/checks.py")
        if not (ROOT / CLASSES[name]).exists():
            out.append(f"{kept}: {name}: {CLASSES[name]}, which says what its cases are, is not in the repository")
        if n := len(cases_of()):
            out += _pin_errors(f"{kept}: {name}", n, pins.get(name))
        elif name in pins:
            out.append(f"world/registry/debt-ceiling.yaml pins {name}, which has no case left: delete the pin")
    out += [f"world/registry/debt-ceiling.yaml pins {name}, which has no list: delete the pin" for name in pins if name not in lists and name not in COUNTED]
    return out


def _pin_errors(where: str, n: int, pin) -> list[str]:
    if not isinstance(pin, int):
        return [f"{where} has no pin in world/registry/debt-ceiling.yaml"]
    if n > pin:
        return [f"{where} has {n} cases and is pinned at {pin}: the lists only shrink; a new fault is fixed, not listed"]
    if n < pin:
        return [f"{where} has {n} cases and is pinned at {pin}: lower its pin in world/registry/debt-ceiling.yaml to {n}"]
    return []


def _registered(source: str) -> set[str]:
    """The classes a debt.py registers: the keys of its CLASSES."""
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CLASSES" for t in node.targets):
            return set(ast.literal_eval(node.value))
    raise ValueError("no CLASSES in it")


def ratchet_errors(base: str | None = None) -> list[str]:
    """Against the commit before, `base` (a git revision), else $DEBT_BASE, else HEAD (the working tree against its
    commit; CI gives the commit the push or the pull request builds upon):
    - no pin is higher;
    - a class that commit has no pin for is one its debt.py does not register: new, with its check. That is the one
      door a pin comes in by;
    - a class that commit registers and still had cases of is still registered: a class is not renamed, or dropped
      and entered again under another name, with its cases (it leaves the register only once it is empty);
    - a counted class has no case that commit did not have (COUNTED: its cases are told apart, not only counted).
    A base that has no pins yet (the commit that introduced them) holds nothing."""
    base = base or os.environ.get("DEBT_BASE") or "HEAD"
    try:
        with _Shown(base) as show:
            return _ratchet(base, show)
    except (OSError, ValueError) as err:
        return [f"known debt: git could not show the pins of {base} ({err})"]


class _Shown:
    """The files of a commit, each as `git show <commit>:<path>` gives it (`returncode` 0 and `stdout`, or 1 where the
    commit has no such file), read through one `git cat-file --batch` process: the ratchet asks for some 360 files
    (every person file, for the count of untyped careers), and a process a file was 3.6 s of every run (M327)."""

    def __init__(self, base: str):
        self.base = base

    def __enter__(self) -> "_Shown":
        self.git = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        return self

    def __exit__(self, *exc) -> None:
        self.git.stdin.close()
        self.git.stdout.close()
        self.git.wait(timeout=30)

    def __call__(self, path: str) -> SimpleNamespace:
        self.git.stdin.write(f"{self.base}:{path}\n".encode())
        self.git.stdin.flush()
        head = self.git.stdout.readline().split()
        if not head:
            raise OSError("git cat-file ended")
        if len(head) != 3:  # "<name> missing"
            return SimpleNamespace(returncode=1, stdout="")
        data = self.git.stdout.read(int(head[2]) + 1)[:-1]  # the content, then a newline
        if head[1] != b"blob":  # a folder: no file
            return SimpleNamespace(returncode=1, stdout="")
        return SimpleNamespace(returncode=0, stdout=data.decode("utf-8"))


def _ratchet(base: str, show) -> list[str]:
    got, code = show("world/registry/debt-ceiling.yaml"), show("pipeline/atlas/debt.py")
    if got.returncode:
        return []
    before, now = yaml.safe_load(got.stdout) or {}, _read(CEILING)
    out = [f"world/registry/debt-ceiling.yaml: {name} is pinned at {n}, and was {before[name]} in {base}: the lists only shrink"
           for name, n in now.items() if name in before and n > before[name]]
    if code.returncode:
        return [*out, f"known debt: {base} has pins and no pipeline/atlas/debt.py to say which classes it registers"]
    known = _registered(code.stdout)
    out += [f"world/registry/debt-ceiling.yaml: {name} is a class {base} registers and has no case of: it was emptied, and does not come back"
            for name in now if name not in before and name in known]
    # a class the commit before did not have comes in with a check that commit did not have either: the faults an
    # old check newly finds are the change's own, and are fixed
    checks = show("pipeline/atlas/checks.py")
    for name in now:
        if name in before or name in known or (name in COUNTED and name not in SETTLED_BY):
            continue
        if name not in SETTLED_BY:
            out.append(f"world/registry/debt-ceiling.yaml: {name} is new and names no check of its own (atlas/debt.py SETTLED_BY): a class of debt "
                       f"comes in with the check that finds it")
        elif checks.returncode == 0 and f'"{SETTLED_BY[name]}"' in checks.stdout:
            out.append(f"world/registry/debt-ceiling.yaml: {name} is new, and the check that settles it was already registered in {base}: what an "
                       f"old check finds after a change is that change's fault, fixed and not listed")
    # the listed classes are held case by case, as the counted are: none that the commit before did not list
    lists = show("world/registry/debt.yaml")
    then = ((yaml.safe_load(lists.stdout) or {}).get("checks") or {}) if lists.returncode == 0 else {}
    for name, cases in _lists().items():
        if name in then and isinstance(cases, list) and (new := sorted(set(cases) - set(then[name] or []))):
            out.append(f"world/registry/debt.yaml: {name} lists {len(new)} cases that {base} did not (first: {new[0]}): the lists only shrink, "
                       f"case by case; a new fault is fixed, not listed in place of one that was struck off")
    out += [f"pipeline/atlas/debt.py: {name} is a class {base} registers, with {before[name]} cases, and is registered no more: a class leaves "
            f"the register once it is empty, and its cases are not moved to another name" for name in sorted(known - set(CLASSES)) if before.get(name)]
    for name, (cases_of, kept) in COUNTED.items():
        then = cases_of(lambda path: (r.stdout if (r := show(path)).returncode == 0 else None))
        if then is not None and (new := sorted(cases_of() - then)):
            out.append(f"{kept}: {name}: {len(new)} cases that {base} did not have (first: {new[0]}): the cases only shrink; a new case is "
                       f"mended, not counted (a picture is entered by the tool that draws it, with its recipe; a new career says what each entry is)")
    return out


def settle(check: str, failing: dict[str, str]) -> list[str]:
    """What a check reports once its known debt is set aside. `check` is a class registered in CLASSES; `failing`
    maps each failing case's key (stable, and readable on its own: ids, a year) to its message. Returns the messages
    of the cases not listed, and one for each listed case that no longer fails."""
    if check not in CLASSES or check in COUNTED:
        raise KeyError(f"{check} is not a registered class of listed debt (atlas/debt.py CLASSES)")
    listed = _lists().get(check) or []
    out = [m for k, m in failing.items() if k not in listed]
    out += [f"world/registry/debt.yaml lists {k} under {check}, which no longer fails: strike it off (and lower its pin)" for k in listed if k not in failing]
    return out


def listed(check: str) -> list[str]:
    return list(_lists().get(check) or [])
