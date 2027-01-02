"""The plots the careers have used (M328): world/registry/plots-used.yaml, which a reader is given and the screening
of a reader's records (pipeline/tools/screen.py) holds new proposals to.

A look back over written careers proposes new turns, and the same small story comes back: the frostbitten toes, the
lorry borrowed to carry water, the report nobody read. Until M328 the coordinator kept the list of what had been
used in the brief of each round and struck the repeats by hand (DECISIONS.md, the look backs of 2027-01-01). It is a
file now, one line a plot:

    <key>: {"what": "<the plot, in a clause>", "scope": "all", "words": ["<a phrase that gives it away>", …], "on": ["<card id>", …], "since": "M328"}

key    lower-case words joined by hyphens; a reader's record names it (`plot`) when its proposal is of this kind
what   the plot in a clause, in either language: what a reader is told not to write again
scope  where it may not be used again: `all` (anywhere), a state's id (in that state), a war's id (in that war)
words  phrases, in either language, that give the plot away in a text: a proposal whose words hold one is flagged
       even when its record names another key. May be empty
on     the cards that carry it (at least one: a plot nobody carries has not been used)
since  the milestone that entered the line

A line is entered when a proposal is accepted, by whoever rules on it. The file starts empty: nothing was entered
from memory. What the check below holds is the file's form alone; whether a plot is "the same" is a judgement, and
the key a reader gives and the words listed are all the screening has to go by.

The module is not among those the map is made with."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REL = "world/registry/plots-used.yaml"
FILE = ROOT / REL
KEYS = ("what", "scope", "words", "on", "since")
KEY = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
ID = re.compile(r"[a-z]+_[0-9a-z]+")


def parse(text: str, name: str = REL) -> tuple[dict[str, dict], list[str]]:
    """({key: plot}, what is wrong with the file's form)."""
    out: dict[str, dict] = {}
    bad = []
    for n, row in enumerate(text.splitlines(), 1):
        if not row or row.startswith("#"):
            continue
        key, _, body = row.partition(": ")
        try:
            p = json.loads(body)
        except ValueError:
            bad.append(f"{name} line {n}: a plot is one line, `<key>: {{…}}` in JSON")
            continue
        if key in out:
            bad.append(f"{name}: {key} is listed twice")
        if (not KEY.fullmatch(key) or not isinstance(p, dict) or tuple(p) != KEYS or not isinstance(p["what"], str) or not p["what"].strip()
                or not (p["scope"] == "all" or isinstance(p["scope"], str) and ID.fullmatch(p["scope"]))
                or not isinstance(p["words"], list) or not all(isinstance(w, str) and len(w.strip()) >= 2 for w in p["words"])
                or not isinstance(p["on"], list) or not p["on"] or not all(isinstance(i, str) and ID.fullmatch(i) for i in p["on"])
                or not isinstance(p["since"], str) or not re.fullmatch(r"M\d+", p["since"])):
            bad.append(f"{name}: {key if KEY.fullmatch(key) else f'line {n}'} says what, scope (all, or a state's or a war's id), words (a list, "
                       f"each of two letters or more), on (the cards that carry it, at least one) and since (M…), in that order, under a key of "
                       f"lower-case words joined by hyphens")
            continue
        out[key] = p
    if list(out) != sorted(out):
        bad.append(f"{name}: the plots are in the order of their keys")
    return out, bad


def read() -> dict[str, dict]:
    return parse(FILE.read_text(encoding="utf-8"))[0] if FILE.exists() else {}


def errors() -> list[str]:
    if not FILE.exists():
        return [f"{REL} is missing (an empty register is a file with its heading)"]
    return parse(FILE.read_text(encoding="utf-8"))[1]
