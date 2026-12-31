"""One pipeline (M316): the steps of a build and the checks it is held to, each registered once.

Until M316 `build.py` had two bodies, the full build and `--text` (with `--lint` as a dry run of the second), and
sixteen calls stood in both; `--text` started from the finished entities.json and undid what the last build's later
steps had written, by four hand-kept lists of keys. Now there is one list of steps in three stages:

    map     the regions, their merge, and what is computed from the map alone (atlas/mapstage.py). Cached whole:
            its result, the cards and layers as the map leaves them, is the intermediate every run starts from.
    cards   everything after the map, in one order (atlas/cardstage.py): text, states, economy, politics, companies,
            plates, forces, people, orders, insignia, conflicts, pictures, belonging, figures, thumbnails, wards.
    write   entities.json and the files that go with it.

`build.py` (full), `--text` and `--lint` are the same steps; they differ in where the run starts and whether it
writes: a full build makes the map when its inputs changed, `--text` requires it from the cache, `--lint` runs the
cards stage dry. Nothing is undone, because the cards stage never starts from its own last output.

A step declares what it reads (artifacts) and what it writes: for a cards step, the card keys it may add to, take
off or change on a card that was there before it ran, and the kinds of card it makes. The runner holds it to that
(hold_writes compares every card's every key before and after the step): a step that writes a key it does not
declare stops the build, so the list of who writes what cannot rot.

A check declares what it needs (artifacts) and is registered once (atlas/checks.py; verify.py's own with
`needs: output`). Every command runs every check whose needs it has: `--check` those of the sources; `--lint`,
`--text` and a full build those of the sources and the cards, before anything is written; verify.py all of them, on
the files as written. `holds` says what a failing check stops: "build" (nothing is written) or "publish" (the data is
written, so that a tool which reads it can mend the fault; --lint lists it, verify.py and CI fail)."""
from __future__ import annotations

import pickle
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

STAGES = ("map", "cards", "write")
# what a step or a check may name: `sources` is world/ and schema/ as loaded (given, no step makes it); `pictures` the
# committed picture files under public/ (given likewise); `regions` each region's result in .cache; `map` the cards as
# the map stage leaves them; `layers` the map's files in public/data; `cards` every card in memory; `output`
# public/data as written
ARTIFACTS = ("sources", "pictures", "regions", "map", "layers", "cards", "output")
GIVEN = frozenset({"sources", "pictures"})
DRY = ("run", "temp", "skip")  # in a dry run a step runs as it is, writes its files to a temporary folder, or is left out


@dataclass(frozen=True)
class Step:
    name: str
    stage: str
    reads: tuple[str, ...]
    writes: tuple[str, ...]  # artifacts; for a cards step also card keys, and `kind:<kind>` for the cards it makes
    run: Callable
    dry: str = "run"


@dataclass(frozen=True)
class Check:
    name: str
    needs: frozenset
    run: Callable  # (Have) -> [problem] or {title: [problem]}
    holds: str = "build"


STEPS: list[Step] = []
CHECKS: list[Check] = []


def step(stage: str, *, reads: tuple[str, ...], writes: tuple[str, ...], dry: str = "run", name: str | None = None):
    """Register a step: the function's name, with hyphens, is the step's. A name can be registered once."""
    def register(fn):
        n = name or fn.__name__.strip("_").replace("_", "-")
        if any(s.name == n for s in STEPS):
            raise ValueError(f"step {n} is registered twice")
        STEPS.append(Step(n, stage, tuple(reads), tuple(writes), fn, dry))
        return fn
    return register


def check(name: str, *needs: str, holds: str = "build"):
    """Register a check under its name (the title it reports under, unless it returns titles of its own)."""
    def register(fn):
        if any(c.name == name for c in CHECKS):
            raise ValueError(f"check {name!r} is registered twice")
        CHECKS.append(Check(name, frozenset(needs), fn, holds))
        return fn
    return register


def steps(stage: str) -> list[Step]:
    return [s for s in STEPS if s.stage == stage]


def definition_errors() -> list[str]:
    """The lists hold together: every step is of a stage and declares artifacts that exist; what a step reads is given
    or written by a step before it; every check needs artifacts that exist and holds what it may; no card key is
    declared by a step of a stage that has no cards."""
    out, made = [], set(GIVEN)
    for stage in STAGES:
        for s in steps(stage):
            arts = [w for w in s.writes if w in ARTIFACTS]
            if s.dry not in DRY:
                out.append(f"step {s.name}: dry is one of {', '.join(DRY)}")
            for r in s.reads:
                if r not in ARTIFACTS:
                    out.append(f"step {s.name} reads {r!r}, which is no artifact ({', '.join(ARTIFACTS)})")
                elif r not in made:
                    out.append(f"step {s.name} reads {r}, which no step before it writes")
            if not arts:
                out.append(f"step {s.name} writes no artifact")
            if stage != "cards" and len(arts) != len(s.writes):
                out.append(f"step {s.name} of the {stage} stage declares card keys; only a cards step does")
            made.update(arts)
    out += [f"step {s.name}: {s.stage!r} is no stage ({', '.join(STAGES)})" for s in STEPS if s.stage not in STAGES]
    for c in CHECKS:
        if unknown := sorted(c.needs - set(ARTIFACTS)):
            out.append(f"check {c.name!r} needs {', '.join(unknown)}, which is no artifact")
        if c.holds not in ("build", "publish"):
            out.append(f"check {c.name!r}: holds is build or publish")
        if not c.needs:
            out.append(f"check {c.name!r} needs nothing: it says what it reads")
    return out


# ---- the cards a step may write -------------------------------------------------------------------------------------

def snapshot(cards: dict) -> dict[str, bytes]:
    """Every card as it stands, pickled: what hold_writes compares before and after a step. (One pass over the cards
    a step; a card is unpickled again only if its bytes changed.)"""
    return {eid: pickle.dumps(e, protocol=pickle.HIGHEST_PROTOCOL) for eid, e in cards.items()}


def hold_writes(s: Step, before: dict[str, bytes], cards: dict) -> tuple[list[str], dict[str, bytes]]:
    """What a cards step did against what it declares, and the cards as they now stand (the next step's `before`). On
    a card that was there before, it may add, remove or change only the keys it lists: a key's value is compared,
    not only its presence (until the M316 review a step could rewrite `population` or `stats` unseen). It may make
    cards of the kinds it lists (`kind:<kind>`) and removes none. Reported once per key, with how many cards and
    the first."""
    keys = {w for w in s.writes if w not in ARTIFACTS and not w.startswith("kind:")}
    kinds = {w[5:] for w in s.writes if w.startswith("kind:")}
    off: dict[str, list[str]] = {}
    after: dict[str, bytes] = {}
    for eid, e in cards.items():
        now = after[eid] = pickle.dumps(e, protocol=pickle.HIGHEST_PROTOCOL)
        old = before.get(eid)
        if old is None:
            if str(e.get("kind")) not in kinds:
                off.setdefault(f"makes a {e.get('kind')} card", []).append(eid)
            continue
        if old == now:
            continue
        was = pickle.loads(old)
        for k in (was.keys() | e.keys()) - keys:
            if k not in was:
                off.setdefault(f"adds the key {k!r}", []).append(eid)
            elif k not in e:
                off.setdefault(f"removes the key {k!r}", []).append(eid)
            elif was[k] != e[k]:
                off.setdefault(f"changes the value of {k!r}", []).append(eid)
    if gone := [eid for eid in before if eid not in cards]:
        off.setdefault("removes cards", gone)
    return ([f"step {s.name} {what} ({len(ids)} cards, first {ids[0]}) and does not declare it (its `writes`)" for what, ids in sorted(off.items())],
            after)


# ---- checks ---------------------------------------------------------------------------------------------------------

@dataclass
class Have:
    """What a run has for its checks to read."""
    artifacts: frozenset
    world: object = None
    cards: dict | None = None
    base: dict | None = None      # the sources' own cards (build.base_entities), for the checks that compare with them
    manifest: dict | None = None
    out: Path | None = None       # public/data
    extra: dict = field(default_factory=dict)


def run_check(c: Check, have: Have) -> dict[str, list[str]]:
    """One check's findings by title; a check that crashes is a finding."""
    try:
        got = c.run(have)
    except Exception:  # noqa: BLE001  one check that crashes must not hide what the others found
        return {f"{c.name} (crashed)": traceback.format_exc().strip().splitlines()[-4:]}
    return got if isinstance(got, dict) else {c.name: list(got)}


def due(have: Have, holds: tuple[str, ...] = ("build", "publish")) -> list[Check]:
    """The checks this run has what it takes to run."""
    return [c for c in CHECKS if c.needs <= have.artifacts and c.holds in holds]


def problems(have: Have, holds: tuple[str, ...] = ("build", "publish"), of: str | None = None) -> list[str]:
    """Every finding of every check that is due, as one list. `of`: only the checks that need this artifact (a run
    that made the cards runs the checks of the cards; those of the sources alone it ran before it began, on the
    sources as loaded)."""
    return [msg for c in due(have, holds) if of is None or of in c.needs for bad in run_check(c, have).values() for msg in bad]
