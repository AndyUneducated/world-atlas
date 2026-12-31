"""M314, once: a person's party becomes a field, `member_of`.

Until M314 the site took a person's party (their colour) from the first party link in the words of their party line.
The line says many other things with a link: a party they left on becoming a judge, one a layman may not join, one
that backed their election, a front they chair beside the party they belong to. From M314 the card says which of
the parties its line links are theirs: `member_of: [pty_…]`, the one they are known by first; `member_of: []` where
the line names parties and none is theirs, and then why: `independent: true` (they belong to no party) or
`other_party: {zh, en}` (their party has no card). A line that links no party needs no field. The build holds the two
together (atlas/people.py party_errors) and the site reads the field (src/lib/read partyOf).

The rule, read from the line this once: a line that begins 无党 (无党派, 无党籍) is an independent's; a line
with one party link otherwise is a member's; a line with two or more, and the few a rule would get wrong, are
settled in m314_by_hand.json (`party`: by person; a list is their `member_of`, a mapping all they write).
A card that already says what the rule gives is left alone, so the script may be run again after the rule or the
table changes (the review of 2026-12-30 added the reason beside []).

    .venv/bin/python pipeline/tools/migrations/m314_party.py          # report
    .venv/bin/python pipeline/tools/migrations/m314_party.py --write

It prints no text of the cards in QUIET or of the people on the private list (tools/private_ids.py): their lines go
by the rule alone, and one the rule cannot settle is counted, not shown. On migrated sources it reports 0 edits.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

import yaml

import m313_lib as lib

sys.path.insert(0, str(lib.ROOT / "pipeline"))
from tools import private_ids  # noqa: E402

QUIET = "democratic-people-s-republic-3.yaml"
UNSEEN = private_ids.read()
HAND = json.loads(Path(__file__).with_name("m314_by_hand.json").read_text(encoding="utf-8"))["party"]
LINK = re.compile(r"\[\[(pty_[0-9a-z]{6})\]\]")  # every party's id is a pty_ id (pipeline/new_id.py)


KEYS = ("member_of", "independent", "other_party")


def standing(card: dict) -> dict | None:
    """What the card says of its party by the rule: `member_of`, and with [] the reason. None for a line that links
    no party; raises for one the rule cannot settle."""
    zh = (card.get("party") or {}).get("zh") or ""
    links = list(dict.fromkeys(LINK.findall(zh)))
    if not links:
        return None
    if card["id"] in HAND:
        return HAND[card["id"]] if isinstance(HAND[card["id"]], dict) else {"member_of": HAND[card["id"]]}
    if zh.startswith("无党"):
        return {"member_of": [], "independent": True}
    if len(links) == 1:
        return {"member_of": links}
    raise ValueError(zh)


def flow(v) -> str:
    if isinstance(v, bool):
        return "true"
    if isinstance(v, list):
        return "[" + ", ".join(v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}: {json.dumps(x, ensure_ascii=False)}" for k, x in v.items()) + "}"
    raise TypeError(v)


def main() -> None:
    files = lib.sources("people/cards/*.yaml")
    decided: dict[str, dict] = {}
    open_: list[str] = []
    hidden_open = 0
    for path in files:
        for card in (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("cards") or []:
            hidden = path.name == QUIET or card["id"] in UNSEEN
            if hidden and card["id"] in HAND:
                sys.exit("the hand table settles no card whose text is not shown")
            try:
                if (got := standing(card)) is not None and got != {k: card[k] for k in KEYS if k in card}:
                    decided[card["id"]] = got
            except ValueError as e:
                hidden_open += hidden
                if not hidden:
                    open_.append(f"{card['id']}: {e}")
    of = [v["member_of"] for v in decided.values()]
    print(f"{len(of)} cards to write: {sum(1 for v in of if len(v) == 1)} of one party, {sum(1 for v in of if len(v) > 1)} of two, "
          f"{sum(1 for v in decided.values() if v.get('independent'))} of none (independent), {sum(1 for v in decided.values() if 'other_party' in v)} of a party "
          f"with no card; {len(open_) + hidden_open} not settled ({hidden_open} on cards whose text is not shown)")
    print("\n".join(open_))
    if open_ or hidden_open:
        if "--write" in sys.argv:
            sys.exit("nothing written: settle these in m314_by_hand.json (`party`) first")
        return

    def edits_of(root, text):
        cards = next((v for k, v in root.value if k.value == "cards"), None)
        for rec in (cards.value if cards is not None else []):
            rid = next(v.value for k, v in rec.value if k.value == "id")
            if rid not in decided:
                continue
            for k, v in rec.value:  # what is there goes, line and all
                if k.value in KEYS:
                    start = text.rfind("\n", 0, k.start_mark.index) + 1
                    yield (start, text.index("\n", v.end_mark.index) + 1, "")
            key, val = next((k, v) for k, v in rec.value if k.value == "party")
            at = val.end_mark.index
            yield (at, at, "".join(f"\n{' ' * key.start_mark.column}{k}: {flow(x)}" for k, x in decided[rid].items()))

    def expect(data):
        data = copy.deepcopy(data)
        for card in data.get("cards") or []:
            if card["id"] in decided:
                for k in KEYS:
                    card.pop(k, None)
                card.update(decided[card["id"]])
        return data

    lib.run(__doc__, files, edits_of, expect)


if __name__ == "__main__":
    main()
