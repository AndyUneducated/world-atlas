"""M315, once: whether a rank is honorary, former or an enlisted grade is a field of the person's record.

Until M315 atlas/military.py read it from the rank's words with two regular expressions (kept below, and nowhere
else): a member of a force's staff whose rank matched one was not held to the officers' ladder of their state. The
record now says so itself:

    rank: {zh: 上将（荣誉军衔）, en: General (honorary)}
    rank_standing: honorary        # honorary | former | enlisted

- honorary, former: every card whose rank carries the note （荣誉军衔）, （名誉军衔） or （原衔）.
- enlisted: the members of a staff whose grade the old expression excused and whose rank is on no ladder of their
  state; and on that state's armed forces `enlisted_ranks`, the grades those ranks are of (军士长, 准尉), which the
  build holds an enlisted standing to. Who is on a staff, and the ladders, are the build's; the ids were taken from the build of 39918ac6 with
  --derive and are kept in m315_ranks_enlisted.json, so that the script needs no build to run again.

    .venv/bin/python pipeline/tools/migrations/m315_ranks.py           # report
    .venv/bin/python pipeline/tools/migrations/m315_ranks.py --write   # edit world/people/cards/*.yaml

Prints file names and counts only. On converted data it finds nothing to do."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m313_lib import ROOT, WORLD, rewrite  # noqa: E402
from m315_states import key_of, line_end, records  # noqa: E402

HONORARY = re.compile(r"（(荣誉|名誉)军衔）|（原衔）")  # military.py, until M315
ENLISTED = re.compile(r"军士|士官|准尉|Sergeant|Petty Officer|Warrant Officer|Sergeant Major|Master Chief")  # military.py, until M315
KEPT = Path(__file__).with_name("m315_ranks_enlisted.json")


# the enlisted grades the excused ranks are of, by the word each bears (the first that fits): what a state's forces
# list as `enlisted_ranks`, so that the field is held to something (the full enlisted ladders are for an author)
GRADES = (("军士长", "Sergeant Major"), ("准尉", "Warrant Officer"), ("士官", "Non-commissioned Officer"), ("军士", "Sergeant"))


def derive(built: Path) -> dict:
    """The staff whose enlisted grade the old rule excused and no ladder of their state bears, from a build's cards,
    and for each state the grades among GRADES that those ranks are of."""
    ents = json.loads(built.read_text(encoding="utf-8"))
    ladders: dict[str, list[str]] = {}
    for e in ents.values():
        if e.get("kind") == "force":
            ladders.setdefault(e["state"], []).extend(r["zh"] for r in e["force"].get("ranks") or [])
    out, grades = [], {}
    for p in ents.values():
        rank = (p.get("person") or {}).get("rank") if p.get("kind") == "person" else None
        if not rank or HONORARY.search(rank["zh"]) or not ENLISTED.search(rank["zh"] + " " + rank["en"]):
            continue
        staff = [r for r in p.get("roles") or [] if r.get("role") == "staff"]
        off = [ents[r["at"]]["state"] for r in staff if not any(x in rank["zh"] for x in ladders.get(ents[r["at"]]["state"], []))]
        if off:
            out.append(p["id"])
            word = next(zh for zh, _en in GRADES if zh in rank["zh"])
            for st in off:
                grades.setdefault(st, set()).add(word)
    return {"ids": sorted(out), "grades": {st: [zh for zh, _en in GRADES if zh in ws] for st, ws in sorted(grades.items())}}


def standing(card: dict, enlisted: set[str]) -> str | None:
    zh = ((card.get("rank") or {}).get("zh") or "") if isinstance(card.get("rank"), dict) else ""
    if m := HONORARY.search(zh):
        return "former" if m.group(0) == "（原衔）" else "honorary"
    return "enlisted" if card.get("id") in enlisted else None


def main() -> None:
    if "--derive" in sys.argv:
        kept = derive(Path(sys.argv[sys.argv.index("--derive") + 1]))
        KEPT.write_text(json.dumps(kept, indent=0, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{len(kept['ids'])} ids and the grades of {len(kept['grades'])} states kept in {KEPT.name}")
        return
    write = "--write" in sys.argv
    kept = json.loads(KEPT.read_text(encoding="utf-8"))
    enlisted, grades = set(kept["ids"]), kept["grades"]
    total = 0

    # each state's enlisted grades, on the first of its forces that has a ladder (its armed forces)
    en = dict(GRADES)
    done: set[str] = set()

    def ladder(f: dict) -> list | None:
        """The enlisted grades to write on a force record: its state's, on the first record of the state with `ranks`."""
        st = f.get("state")
        if st in grades and "ranks" in f and "enlisted_ranks" not in f and st not in done:
            done.add(st)
            return [{"zh": zh, "en": en[zh]} for zh in grades[st]]
        return None

    have = {f.get("state") for p in sorted((WORLD / "military").glob("*.yaml")) for f in (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("forces") or [] if "enlisted_ranks" in f}
    done |= have

    def force_edits(root, text):
        out = []
        for rec, f in zip(records(root, "forces"), yaml.safe_load(text).get("forces") or []):
            if (rows := ladder(f)) is not None:
                k, v = key_of(rec, "ranks")
                # after the ladder: a block list ends where the next key's line begins, a flow list on its own line
                at = line_end(text, v.end_mark.index) if v.flow_style else text.rfind("\n", 0, v.end_mark.index) + 1
                rows_text = "[" + ", ".join(f"{{zh: {r['zh']}, en: {r['en']}}}" for r in rows) + "]"
                out.append((at, at, " " * k.start_mark.column + f"enlisted_ranks: {rows_text}  # the grades its senior enlisted advisers bear (rank_standing: enlisted)\n"))
        return out

    for path in sorted((WORLD / "military").glob("*.yaml")):
        snapshot = set(done)
        def expect(old, snapshot=snapshot):
            seen = set(snapshot)
            def one(f):
                st = f.get("state")
                if st in grades and "ranks" in f and "enlisted_ranks" not in f and st not in seen:
                    seen.add(st)
                    return {**f, "enlisted_ranks": [{"zh": zh, "en": en[zh]} for zh in grades[st]]}
                return f
            return {**old, "forces": [one(f) for f in old.get("forces") or []]}
        n = rewrite(path, force_edits, expect, write)
        if n:
            print(f"{path.relative_to(ROOT)}: {n}")
        total += n

    def change(card: dict) -> dict:
        s = standing(card, enlisted)
        return {**card, "rank_standing": s} if s and "rank_standing" not in card else card

    def edits_of(root, text):
        out = []
        for rec, card in zip(records(root, "cards"), yaml.safe_load(text).get("cards") or []):
            if change(card) is card:
                continue
            k, v = key_of(rec, "rank")
            at = line_end(text, v.end_mark.index) if isinstance(v, yaml.ScalarNode) or v.flow_style else v.end_mark.index
            if text[at - 1] != "\n":
                sys.exit("a rank's value does not end its line; nothing written")
            out.append((at, at, " " * k.start_mark.column + f"rank_standing: {standing(card, enlisted)}\n"))
        return out

    for path in sorted((WORLD / "people" / "cards").glob("*.yaml")):
        n = rewrite(path, edits_of, lambda old: {**old, "cards": [change(c) for c in old.get("cards") or []]}, write)
        if n:
            print(f"{path.relative_to(ROOT)}: {n}")
        total += n
    print(f"{total} {'edits made' if write else 'edits to make (run with --write)'}")


if __name__ == "__main__":
    main()
