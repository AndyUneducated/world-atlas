"""M318, once: what the career rules need written, and the kinds of career entry that need no writer.

    .venv/bin/python pipeline/tools/migrations/m318_careers.py          # report: "N edits to make"
    .venv/bin/python pipeline/tools/migrations/m318_careers.py --write

The decisions are data, in the files beside this script:

- m318_founded.yaml   the founding year of every state-level body (`founded` on its record) and every party
                      (`founded`), each read off the cards' own text or decided (DECISIONS.md M318);
- m318_careers.yaml   `regime` (the family of a territory that is a state-level body), `nation_regime` (a state M324
                      left without one), `order_conflict` (the campaign medals: `conflict` on the order's record).

And two steps that follow rules, written here and nowhere else:

- **kinds**: an entry of a career is given its `kind` where only one reading is possible, without a writer:
    born      the first entry, dated the month of `born.date`;
    died      the last entry of someone who has died, dated the month of `died.date`;
    post      an entry whose `when` is `<since>–今` or `<since>–<until>` of exactly one row of `posts`, and the only
              entry with that `when`: it also takes that row's `body`;
    study     an entry that ends before the person is 26, stands before every entry answering a post, whose Chinese
              says 毕业 or 学位 and names no work (STUDY, NOT_STUDY below);
    retired   the last entry, running to the present, of someone who holds no post now, whose Chinese begins 退休,
              退役 or 退出现役.
  Everything else is left without a kind: the career stays untyped, counted debt (career_untyped), until a writer
  rewrites it. A career is never typed whole by this script (a typed career is held to every rule: its posts would
  lack line, tier and step).
- **wars**: an entry that names a conflict of the atlas in words is given the link instead, where that is
  unambiguous: its Chinese holds the conflict's Chinese name (or an alias) once, its English the English name (or
  an alias) once, no other conflict is named in it, and the entry's years meet the war's. The article stays in the
  sentence ("after the [[cfl_…]]"): a conflict's name has none. What is left names a war outside its years or in
  another wording: the writers' (the script says how many entries).

Every step is done already where the data says what it would write, so on converted data the script finds nothing
to do. Each file is loaded before and after: the new file must hold exactly what the step means, or nothing is
written. The script prints file names and counts, never a record's text."""
from __future__ import annotations

import copy
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORLD = ROOT / "world"
HERE = Path(__file__).resolve().parent
LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
RECORD = re.compile(r"^( *)- id: ['\"]?([a-z]+[_:][0-9A-Za-z]+)['\"]?[ \t]*(#.*)?$", re.M)
ENTRY = re.compile(r'^(      - \{when: "[^"]+")(, .*\})\s*$')
NOW_WORD = "今"
WORLD_NOW = 2050
STUDY = re.compile(r"毕业|学位")
NOT_STUDY = re.compile(r"任|工作|当|做|服役|入伍|参军")
RETIRED = re.compile(r"^(退休|退役|退出现役)")
STUDY_BEFORE_AGE = 26


def load(text: str):
    return yaml.load(text, Loader=LOADER)  # noqa: S506 (a safe loader)


def data(name: str) -> dict:
    return load((HERE / name).read_text(encoding="utf-8")) or {}


# ---- a key written on a record ------------------------------------------------------------------------------------------

def records(text: str) -> dict[str, tuple[int, int, int]]:
    """id → (start of its `- id:` line, end of that line, the column of its dash) for each block record of a file."""
    return {m.group(2): (m.start(), m.end(), len(m.group(1))) for m in RECORD.finditer(text)}


def _find(node, rid: str):
    """The record with this id anywhere in loaded data."""
    if isinstance(node, dict):
        if node.get("id") == rid:
            return node
        node = list(node.values())
    if isinstance(node, list):
        for x in node:
            if (got := _find(x, rid)) is not None:
                return got
    return None


def set_keys(path: Path, wanted: dict[str, dict], under: str | None, write: bool) -> int:
    """Write `key: value` on the records of one file that lack it: wanted = {record id: {key: value}}; `under`: inside
    this block of the record (nation) instead of on the record itself. Returns how many keys were written."""
    old = path.read_text(encoding="utf-8")
    was = load(old)
    spans = records(old)
    edits, want = [], copy.deepcopy(was)
    for rid, keys in wanted.items():
        if rid not in spans:
            continue
        rec, target = _find(was, rid), _find(want, rid)
        holder = rec.get(under) if under else rec
        if not isinstance(holder, dict):
            sys.exit(f"{path.name}: {rid} has no {under} block; nothing written")
        start, end, depth = spans[rid]
        at, indent = end, " " * (depth + 2)
        if under:
            m = re.compile(rf"^{indent}{under}:[ \t]*\n( +)", re.M).search(old, end)
            nxt = RECORD.search(old, end)
            if not m or (nxt and m.start() > nxt.start()):
                sys.exit(f"{path.name}: {rid}: its {under} block is not written as a block; nothing written")
            at, indent = m.start(1) - 1, m.group(1)
        for key, value in keys.items():
            if holder.get(key) == value:
                continue
            if key in holder:
                sys.exit(f"{path.name}: {rid} states another {key}; nothing written")
            edits.append((at, f"\n{indent}{key}: {value}"))
            (target[under] if under else target)[key] = value
    new = old
    for at, line in sorted(edits, reverse=True):
        new = new[:at] + line + new[at:]
    if edits and load(new) != want:
        sys.exit(f"{path.relative_to(ROOT)}: the edited file would not hold what the migration means; nothing written")
    if edits and write:
        path.write_text(new, encoding="utf-8")
    return len(edits)


# ---- kinds and wars -----------------------------------------------------------------------------------------------------

def _month(day) -> str:
    return str(day)[:7].replace("-", ".")


def _years(when: str) -> tuple[int, int] | None:
    m = re.match(rf"^(\d{{4}})(?:\.\d\d)?(?:–(\d{{4}}|{NOW_WORD})(?:\.\d\d)?)?$", when)
    if not m:
        return None
    a = int(m.group(1))
    return a, a if m.group(2) is None else WORLD_NOW if m.group(2) == NOW_WORD else int(m.group(2))


def kinds_of(card: dict) -> dict[int, dict]:
    """entry index → {kind, body?} for the entries of one career that this script may type (the rules of the
    module's account). Entries that say what they are already are left alone."""
    career = [c for c in card.get("career") or [] if isinstance(c, dict)]
    born, died = card.get("born") or {}, card.get("died") or {}
    rows = [r for r in card.get("posts") or [] if isinstance(r, dict)]
    spans = Counter(f"{r.get('since')}–{r['until'] if r.get('until') is not None else NOW_WORD}" for r in rows)
    whens = Counter(str(c.get("when")) for c in career)
    out: dict[int, dict] = {}
    if not career or not re.match(r"\d{4}", str(born.get("date", ""))):
        return out
    by = int(str(born["date"])[:4])
    if str(career[0].get("when")) == _month(born["date"]):
        out[0] = {"kind": "born"}
    if died.get("date") and len(career) > 1 and str(career[-1].get("when")) == _month(died["date"]):
        out[len(career) - 1] = {"kind": "died"}
    first_post = None
    for i, c in enumerate(career):
        when = str(c.get("when"))
        if i not in out and spans.get(when) == 1 and whens[when] == 1:
            row = next(r for r in rows if f"{r.get('since')}–{r['until'] if r.get('until') is not None else NOW_WORD}" == when)
            out[i] = {"kind": "post", "body": row["body"]}
            first_post = i if first_post is None else first_post
    for i, c in enumerate(career):
        zh, span = str(c.get("zh", "")), _years(str(c.get("when")))
        if i in out or span is None:
            continue
        if span[1] - by < STUDY_BEFORE_AGE and (first_post is None or i < first_post) and STUDY.search(zh) and not NOT_STUDY.search(zh):
            out[i] = {"kind": "study"}
    i = len(career) - 1
    if i not in out and str(career[i].get("when")).endswith(f"–{NOW_WORD}") and all(r.get("until") is not None for r in rows) and RETIRED.match(str(career[i].get("zh", ""))):
        out[i] = {"kind": "retired"}
    out = {i: v for i, v in out.items() if not career[i].get("kind")}
    # never a whole career: a typed career is held to every rule, and these posts say no line, tier or step
    if all(c.get("kind") or i in out for i, c in enumerate(career)) and out:
        del out[max(out)]
    return out


class Wars:
    def __init__(self):
        rows = (load((WORLD / "conflicts.yaml").read_text(encoding="utf-8")) or {}).get("conflicts") or []
        self.wars = []
        for c in rows:
            al = c.get("aliases") or {}
            zh = sorted({c["names"]["zh"], *(al.get("zh") or [])}, key=len, reverse=True)
            en = sorted({c["names"]["en"], *(al.get("en") or [])}, key=len, reverse=True)
            en_pat = "|".join(map(re.escape, en))  # a conflict's name carries no article (atlas/careers.py war_name_errors): the sentence keeps its own
            a = int(str(c["start"])[:4])
            b = int(str(c["end"])[:4]) if c.get("end") is not None else WORLD_NOW
            self.wars.append((c["id"], re.compile("|".join(map(re.escape, zh))), re.compile(rf"(?<![A-Za-z-])(?:{en_pat})(?![A-Za-z-])"), a, b))
        self.left = Counter()

    def linked(self, c: dict) -> tuple[str, str] | None:
        """The entry's (zh, en) with the one war it names in words linked; None where it names none, or not unambiguously."""
        zh, en, span = c.get("zh"), c.get("en"), _years(str(c.get("when")))
        if not isinstance(zh, str) or not isinstance(en, str):
            return None
        named = [(cid, z, e, a, b) for cid, z, e, a, b in self.wars if z.search(zh) or e.search(en)]
        if not named:
            return None
        if len(named) > 1:
            self.left["names two wars"] += 1
            return None
        cid, z, e, a, b = named[0]
        if len(z.findall(zh)) != 1 or len(e.findall(en)) != 1:
            self.left["not once in each language"] += 1
            return None
        if span is None or not (span[0] <= b and a <= span[1]):
            self.left["outside the war's years"] += 1
            return None
        return z.sub(f"[[{cid}]]", zh), e.sub(f"[[{cid}]]", en)


def _entry_text(line: str, tag: dict | None, texts: tuple[str, str, str, str] | None) -> str | None:
    """One career line with a kind (and body) written after its `when`, and its zh and en replaced. None if the
    line is not the plain one-line form, or the text is not found in it as written."""
    m = ENTRY.match(line)
    if not m:
        return None
    head, rest = m.group(1), m.group(2)
    if texts:
        zh_old, zh_new, en_old, en_new = texts
        if rest.count(zh_old) != 1 or rest.count(en_old) != 1:
            return None
        rest = rest.replace(zh_old, zh_new).replace(en_old, en_new)
    if tag:
        head += f", kind: {tag['kind']}"
        if "body" in tag:  # the keys in the order the brief gives them: when, kind, …, body, …, zh, en
            if not rest.startswith(", zh: "):
                return None
            rest = f", body: {tag['body']}" + rest
    return head + rest + "\n"


def careers(path: Path, wars: Wars, write: bool) -> Counter:
    """The kinds and the war links of one file of person cards. Counts by what was written."""
    old = path.read_text(encoding="utf-8")
    doc = load(old) or {}
    cards = {str(c.get("id")): c for c in doc.get("cards") or [] if isinstance(c, dict)}
    want = copy.deepcopy(doc)
    wanted = {str(c.get("id")): c for c in want.get("cards") or [] if isinstance(c, dict)}
    done: Counter = Counter()
    lines = old.splitlines(keepends=True)
    cur, k, inside, at = None, 0, False, {}
    for n, line in enumerate(lines):  # where each card's career entries stand: (card, index) → line
        if m := re.match(r"^  - id: (\S+)", line):
            cur, inside = m.group(1), False
        elif re.match(r"^    career:\s*$", line):
            inside, k = True, 0
        elif inside and line.startswith("      - "):
            at[(cur, k)] = n
            k += 1
        elif inside and not line.startswith("       "):
            inside = False
    for pid, card in cards.items():
        career = card.get("career") or []
        if sum(1 for (c, _) in at if c == pid) != len(career):
            done["careers not in the one-line form (left)"] += 1
            continue
        tags = kinds_of(card)
        for i, c in enumerate(career):
            if not isinstance(c, dict):
                continue
            tag, link = tags.get(i), wars.linked(c)
            if not tag and not link:
                continue
            texts = (c["zh"], link[0], c["en"], link[1]) if link else None
            new = _entry_text(lines[at[(pid, i)]], tag, texts)
            if new is None:
                done["entries not in the one-line form (left)"] += 1
                continue
            lines[at[(pid, i)]] = new
            target = wanted[pid]["career"][i]
            if tag:
                target.update(tag)
                done[f"kind: {tag['kind']}"] += 1
            if link:
                target["zh"], target["en"] = link
                done["war linked"] += 1
    new = "".join(lines)
    if new != old:
        if load(new) != want:
            sys.exit(f"{path.relative_to(ROOT)}: the edited file would not hold what the migration means; nothing written")
        if write:
            path.write_text(new, encoding="utf-8")
    return done


def main() -> None:
    write = "--write" in sys.argv
    counts: Counter = Counter()
    founded, more = data("m318_founded.yaml"), data("m318_careers.yaml")
    states = {sid: {"founded": row["founded"]} for sid, row in (founded.get("states") or {}).items()}
    for sid, regime in (more.get("regime") or {}).items():
        states.setdefault(sid, {})["regime"] = regime
    for path in [*sorted((WORLD / "divisions").glob("*.yaml")), WORLD / "registry" / "countries.yaml"]:
        counts["a state's founding year or a territory's regime"] += set_keys(path, states, None, write)
        counts["a state's regime"] += set_keys(path, {sid: {"regime": r} for sid, r in (more.get("nation_regime") or {}).items()}, "nation", write)
    counts["a party's founding year"] += set_keys(WORLD / "politics.yaml", {pid: {"founded": row["founded"]} for pid, row in (founded.get("parties") or {}).items()}, None, write)
    for path in sorted((WORLD / "people" / "orders").glob("*.yaml")):
        counts["an order's war"] += set_keys(path, {oid: {"conflict": cid} for oid, cid in (more.get("order_conflict") or {}).items()}, None, write)
    wars = Wars()
    for path in sorted((WORLD / "people" / "cards").glob("*.yaml")):
        counts.update(careers(path, wars, write))
    total = sum(n for what, n in counts.items() if not what.endswith("(left)"))
    for what, n in sorted(counts.items()):
        if n:
            print(f"  {n:6d}  {what}")
    for what, n in sorted(wars.left.items()):
        print(f"  {n:6d}  entries that name a war in words and are left to the writers: {what}")
    print(f"{total} edits {'made' if write else 'to make'}")


if __name__ == "__main__":
    main()
