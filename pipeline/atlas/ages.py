"""The oldest a card may make a person (M327): the upper bounds beside the lower ones of atlas/people.py.

atlas/people.py holds how young a person may be (schooling from 5, work from 14, a post from 18) and one upper bound,
that nobody alive is over 100. Nothing held how old a person may be at the turns of a life, so a year of birth
mistyped by decades stood for days: a former head of government born in 1898 on a card whose first entry was
schooling in 1940. It was found by a reader, from a stale portrait.

Each bound below is set from the cards themselves: beside it stands the greatest age any card gave on the day it was
set (2027-01-01, 6,466 cards), and the bound lies a little beyond it, so that a card within a life passes and a
year wrong by a decade or more does not. No card is excepted by a field or by its id (docs/engineering.md: no
switches); a life that truly passes a bound is a reason to move the bound, here, with the card named in DECISIONS.md.

    errors(world, only=None)    every person's card against the bounds; `only`: these ids

It reads the sources alone (born, died, career, posts, rank), so `build.py --check` runs it, and the writers' and
fixers' self-checks run it on their own files (pipeline/tools/people.py careers, lint, bands). A finding names the
card, the entry and the two years; never a word of the card's text.

What it does not see: a year wrong by a few years (every age still possible), and a year told only in prose."""
from __future__ import annotations

import re

from . import people as P
from . import ranks

# the oldest, and beside each the greatest age a card gave when the bound was set
FIRST_ENTRY_BY = 25    # 21: the first entry after the birth (a life says something of its first twenty-five years)
FIRST_WORK_BY = 40     # 36: the first entry that is work (early work, a post, a side post)
STUDY_BY = 60          # 56: a course of study begins
EARLY_BY = 45          # 41: early work begins (past it, work is a post)
FIRST_RANK_BY = 65     # 63: the first rank a career states (enlistment, a commission, a militia's grade given late)
RANK_BY = 80           # 74: any rank a career states is reached
POST_BY = 85           # 82: a post or a side post begins, in the career or in `posts`
SERVING_TO = 90        # 84: holds a post in a force now, with a rank that is a rung of the ladder (not honorary or former)
DIES_BY = 105          # 102: the age at death
GENERAL_FROM = 25      # 27: the youngest at a general officer's rank (the one lower bound here: the rank's, not the entry's)
WORK = ("early", "post", "side")


def _year(v) -> int | None:
    m = re.match(r"\d{4}", str(v if v is not None else ""))
    return int(m.group()) if m else None


def card_errors(card: dict, rungs: dict[str, dict], forces: set) -> list[str]:
    """One card against the bounds. rungs: the rungs of its state's ladders by their zh name; forces: the ids of the
    forces. A card whose birth date does not read is people.card_errors' to refuse, and is left alone here."""
    by = _year((card.get("born") or {}).get("date")) if isinstance(card.get("born"), dict) else None
    if by is None:
        return []
    out: list[str] = []
    died = card.get("died") if isinstance(card.get("died"), dict) else None
    if died and (d := _year(died.get("date"))) is not None and d - by > DIES_BY:
        out.append(f"died {d} at {d - by}, born {by}: nobody is older than {DIES_BY}")
    first = work = rank = False
    for i, e in enumerate(card.get("career") or []):
        if not isinstance(e, dict) or not (m := P.WHEN.match(str(e.get("when", "")))):
            continue  # a `when` that does not read is people.card_errors' to refuse
        a, kind = _year(m.group(1)) - by, e.get("kind")
        at = f"career[{i}] ({e.get('when')}): aged {a}, born {by}"
        if kind == "born" or (i == 0 and kind is None):
            continue
        if not first:
            first = True
            if a > FIRST_ENTRY_BY:
                out.append(f"{at}: the first entry after the birth comes by {FIRST_ENTRY_BY} (a career says where the person grew up and was schooled)")
        if kind in WORK and not work:
            work = True
            if a > FIRST_WORK_BY:
                out.append(f"{at}: the first work of a career begins by {FIRST_WORK_BY}")
        if kind == "study" and a > STUDY_BY:
            out.append(f"{at}: a course of study begins by {STUDY_BY}")
        if kind == "early" and a > EARLY_BY:
            out.append(f"{at}: early work begins by {EARLY_BY} (work begun later is a post)")
        if kind in ("post", "side") and a > POST_BY:
            out.append(f"{at}: a post begins by {POST_BY}")
        if isinstance(e.get("rank"), str):
            if not rank and a > FIRST_RANK_BY:
                out.append(f"{at}: the first rank a career states is reached by {FIRST_RANK_BY}")
            rank = True
            if a > RANK_BY:
                out.append(f"{at}: a rank is reached by {RANK_BY}")
            if a < GENERAL_FROM and (ranks.rung_of(e["rank"], rungs) or {}).get("grade"):
                out.append(f"{at}: a general officer's rank is reached from {GENERAL_FROM}")
    serving = isinstance(card.get("rank"), dict) and not card.get("rank_standing")
    for i, r in enumerate(card.get("posts") or []):
        if not isinstance(r, dict):
            continue
        if (s := _year(r.get("since"))) is not None and s - by > POST_BY:
            out.append(f"posts[{i}] (since {r.get('since')}): aged {s - by}, born {by}: a post begins by {POST_BY}")
        if serving and not died and r.get("until") is None and r.get("body") in forces and P.NOW - by > SERVING_TO:
            out.append(f"posts[{i}]: aged {P.NOW - by} in {P.NOW}, born {by}: an officer serves in a force to {SERVING_TO} at the most")
    return out


def errors(world, only: set[str] | None = None) -> list[str]:
    """Every person's card (or those of `only`) against the bounds: `<id>: <what>`."""
    rungs = {sid: {r["zh"]: r for _, rs in ls for r in rs} for sid, ls in ranks.ladders(world).items()}
    forces = {f.get("id") for f in world.forces}
    return [f"{c.get('id')}: {m}" for c in world.person_cards if isinstance(c, dict) and (only is None or c.get("id") in only)
            for m in card_errors(c, rungs.get(c.get("state"), {}), forces)]
