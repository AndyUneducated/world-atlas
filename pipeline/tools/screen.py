"""Screen a reader's or a fixer's records before anyone rules on them (M328).

    python pipeline/tools/screen.py <records.jsonl> [--state <state id> …] [--no-private-list]

A reader of careers hands back records, one proposal a line (the format is RECORD below, and in the brief,
pipeline/tools/briefs/careers.md). Until M328 the hand-back was prose, and whoever ruled on it found by reading what
a program can find: on 2027-01-01 a war was linked that the years could not tell from three others, a self-criticism
was written into the year of an order, and a suspension taken out put a state's count under its band (DECISIONS.md,
the look backs and the closing of M322). This sorts the records three ways and says why:

  dropped   not in the format (the line's number and what is wrong), or it names a person whose card is private
            (counted, and nothing else is told of it)
  flagged   in the format, and one or more of:
              plot    its plot is one the register has (world/registry/plots-used.yaml, atlas/plots.py) where the
                      register says it may not come again, or its words hold a phrase the register lists for one,
                      or another record of this file with a better rank has the same plot
              honour  it is a fall (a reprimand, a self-criticism, a demotion, a removal, a detention, a suspension)
                      in a year in which the person's card has an honour
              war     it links a war, and by the years it gives another war fits as well
              band    applied, it takes a count of its state outside the band the state is held to, alone or with
                      the other kept proposals of the state; or it moves a count its `moves` does not say (the
                      counting is pipeline/tools/people.py band_rows, the build's own)
              id      it names a card there is not, or an entry its card has not
  kept      the rest: what is left to rule on by reading

It writes <records>.kept.jsonl and <records>.flagged.jsonl (each record with `flags`: why) beside the records, and
<records>.dropped.txt where anything was dropped; it prints the three counts and the flags by kind. It changes
nothing under world/. A flag is a question put to whoever rules, not a ruling: a flagged proposal may be right.

--state: count the bands of these states only (default: every state a record's card is of). A state some of whose
people have private cards is not counted here, as `people.py bands` does not count it: the run says how many records
went without that screening.

What it cannot see: a plot told in other words under another key; a fall the record does not call one (`turn`);
a war that fits by more than its years. The test is pipeline/tests/workflow.py, a step of the gate."""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "pipeline" / "tools"))
from atlas import careers as C  # noqa: E402
from atlas import plots as P  # noqa: E402

RECORD = """One proposal a line, a JSON object with exactly these keys, in this order:
  card      the id of the card the proposal changes
  change    add (a new entry of the career) | extend (words added to an entry that stands) | replace (an entry
            written anew) | remove (an entry taken out) | fact (any field but `career`, on any card: proposed, never
            done by a writer) | open (what could not be settled: a person the rules do not fit, a count that cannot
            be met; `note` says it)
  done      false: proposed, and nothing is written (a reader's). true: already made in the hand's own files (a
            writer's or a fixer's), and handed back because it needs an echo elsewhere or a place in the register
  at        the entry concerned, by its `when` as the file writes it ("2031–2035"); where two entries of the career
            share it, "2031–2035|side"; "|detained" is the one entry of that kind. For `fact` and `open`, the
            field's name. null for `add` (the entry's own years place it)
  entry     add, replace: the entry whole, as it would stand in the file (the keys of THE ENTRY). Otherwise null
  zh, en    extend, fact: the words to add (for `fact`, the field as it should read). Otherwise null
  when      the year or years the proposal speaks of ("2038", "2038–2040"); null where the entry's own say it
  turn      what kind of turn it is: none | honour | reprimand | self-criticism | demotion | removal | detention |
            suspension | defeat | illness | other
  plot      the key of its plot: a key of world/registry/plots-used.yaml where the plot is of a kind listed there,
            else a new key in the same form (lower-case words joined by hyphens); null where it tells no story
  war       the id of the war it links, or null
  echo      {"card": …, "field": …, "zh": …, "en": …}: the other card that shows it and the one clause to add there;
            null where the proposal needs none
  evidence  where it stands: the cards, fields and years that bear it out
  rank      the reader's own ranking among its proposals: 1 is the best founded
  moves     the counts it moves, by measure: {"setback": 1, "detained": -1}; {} where none
  note      anything else, in words; "" where nothing"""
KEYS = ("card", "change", "done", "at", "entry", "zh", "en", "when", "turn", "plot", "war", "echo", "evidence", "rank", "moves", "note")
CHANGES = ("add", "extend", "replace", "remove", "fact", "open")
FIELD = ("fact", "open")   # the changes whose `at` names a field, not an entry of the career
FALLS = ("reprimand", "self-criticism", "demotion", "removal", "detention", "suspension")
HELD = ("detention", "suspension")     # a fall that lasts: every year of it counts, not only the first
TURNS = ("none", "honour", *FALLS, "defeat", "illness", "other")
ECHO = ("card", "field", "zh", "en")
ID = re.compile(r"[a-z]+_[0-9a-z]+")
FLAGS = ("plot", "honour", "war", "band", "id")


class Ctx:
    """What the screening reads. `of_world()` makes it from the sources and the last build; the test makes its own."""

    def __init__(self, ids: set[str], people: dict[str, dict], wars: dict[str, dict], plots: dict[str, dict], private: set[str], bands):
        self.ids, self.people, self.wars, self.plots, self.private = ids, people, wars, plots, private
        self.bands = bands  # (state, [cards in place of those on file]) → {label: (count, of, fewest, most, note)}, None where the state is not counted


def of_world(private: set[str]) -> Ctx:
    import people as T  # noqa: PLC0415 (pipeline/tools/people.py: it loads the world)
    world = T._load_world()
    ents = json.loads(T.ENTITIES.read_text(encoding="utf-8"))
    people = {c["id"]: c for c in world.person_cards if isinstance(c, dict) and c.get("id")}
    closed = {str(c.get("state")) for pid, c in people.items() if pid in private}

    def bands(state: str, cards: list[dict]):
        return None if state in closed else T.band_rows(T.these_world(world, cards), ents, state)

    return Ctx(set(ents) | set(people) | set(C.conflicts(world)), people, C.conflicts(world), P.read(), private, bands)


def years(when) -> tuple[int, int] | None:
    m = C.WHEN.match(str(when or ""))
    if not m:
        return None
    a = int(m.group(1)[:4])
    return a, C.now() if m.group(2) == C.NOW_WORD else int(m.group(2)[:4]) if m.group(2) else a


def form(r) -> str | None:
    """What is wrong with a record's form, or None."""
    if not isinstance(r, dict) or tuple(r) != KEYS:
        return f"a record has exactly the keys {', '.join(KEYS)}, in that order"
    text = lambda v: isinstance(v, str) and bool(v.strip())  # noqa: E731
    if not text(r["card"]) or r["change"] not in CHANGES or r["turn"] not in TURNS or not isinstance(r["done"], bool):
        return f"card is an id, change one of {', '.join(CHANGES)}, done true or false, turn one of {', '.join(TURNS)}"
    if r["change"] == "open" and not text(r["note"]):
        return "open says in `note` what could not be settled"
    whole = r["change"] in ("add", "replace")
    if whole != isinstance(r["entry"], dict) or (whole and not (years(r["entry"].get("when")) and text(r["entry"].get("kind")) and text(r["entry"].get("zh")) and text(r["entry"].get("en")))):
        return "add and replace give `entry` whole (when, kind, zh, en at least); the others give null"
    if (r["change"] in ("extend", "fact")) != (text(r["zh"]) and text(r["en"])) or (r["change"] not in ("extend", "fact") and (r["zh"] is not None or r["en"] is not None)):
        return "extend and fact give the words in zh and en; the others give null for both"
    if (r["change"] == "add") != (r["at"] is None) or (r["at"] is not None and not text(r["at"])):
        return "at names the entry (its `when`) or the field; null for add alone"
    if r["when"] is not None and not years(r["when"]):
        return "when is a year or years as an entry writes them, or null"
    if r["plot"] is not None and not (isinstance(r["plot"], str) and P.KEY.fullmatch(r["plot"])):
        return "plot is a key (lower-case words joined by hyphens) or null"
    if r["war"] is not None and not text(r["war"]):
        return "war is a war's id or null"
    if r["echo"] is not None and not (isinstance(r["echo"], dict) and tuple(r["echo"]) == ECHO and all(text(v) for v in r["echo"].values())):
        return f"echo is null or says {', '.join(ECHO)}, in that order"
    if not text(r["evidence"]) or isinstance(r["rank"], bool) or not isinstance(r["rank"], int) or r["rank"] < 1:
        return "evidence is given in words, and rank is a whole number from 1"
    if not isinstance(r["moves"], dict) or not all(m in C.MEASURES and isinstance(n, int) and not isinstance(n, bool) and n for m, n in r["moves"].items()):
        return f"moves maps a measure ({', '.join(C.MEASURES)}) to the whole number of people it moves by; {{}} where none"
    if not isinstance(r["note"], str):
        return "note is words, or \"\""
    return None


def texts(r: dict) -> str:
    e, echo = r["entry"] or {}, r["echo"] or {}
    return "\n".join(str(v) for v in (e.get("zh"), e.get("en"), r["zh"], r["en"], echo.get("zh"), echo.get("en")) if v)


def spoken(r: dict, card: dict | None) -> tuple[int, int] | None:
    """The years a proposal speaks of: its own `when`, else its entry's, else those of the entry it names."""
    if got := years(r["when"]) or years((r["entry"] or {}).get("when")):
        return got
    i = find(card, r["at"]) if card and r["at"] and r["change"] not in FIELD else None
    return years(card["career"][i].get("when")) if isinstance(i, int) else None


def find(card: dict, at: str) -> int | str:
    """The index of the entry `at` names in the card's career, or why there is none."""
    when, _, kind = at.partition("|")
    hits = [i for i, e in enumerate(card.get("career") or []) if isinstance(e, dict) and (not when or str(e.get("when")) == when) and (not kind or e.get("kind") == kind)]
    return hits[0] if len(hits) == 1 else f"{len(hits)} entries of the career are `{at}`" if hits else f"no entry of the career is `{at}`"


def applied(card: dict, rs: list[dict]) -> dict:
    """The card with these proposals made (a copy). Only add, replace and remove change what is counted; an entry
    added goes after the last that starts no later."""
    out = copy.deepcopy(card)
    career = out.setdefault("career", [])
    gone = []
    for r in rs:
        if r["change"] in ("replace", "remove"):
            i = find(card, r["at"])
            if isinstance(i, int):
                gone.append((card["career"][i], copy.deepcopy(r["entry"]) if r["change"] == "replace" else None))
    for old, new in gone:
        i = next(i for i, e in enumerate(career) if e == old)
        career[i:i + 1] = [new] if new else []
    for r in rs:
        if r["change"] == "add":
            start = C._ym(C.WHEN.match(r["entry"]["when"]).group(1))
            after = [i for i, e in enumerate(career) if (m := C.WHEN.match(str(e.get("when", "")))) and not C._after(C._ym(m.group(1)), start)]
            career.insert(after[-1] + 1 if after else 0, copy.deepcopy(r["entry"]))
    return out


def _links(r: dict) -> set[str]:
    out = {m.group(1) for m in C.LINK.finditer(texts(r))} | {r["card"]}
    out |= {v for v in (r["war"], (r["echo"] or {}).get("card")) if v}
    return out | {v for k in ("body", "abroad") if isinstance(v := (r["entry"] or {}).get(k), str) and ID.fullmatch(v)}


def _plot(r: dict, ctx: Ctx, state: str | None, first: dict[str, int], n: int) -> list[str]:
    wars = {i for i in _links(r) if i in ctx.wars}
    here = lambda p: p["scope"] == "all" or p["scope"] == state or p["scope"] in wars  # noqa: E731
    out, text = [], texts(r).lower()
    if r["plot"] in ctx.plots and here(p := ctx.plots[r["plot"]]):
        out.append(f"the plot `{r['plot']}` is used ({p['what']}; on {', '.join(p['on'][:3])})")
    for key, p in ctx.plots.items():
        if key != r["plot"] and here(p) and (hit := [w for w in p["words"] if w.lower() in text]):
            out.append(f"its words hold `{hit[0]}`, which the register lists for the used plot `{key}` ({p['what']})")
    if r["plot"] and first.get(r["plot"], n) != n:
        out.append(f"the plot `{r['plot']}` is also that of line {first[r['plot']]} of this file, which its reader ranks no lower")
    return out


def _honour(r: dict, card: dict | None, when: tuple[int, int] | None) -> list[str]:
    e = r["entry"] or {}
    fall = r["turn"] in FALLS or e.get("kind") in ("removed", "detained") or e.get("step") == "down"
    if not card or not when or r["change"] == "remove":
        return []
    out = []
    if fall:
        span = range(when[0], (when[1] if r["turn"] in HELD or e.get("kind") == "detained" else when[0]) + 1)
        got = sorted({y for h in card.get("honours") or [] if isinstance(h, dict) for y in [*(h.get("years") or []), *(h.get("grade_years") or [])] if y in span})
        out += [f"a fall ({r['turn'] if r['turn'] in FALLS else e.get('kind') if e.get('kind') in ('removed', 'detained') else 'step down'}) in {y}, "
                f"the year of an honour on the card: honoured and reproved in one year wants a reason or another year" for y in got]
    if r["turn"] == "honour":
        for f in C.entries(card):
            if (f.kind in ("removed", "detained") or f.get("step") == "down") and f.ok and f.start <= when[0] <= (f.end if f.kind == "detained" else f.start):
                out.append(f"an honour in {when[0]}, the year of a fall the career states ({f.kind}{', step down' if f.get('step') == 'down' else ''}, {f.get('when')})")
    return out


def _war(r: dict, ctx: Ctx, card: dict | None, when: tuple[int, int] | None) -> list[str]:
    out = []
    state = str(card.get("state")) if card else None
    sides = lambda w: {s for side in w.get("sides") or [] if isinstance(side, dict) for s in side.get("states") or []}  # noqa: E731
    span = lambda w: (a[0], b[1]) if (a := years(w.get("start"))) and (b := years(w.get("end") or C.NOW_WORD) or (C.now(), C.now())) else None  # noqa: E731
    for wid in sorted({i for i in _links(r) if i in ctx.wars}):
        if not when or not (mine := span(ctx.wars[wid])):
            continue
        if not C.years_meet(*when, *mine):
            out.append(f"it links {wid} ({mine[0]}–{mine[1]}) and speaks of {when[0]}{'' if when[0] == when[1] else '–' + str(when[1])}: the years do not meet")
            continue
        party = state in sides(ctx.wars[wid])
        also = sorted(o for o, w in ctx.wars.items() if o != wid and (s := span(w)) and C.years_meet(*when, *s) and (not party or state in sides(w)))
        if also:
            out.append(f"it links {wid}, and by its years ({when[0]}{'' if when[0] == when[1] else '–' + str(when[1])}) {len(also)} other war{'s' if len(also) > 1 else ''} "
                       f"fit{'' if len(also) > 1 else 's'} as well ({', '.join(also)}" + (", which the person's state also fought" if party else "; the person's state is a side of none named")
                       + "): which war it was is stated on a card, not inferred")
    return out


def _bands(rs: list[tuple[int, dict]], ctx: Ctx, only: set[str] | None) -> tuple[dict[int, list[str]], int, list[str]]:
    """({line: flags}, how many records went uncounted because their state is not counted here, a line per state).
    A record that is `done` is in the files already, and so in the counts as they stand: it is not made again."""
    flags: dict[int, list[str]] = {}
    unseen, said = 0, []
    by_state: dict[str, list[tuple[int, dict]]] = {}
    for n, r in rs:
        if (card := ctx.people.get(r["card"])) and (r["done"] or r["change"] in ("add", *FIELD) or isinstance(find(card, r["at"]), int)):
            by_state.setdefault(str(card.get("state")), []).append((n, r))
    out_of = lambda row: not row[2] <= row[0] <= row[3] and "not held" not in row[4]  # noqa: E731
    show = lambda label, was, row: f"{label}: {was[0]:g} of {was[1]:,} → {row[0]:g} of {row[1]:,} (held to {row[2]:g}–{row[3]:g})"  # noqa: E731
    for state, mine in sorted(by_state.items()):
        if only is not None and state not in only:
            continue
        structural = [(n, r) for n, r in mine if r["change"] in ("add", "replace", "remove") and not r["done"]]
        before = ctx.bands(state, [])
        if before is None:
            unseen += len(mine)
            said.append(f"{state}: not counted here (some of its people have private cards): {len(mine)} records went without the screening of bands")
            continue
        moved_by: dict[int, dict[str, tuple]] = {}
        for n, r in structural:
            after = ctx.bands(state, [applied(ctx.people[r["card"]], [r])])
            moved = {label: (before[label], row) for label, row in after.items() if label in before and before[label][:2] != row[:2]}
            moved_by[n] = moved
            measures = {label.split(" [")[0] for label in moved if label.split(" [")[0] in C.MEASURES}
            for label, (was, row) in moved.items():
                if out_of(row) and not out_of(was):
                    flags.setdefault(n, []).append(f"alone it takes a count outside its band: {show(label, was, row)}")
            if measures != set(r["moves"]):
                flags.setdefault(n, []).append(f"it moves {', '.join(sorted(measures)) or 'no count'}, and its `moves` says {', '.join(sorted(r['moves'])) or 'none'}")
        for n, r in mine:  # a proposal that changes no entry moves no count: `moves` must say none
            if r["change"] in ("extend", *FIELD) and r["moves"]:
                flags.setdefault(n, []).append(f"it changes no entry of a career and so moves no count, and its `moves` says {', '.join(sorted(r['moves']))}")
        kept = [(n, r) for n, r in structural if n not in flags]
        cards: dict[str, list[dict]] = {}
        for _, r in kept:
            cards.setdefault(r["card"], []).append(r)
        after = ctx.bands(state, [applied(ctx.people[pid], group) for pid, group in cards.items()])
        moved = {label: (before[label], row) for label, row in after.items() if label in before and before[label][:2] != row[:2]}
        for label, (was, row) in moved.items():
            if out_of(row) and not out_of(was):
                for n, _ in kept:
                    if label in moved_by[n]:
                        flags.setdefault(n, []).append(f"with the other kept proposals of its state it takes a count outside its band: {show(label, was, row)}")
        said.append(f"{state}: {len(structural)} proposals change an entry; with the {len(kept)} not flagged for a band made, "
                    + ("no count of the state moves" if not moved else "; ".join(show(label, was, row) for label, (was, row) in moved.items())))
    return flags, unseen, said


def screen(lines: list[str], ctx: Ctx, only: set[str] | None = None) -> dict:
    """{"kept": [records], "flagged": [records with `flags`], "dropped": [(line, why)], "withheld": n, "unseen": n, "said": [...]}"""
    dropped, withheld, good = [], 0, []
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        if any(i in line for i in ctx.private):
            withheld += 1
            continue
        try:
            r = json.loads(line)
        except ValueError:
            dropped.append((n, "not a line of JSON"))
            continue
        if why := form(r):
            dropped.append((n, why))
        else:
            good.append((n, r))
    flags: dict[int, list[dict]] = {}
    add = lambda n, kind, whys: whys and flags.setdefault(n, []).extend({"flag": kind, "why": w} for w in whys)  # noqa: E731
    first: dict[str, int] = {}  # a plot → the line of the record that is best ranked among those that tell it (the first, where ranks are equal)
    for n, r in sorted(good, key=lambda x: (x[1]["rank"], x[0])):
        if r["plot"]:
            first.setdefault(r["plot"], n)
    sound = []
    for n, r in good:
        card = ctx.people.get(r["card"])
        missing = sorted(i for i in _links(r) if i not in ctx.ids)
        add(n, "id", [f"it names {i}, and there is no such card" for i in missing])
        if card and r["change"] not in FIELD and r["at"] and not (r["done"] and r["change"] == "remove") and isinstance(why := find(card, r["at"]), str):
            add(n, "id", [f"{why} ({r['card']})"])
        elif not card and r["change"] not in FIELD and r["card"] in ctx.ids:
            add(n, "id", [f"{r['card']} is no person's card, and only `fact` or `open` is said of another kind of card"])
        if n not in flags:
            sound.append((n, r))
        when = spoken(r, card)
        add(n, "plot", _plot(r, ctx, str(card.get("state")) if card else None, first, n))
        add(n, "honour", _honour(r, card, when))
        add(n, "war", _war(r, ctx, card, when))
    band, unseen, said = _bands(sound, ctx, only)
    for n, whys in band.items():
        add(n, "band", whys)
    return {"kept": [r for n, r in good if n not in flags], "flagged": [{**r, "line": n, "flags": flags[n]} for n, r in good if n in flags],
            "dropped": dropped, "withheld": withheld, "unseen": unseen, "said": said}


def main() -> int:
    import private_ids  # noqa: PLC0415
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0] + "\n\n" + RECORD, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("records", help="the records, one JSON object a line")
    ap.add_argument("--state", nargs="+", metavar="STATE", help="count the bands of these states only")
    ap.add_argument(private_ids.FLAG, action="store_true", help=private_ids.FLAG_HELP)
    args = ap.parse_args()
    path = Path(args.records)
    if not path.is_file():
        sys.exit(f"{path}: no such file")
    if bad := P.errors():
        sys.exit("the register of plots is not in form:\n  " + "\n  ".join(bad))
    private = private_ids.read()
    private_ids.filter_output()
    got = screen(path.read_text(encoding="utf-8").splitlines(), of_world(private), set(args.state) if args.state else None)
    write = lambda suffix, rows: path.with_name(path.name + suffix).write_text("".join(row + "\n" for row in rows), encoding="utf-8")  # noqa: E731
    write(".kept.jsonl", [json.dumps(r, ensure_ascii=False) for r in got["kept"]])
    write(".flagged.jsonl", [json.dumps(r, ensure_ascii=False) for r in got["flagged"]])
    gone = len(got["dropped"]) + got["withheld"]
    if gone:
        write(".dropped.txt", [f"line {n}: {why}" for n, why in got["dropped"]] + ([f"{got['withheld']} records name a person whose card is private: counted, not shown"] if got["withheld"] else []))
    total = len(got["kept"]) + len(got["flagged"]) + gone
    print(f"screen: {total} records: {len(got['kept'])} kept, {len(got['flagged'])} flagged, {gone} dropped"
          + (f" ({len(got['dropped'])} not in the format, {got['withheld']} withheld: they name a person whose card is private)" if gone else ""))
    by = {k: sum(1 for r in got["flagged"] if any(f["flag"] == k for f in r["flags"])) for k in FLAGS}
    print("flagged, by kind (a record may have several): " + ", ".join(f"{k} {n}" for k, n in by.items()))
    for line in got["said"]:
        print("bands:", line)
    for r in got["flagged"]:
        for f in r["flags"]:
            print(f"  line {r['line']} {r['card']} [{f['flag']}] {f['why']}")
    for n, why in got["dropped"]:
        print(f"  line {n} dropped: {why}")
    print(f"wrote {path.name}.kept.jsonl, {path.name}.flagged.jsonl" + (f", {path.name}.dropped.txt" if gone else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
