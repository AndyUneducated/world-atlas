"""M314, once: every honour on a person's or a force's card becomes a record, and every grade of an order gets a key.

Until M314 an honour was a sentence, 「一心团结勋章一级（集体授予，2041，…）」 / "Order of One-Heart Unity, First Class
(unit award, 2041, …)", and the build read the order, the grade and the years out of it with the longest order name
it held, the grade names and two regular expressions (atlas/orders.py as it was). From M314 the record says them
(schema/types.json Honour) and the build writes the sentence (atlas/orders.py `written`). This script reads the
sentences one last time, with the old rules, which now live only here, and writes

- into world/people/orders/*.yaml: a `key` on every grade; the grades holders' cards prove and an order lacked;
  `abroad` (its name on a foreigner's card) for every order a foreigner holds; and what m314_by_hand.json settles of
  an order: `ungraded`, `grade_style`, `inscribed`;
- into world/people/cards/*.yaml and world/military/*.yaml: each item of `honours` as a record. Nothing else in
  those files is touched.

Each record is then written out again as a sentence and compared with the sentence it came from. A line whose
sentence changes must change by a named rule of the notation (CLASSES below); a line the rules cannot read, or
that would change for no named reason, is listed, and nothing is written until m314_by_hand.json settles it.

    .venv/bin/python pipeline/tools/migrations/m314_honours.py          # report
    .venv/bin/python pipeline/tools/migrations/m314_honours.py --write  # edit the sources
        [--classes FILE]   # which class each changed sentence is of (default: in the system's temporary directory)

It prints no text of the cards in QUIET or of the people on the private list (tools/private_ids.py): their lines are
read by the same rules, unseen, and only counted. On migrated sources it reports 0 edits.
"""
from __future__ import annotations

import collections
import copy
import json
import re
import sys
import tempfile
from pathlib import Path

import yaml

import m313_lib as lib

sys.path.insert(0, str(lib.ROOT / "pipeline"))
from atlas import orders as O  # noqa: E402
from tools import private_ids  # noqa: E402

QUIET = "democratic-people-s-republic-3.yaml"
UNSEEN = private_ids.read()
HAND = json.loads(Path(__file__).with_name("m314_by_hand.json").read_text(encoding="utf-8"))
CLASSES_OUT = lib.option("--classes", Path(tempfile.gettempdir()) / "m314-honour-classes.json")

Y = r"(?:1[7-9]\d\d|20[0-5]\d)"
ZH_YEARS = re.compile(rf"{Y}(?:、{Y})*")
EN_YEARS = re.compile(rf"(?:(?<=^)|(?<=, )|(?<=; ))(?:×(\d+)[,:] )?({Y}(?:, {Y})*)(?!\d)")
FOREIGN_ZH = {"外国勋章"}
FOREIGN_EN = {"foreign", "foreign decoration", "foreign honour", "foreign order", "foreign award"}

# why a sentence may read differently once the build writes it: each a rule of the one notation (docs/names.md 第九节)
CLASSES = {
    "times": "×N stood outside the brackets, or twice, or before a colon: one form, （×N，years） / (×N, years)",
    "foreign": "a foreign order says so, 「外国勋章」 / foreign, first in the brackets, and carries its name abroad",
    "abroad": "a foreign order is written under one name abroad (the order's `abroad`), not three spellings",
    "grade": "the grade stood in the brackets or was joined another way: it follows the name as the order's grade_style says",
    "grade_name": "the grade was spelt otherwise than the order spells it",
    "bar": "a bar and its year, as the order names the bar",
    "collective": "「集体」 before the name, or a form of holding after it (旗带), is how it was conferred: it stands in the brackets",
    "suffix": "a word after the order's name that is no part of it (称号) is dropped",
    "years": "a year that is no conferral (a bar added, an event) stood in the run of years: it is part of the note",
    "join": "the parts of the brackets are joined by ，/, and in the order manner, years, note",
    "issuer": "the issuer's name stood in the brackets: it is in the name abroad",
    "order": "the sentence named an order under another's name: the record names the order it is",
    "posthumous": "「追授」 is a field of the record; the English is posthumous, not posthumously",
    "hand": "settled by hand (m314_by_hand.json `lines`)",
}


KEYS = ("order", "name", "grade", "years", "grade_years", "posthumous", "inscription", "manner", "note")  # a record's keys, as written
NTH = r"(?:[两二三四五六七八九十]|\d+)次"


def second(hid: str, hs: list, cards: dict, done: collections.Counter) -> list:
    """The second step (the review of 2026-12-30): what the first left in a record's words that is a fact.

    - a count and its years in the note (「集体，两次：2031、2046」 / "collective, twice: 2031, 2046"): the years are
      `years`, what stood before the count is how it was conferred, what stood after the years is the note;
    - a bar or device added later (「2036 加饰杠」, 「2032 年加银质宝伞饰」), on an order that m314_by_hand.json says
      adds one (`devices`: the order's own text says so): `grade` and `grade_years`;
    - a further conferral written as a record of its own with the note 「第二次」: its year joins the first record's;
    - `grade_year` → `grade_years`, a list (a bar may be added more than once);
    - the few no rule reads, by hand (`records`, by `<holder> <index>` before any is joined).
    A list it has nothing to do to comes back as it was, the same object."""
    out, changed = [], False
    for i, h in enumerate(hs):
        was = h
        if f"{hid} {i}" in HAND["records"] and h != HAND["records"][f"{hid} {i}"]:
            if hid in UNSEEN:
                sys.exit("the hand table settles no card whose text is not shown")
            h = HAND["records"][f"{hid} {i}"]
            done["by hand"] += 1
            if h is None:
                changed = True
                continue
        h = dict(h)
        if "grade_year" in h:
            h["grade_years"] = [h.pop("grade_year")]
            done["grade_year → grade_years"] += 1
        zh, en = ((h.get("note") or {}).get(l, "") for l in ("zh", "en"))
        if not h.get("years") and (m := re.fullmatch(rf"(?P<m>.*?)，?{NTH}：(?P<ys>{Y}(?:、{Y})*)(?:，(?P<rest>.+))?", zh)):
            e = re.fullmatch(rf"(?P<m>.*?),? ?(?:twice|thrice|\w+ times)[:,] (?P<ys>{Y}(?:, {Y})*)(?:, (?P<rest>.+))?", en)
            if not e or m.group("ys").split("、") != e.group("ys").split(", ") or bool(m.group("m")) != bool(e.group("m")) or bool(m.group("rest")) != bool(e.group("rest")) or "manner" in h:
                raise Unread(f"{hid} {i}: a count in the note the two languages do not give alike")
            h["years"] = [int(y) for y in m.group("ys").split("、")]
            del h["note"]
            if m.group("m"):
                h["manner"] = {"zh": m.group("m"), "en": e.group("m")}
            if m.group("rest"):
                h["note"] = {"zh": m.group("rest"), "en": e.group("rest")}
            done["count and years out of the note"] += 1
        elif h.get("order") in HAND["devices"] and "grade" not in h and (m := re.fullmatch(rf"((?:{Y})(?:、{Y}| 年和 {Y})*)(?: 年| )?各?加.+", zh)):
            h["grade"], h["grade_years"] = HAND["devices"][h["order"]]["key"], [int(y) for y in re.findall(Y, m.group(1))]
            del h["note"]
            done["device and its years out of the note"] += 1
        elif "order" in h and re.fullmatch(r"第[二三四五六七八九十]次", zh) and "manner" not in h:
            first = next((x for x in out if x.get("order") == h["order"] and x.get("grade") == h.get("grade")), None)
            if first is None:
                raise Unread(f"{hid} {i}: a further conferral with no first one on the card")
            first["years"] = sorted({*first.get("years", []), *h.get("years", [])})
            done["further conferral joined to the first"] += 1
            changed = True
            continue
        h = {k: h[k] for k in KEYS if k in h}
        changed = changed or h != was
        out.append(h if h != was else was)
    return out if changed else hs


def key_of(en: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", en.lower().replace("'", "")).strip("_")


def tail(s: str, a: str, b: str) -> tuple[str, str | None]:
    """s without its last bracket group, and that group's inside; (s, None) when s does not end in one."""
    if not s.endswith(b):
        return s, None
    depth = 0
    for i in range(len(s) - 1, -1, -1):
        if s[i] == b:
            depth += 1
        elif s[i] == a:
            depth -= 1
            if depth == 0:
                return s[:i], s[i + 1:-1]
    return s, None


class Unread(Exception):
    pass


def read(zh: str, en: str, state: str, world: dict, tags: set) -> dict:
    """One sentence as a record, by the rules the build read it by until M314 (the longest order name the line
    holds, the holder's own state's first), and the rest by position: what stands before the years in the brackets
    is how it was conferred, what stands after is the note."""
    ents, orders, by_len = world["entities"], world["orders"], world["by_len"]
    hits = [o for o in by_len if o["names"]["zh"] in zh]
    if not hits:
        head, inner = tail(zh, "（", "）")
        ehead, einner = tail(en, "(", ")")
        rec = {"name": {"zh": head, "en": ehead.rstrip()}}
        if inner is None:
            return rec
        return {**rec, **brackets(inner, einner or "", None, None, False, tags, named=True)}
    top = [o for o in hits if len(o["names"]["zh"]) == len(hits[0]["names"]["zh"])]
    old = max(hits, key=lambda o: (len(o["names"]["zh"]), o["order"]["issuer"] == state))
    pre_of = lambda o: zh[:zh.index(o["names"]["zh"])]  # noqa: E731
    names_issuer = lambda o: pre_of(o) and pre_of(o) in ((ents[o["order"]["issuer"]].get("short_names") or {}).get("zh"), ents[o["order"]["issuer"]]["names"]["zh"])  # noqa: E731
    o = next((x for x in top if names_issuer(x)), None) or next((x for x in top if O.at_home(ents, x["order"]["issuer"], state)), None) or old
    if o is not old:
        tags.add("order")
    foreign = not O.at_home(ents, o["order"]["issuer"], state)
    pre, rest = pre_of(o), zh[zh.index(o["names"]["zh"]) + len(o["names"]["zh"]):]
    rec: dict = {"order": o["id"]}
    manner = None
    if pre:
        if foreign and names_issuer(o):
            pass
        elif (rule := (HAND["prefix"].get(o["id"]) or {}).get(pre)) is not None:
            manner = rule.get("manner")
            tags.add("collective")
        else:
            raise Unread(f"{pre!r} stands before the order's name")
    if o["order"].get("inscribed") and (m := re.match(r"「([^」]+)」", rest)):
        if not (em := re.search(r" '(.+)' \(|'(.+)'$", en)):
            raise Unread("an inscribed award without its words in English")
        rec["inscription"] = {"zh": m.group(1), "en": em.group(1) or em.group(2)}
        rest = rest[m.end():]
    gs = sorted(o["order"].get("grades") or [], key=lambda g: -len(g["zh"]))
    if g := next((g for g in gs if rest.startswith(g["zh"])), None):
        rec["grade"] = g["key"]
        rest = rest[len(g["zh"]):]
    if m := re.match(r" ×(\d+)", rest):
        tags.add("times")
        rest = rest[m.end():]
    extra, inner = tail(rest, "（", "）")
    if m := re.fullmatch(r"(.*) ×\d+", extra):
        tags.add("times")
        extra = m.group(1)
    if extra:
        if (rule := (HAND["suffix"].get(o["id"]) or {}).get(extra)) is None:
            raise Unread(f"{extra!r} stands after the order's name and is no grade of it")
        if "manner" in rule:
            manner = rule["manner"]
            tags.add("collective")
        else:
            tags.add("suffix")
    ehead, einner = tail(en, "(", ")")
    if inner is not None:
        rec.update(brackets(inner, einner or "", o, ents[o["order"]["issuer"]], foreign, tags, grade=rec.get("grade")))
    if manner:
        if "manner" in rec:
            raise Unread("two ways of conferring")
        rec = {**rec, "manner": manner}
    return {k: rec[k] for k in KEYS if k in rec}


def brackets(inner: str, einner: str, o: dict | None, issuer: dict | None, foreign: bool, tags: set, grade: str | None = None, named: bool = False) -> dict:
    out: dict = {}
    gs = {g["zh"]: g for g in (o["order"].get("grades") or [])} if o else {}
    device = bool(o) and o["order"].get("grade_style") == O.DEVICE
    issuer_names = {x for k in ("names", "short_names") for x in ((issuer or {}).get(k) or {}).values()} if issuer else set()
    before, after, years, seen_years = [], [], None, False
    em = None
    if re.search(rf"{Y},? and {Y}", einner):  # "2031, 2036 and 2043": the years are a list
        einner = re.sub(rf"({Y}),? and (?={Y})", r"\1, ", einner)
        tags.add("join")
    for m in EN_YEARS.finditer(einner):
        em = m
        break
    en_years = [int(y) for y in em.group(2).split(", ")] if em else []
    if "；" in inner:
        tags.add("join")
    for t in inner.replace("；", "，").split("，"):
        if t in FOREIGN_ZH and not named:
            if not foreign:
                raise Unread("called foreign, and its issuer is the holder's own")
        elif re.fullmatch(r"×\d+", t):
            pass
        elif ZH_YEARS.fullmatch(t) and not seen_years:
            years, seen_years = [int(y) for y in t.split("、")], True
        elif t in gs and (grade is None or grade == gs[t]["key"]):
            out["grade"] = grade = gs[t]["key"]
            if not device:
                tags.add("grade")
        elif device and (m := re.fullmatch(rf"(.+) ({Y})", t)) and m.group(1) in gs:
            out["grade"], out["grade_years"] = gs[m.group(1)]["key"], [int(m.group(2))]
        elif t in issuer_names and foreign:
            tags.add("issuer")
        elif not seen_years and (m := ZH_YEARS.match(t)) and en_years and [int(y) for y in m.group(0).split("、")][:len(en_years)] == en_years:
            # a run of years with words after it: the years the English gives are the conferrals; the rest is the
            # note, or (「2033 年首批授予」 where the English puts it first) how it was conferred
            years, seen_years = en_years, True
            rest = t[len("、".join(str(y) for y in en_years)):].lstrip("、 ")
            if rest.startswith("年") and not before and em.start() > 0:
                before.append(rest[1:].strip())
            else:
                after.append(rest[1:].strip() if rest.startswith("年") else rest)
            tags.add("years")
        else:
            (after if seen_years else before).append(t)
    if device and "grade" in out and "grade_years" not in out:
        if not years or len(years) != 1:
            raise Unread("a bar without the one year it was added")
        out["grade_years"], years = years, None
    if years is not None:
        if sorted(set(years)) != years:
            raise Unread("years out of order or twice")
        if en_years != years:
            raise Unread("the two languages give different years")
        out["years"] = years
    if not seen_years:  # no year: nothing says which part is the manner; it is all the note
        before, after = [], before
    # the English: what stands before its run of years, and after
    eb, ea = [], []
    if before or after:
        if em and seen_years:
            eb = [x for x in re.split(r", ", einner[:em.start()].rstrip(", ;")) if x]
            ea = [einner[em.end():].lstrip(",;: ")] if einner[em.end():].strip(",;: ") else []
            if em.group(1) and einner[em.start():].startswith(f"×{em.group(1)}:"):
                tags.add("times")
            if re.match(r"\s*;", einner[em.end():]) or einner[:em.start()].rstrip().endswith(";"):
                tags.add("join")
        elif not seen_years:
            ea = [einner] if einner else []
        else:
            raise Unread("the English gives no years")
        drop = FOREIGN_EN | {x.lower() for x in issuer_names} if foreign else set()
        if foreign and any(x.lower() in drop and x.lower() not in FOREIGN_EN for x in eb):
            tags.add("issuer")
        eb = [x for x in eb if x.lower() not in drop]
        egs = {g["en"].lower() for g in gs.values()}
        if eb and eb[0].lower() in egs:
            eb = eb[1:]
        if ea and (m := re.match(r"([^,;]+)(?:[,;] |$)", ea[0])) and m.group(1).lower() in egs and "grade" in out:
            ea = [ea[0][m.end():]] if ea[0][m.end():] else []
        if bool(before) != bool(eb) or bool(after) != bool(ea):
            raise Unread("the two languages do not have the same parts in the brackets")
    if after == ["追授"] and not named:  # a fact of the award, not a remark: the record says it
        out["posthumous"], after = True, []
        if ea != ["posthumous"]:
            tags.add("posthumous")
    if before:
        out["manner"] = {"zh": "，".join(before), "en": ", ".join(eb)}
    if after:
        out["note"] = {"zh": "，".join(after), "en": ", ".join(ea)}
    return out


def flow(v) -> str:
    """A value as YAML on one line, in the files' own style."""
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}: {flow(x)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(flow(x) for x in v) + "]"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str) and re.fullmatch(r"[a-z][a-z0-9_]*", v) and v not in ("true", "false", "null", "yes", "no", "on", "off", "y", "n"):
        return v
    return json.dumps(v, ensure_ascii=False)


def plain(w: dict, lang: str, orders: dict) -> str:
    """A written honour as the reader sees it: the link as the order's name."""
    return re.sub(r"\[\[(ord_\w+)\]\]", lambda m: orders[m.group(1)]["names"][lang], O.sentence(w, lang))


def main() -> None:
    write = "--write" in sys.argv
    ents = json.loads((lib.ROOT / "public" / "data" / "entities.json").read_text(encoding="utf-8"))
    order_files = lib.sources("people/orders/*.yaml")
    holder_files = lib.sources("people/cards/*.yaml", "military/*.yaml")

    # ---- the orders as they will be: keys on the grades, and what the hand table settles of each order
    src = {p: yaml.safe_load(p.read_text(encoding="utf-8")) or {} for p in order_files}
    new_orders: dict[str, dict] = {}
    for data in src.values():
        for o in data.get("orders") or []:
            o = copy.deepcopy(o)
            for g in HAND["grades"].get(o["id"], []):
                if not any(x["en"] == g["en"] for x in o.get("grades") or []):
                    at = g.get("at", len(o.get("grades") or []))
                    o.setdefault("grades", []).insert(at, {k: g[k] for k in ("key", "zh", "en")})
            for g in o.get("grades") or []:
                g.setdefault("key", key_of(g["en"]))
            o["grades"] = [{"key": g["key"], "zh": g["zh"], "en": g["en"]} for g in o.get("grades") or []] if o.get("grades") else None
            if o["grades"] is None:
                del o["grades"]
            if (d := HAND["devices"].get(o["id"])) and not o.get("grades"):  # the device its own text says is added later
                o["grades"], o["grade_style"], o["ungraded"] = [{k: d[k] for k in ("key", "zh", "en")}], O.DEVICE, d["ungraded"]
            for k in ("grade_style", "abroad"):
                if o["id"] in HAND[k]:
                    o.setdefault(k, HAND[k][o["id"]])
            if o["id"] in HAND["ungraded"]:
                o["ungraded"] = HAND["ungraded"][o["id"]]  # what it is called and who may hold it so
            if o["id"] in HAND["inscribed"]:
                o.setdefault("inscribed", True)
            new_orders[o["id"]] = o
    as_card = lambda o: {"id": o["id"], "names": o["names"], "order": o}  # noqa: E731
    cards = {i: as_card(o) for i, o in new_orders.items()}
    world = {"entities": ents, "orders": cards, "by_len": sorted(cards.values(), key=lambda o: -len(o["names"]["zh"]))}

    # ---- read every sentence
    records: dict[tuple[str, int], dict] = {}
    tags_of: dict[tuple[str, int], set] = {}
    olds: dict[tuple[str, int], dict] = {}
    unread: list[tuple[bool, str]] = []
    states: dict[str, str] = {}
    hidden_ids: set[str] = set(UNSEEN)
    for path in holder_files:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for rec in (data.get("cards") or []) + (data.get("forces") or []):
            hidden = path.name == QUIET or rec["id"] in UNSEEN
            if hidden:
                hidden_ids.add(rec["id"])
            states[rec["id"]] = rec.get("state")
            for i, h in enumerate(rec.get("honours") or []):
                if "zh" not in h:
                    continue  # a record already
                k = (rec["id"], i)
                olds[k], tags = h, set()
                try:
                    if (by_hand := HAND["lines"].get(f"{rec['id']} {i}")) is not None:
                        if hidden:
                            sys.exit("the hand table settles lines by rule only for cards whose text is not shown")
                        records[k], tags = by_hand, {"hand"}
                    else:
                        records[k] = read(h["zh"], h["en"], rec.get("state"), world, tags)
                    tags_of[k] = tags
                except Unread as e:
                    unread.append((hidden, f"{rec['id']} {i}: {e}: {h['zh']} | {h['en']}"))

    # ---- what each order a foreigner holds is called abroad: the spelling most of their cards used; where none
    # carried the issuer's name, the issuer's short name with the order's (the English by hand where it needs `the`)
    spellings: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for (hid, i), r in records.items():
        if "order" in r and not O.at_home(ents, cards[r["order"]]["order"]["issuer"], states[hid]):
            o, h = cards[r["order"]], olds[hid, i]
            zh_pre = h["zh"][:h["zh"].index(o["names"]["zh"])] if o["names"]["zh"] in h["zh"] else None
            en_at = h["en"].find(o["names"]["en"])
            m = re.match(r"( of (?:the )?[A-Z][\w' -]*?)(?=,| \(|$)", h["en"][en_at + len(o["names"]["en"]):]) if en_at == 0 else None
            spellings[o["id"]][(zh_pre, m.group(1) if m else None)] += 1
    made: list[str] = []
    for oid, c in spellings.items():
        o = new_orders[oid]
        if "abroad" in o:
            continue
        issuer = ents[o["issuer"]]
        short = issuer.get("short_names") or issuer["names"]
        (zh_pre, en_suf), _ = c.most_common(1)[0]
        if short["zh"] in o["names"]["zh"]:
            o["abroad"] = dict(o["names"])  # its name names its issuer already
        elif zh_pre and en_suf:
            o["abroad"] = {"zh": zh_pre + o["names"]["zh"], "en": o["names"]["en"] + en_suf}
        else:
            o["abroad"] = {"zh": short["zh"] + o["names"]["zh"], "en": f"{o['names']['en']} of {short['en']}"}
        made.append(f"{oid} {o['abroad']['zh']} / {o['abroad']['en']}  ({sum(c.values())} foreign holders)")

    # ---- write each record out again and compare
    classes: dict[str, list[str]] = {}
    counts: collections.Counter = collections.Counter()
    examples: dict[tuple, str] = {}
    for k, r in sorted(records.items()):
        hid, i = k
        o = cards.get(r.get("order"))
        foreign = o is not None and not O.at_home(ents, o["order"]["issuer"], states[hid])
        try:
            if "order" in r and "grade" in r and r["grade"] not in O.grades(o):
                raise Unread(f"grade {r['grade']} is not one of the order's")
            w = O.written(r, o, foreign)
        except (KeyError, Unread) as e:
            unread.append((hid in hidden_ids, f"{hid} {i}: cannot be written out ({e!r}): {olds[k]['zh']}"))
            continue
        tags = set(tags_of[k])
        for lang in ("zh", "en"):
            new, was = plain(w, lang, cards), olds[k][lang]
            if new == was:
                continue
            if foreign:
                tags.add("foreign" if (O.FOREIGN[lang] not in was) else "abroad")
            if "grade" in r and o["order"].get("grade_style") == O.DEVICE:
                tags.add("bar")
            elif "grade" in r and lang == "en" and O.GRADED[o["order"].get("grade_style", "class")]["en"].format(name=o["names"]["en"], grade=O.grades(o)[r["grade"]]["en"]) not in was:
                tags.add("grade" if O.grades(o)[r["grade"]]["en"] in was else "grade_name")
            if lang == "en" and "inscription" in r and was.replace(", '", " '") == new:
                tags.add("join")
            if lang == "en" and re.search(r"×\d+:", was):
                tags.add("times")
            if lang == "en" and ";" in was and new.replace(", ", "\0") == was.replace("; ", "\0").replace(", ", "\0"):
                tags.add("join")
        same = all(plain(w, l, cards) == olds[k][l] for l in ("zh", "en"))
        if not same and len(r.get("years") or []) > 1 and "×" not in olds[k]["zh"]:
            tags.add("times")
        cls = "same" if same else "+".join(sorted(tags)) or "UNEXPLAINED"
        counts[cls] += 1
        if not same:
            classes[f"{hid} {i}"] = sorted(tags)
            if cls == "UNEXPLAINED":
                unread.append((hid in hidden_ids, f"{hid} {i}: would change for no named reason: {olds[k]['zh']} | {olds[k]['en']}  →  {plain(w, 'zh', cards)} | {plain(w, 'en', cards)}"))
        if hid not in hidden_ids and not same:
            examples.setdefault(cls, f"{olds[k]['zh']} | {olds[k]['en']}  →  {plain(w, 'zh', cards)} | {plain(w, 'en', cards)}")

    shown = [t for hidden, t in unread if not hidden]
    print(f"{len(olds)} sentences to read; {len(records)} read; {len(unread)} not settled ({len(unread) - len(shown)} of them on cards whose text is not shown)")
    for cls, n in counts.most_common():
        print(f"  {n:6d}  {cls}" + (f"   e.g. {examples[cls]}" if cls in examples and "-v" in sys.argv else ""))
    if made:
        print(f"{len(made)} orders get `abroad`:" + ("\n  " + "\n  ".join(sorted(made)) if "-v" in sys.argv else " (-v lists them)"))
    print("\n".join(shown[:400]))
    if unread:
        if write:
            sys.exit("nothing written: settle these in m314_by_hand.json first")
        return

    # ---- the edits
    total = 0

    old_orders = {o["id"]: o for data in src.values() for o in data.get("orders") or []}

    def order_edits(root, text):
        for path, _key, v in lib.nodes(root):
            if path != ("orders", "[]"):
                continue
            oid = next(val.value for kk, val in v.value if kk.value == "id")
            rec, new = old_orders[oid], new_orders[oid]
            col = v.start_mark.column
            last = max((val for _k, val in v.value), key=lambda n: n.end_mark.index)
            add = "".join(f"\n{' ' * col}{k}: {flow(new[k])}" for k in ("ungraded", "grade_style", "inscribed", "abroad") if k in new and k not in rec)
            for kk, val in v.value:
                if kk.value in ("ungraded", "grade_style") and rec[kk.value] != new[kk.value]:
                    yield (*lib.span(val), flow(new[kk.value]))
            items = next((val.value for kk, val in v.value if kk.value == "grades"), [])
            if items and rec.get("grades") != new["grades"]:
                gap = "\n" + " " * (items[0].start_mark.column - 2) + "- "
                yield (items[0].start_mark.index, items[-1].end_mark.index, gap.join(flow(g) for g in new["grades"]))
            if not items and "grades" in new:
                add += f"\n{' ' * col}grades:" + "".join(f"\n{' ' * (col + 2)}- {flow(g)}" for g in new["grades"])
            if add:
                yield (last.end_mark.index, last.end_mark.index, add)

    def order_expect(data):
        data = copy.deepcopy(data)
        for n, o in enumerate(data.get("orders") or []):
            new = new_orders[o["id"]]
            for k in ("grades", "ungraded", "grade_style", "inscribed", "abroad"):
                if k in new:
                    o[k] = new[k]
        return data

    # ---- the second step, over every holder's list: the first step's records, or the records already in the files
    final: dict[str, list] = {}
    done: collections.Counter = collections.Counter()
    for path in holder_files:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for rec in (data.get("cards") or []) + (data.get("forces") or []):
            hs = rec.get("honours") or []
            now = [records.get((rec["id"], i), h) for i, h in enumerate(hs)]
            then = second(rec["id"], now, cards, done)
            if then is not now or any((rec["id"], i) in records for i in range(len(hs))):
                final[rec["id"]] = then
    if done:
        print("second step: " + "; ".join(f"{n} {what}" for what, n in done.most_common()))

    def holder_edits(root, text):
        for top in ("cards", "forces"):
            seq = next((v for k, v in root.value if k.value == top), None)
            for rec in (seq.value if seq is not None else []):
                rid = next(v.value for k, v in rec.value if k.value == "id")
                hs = next((v for k, v in rec.value if k.value == "honours"), None)
                if rid not in final or hs is None or not isinstance(hs, yaml.SequenceNode) or not hs.value:
                    continue
                items = hs.value
                if len(final[rid]) == len(items):  # item by item: only what changes is written
                    for item, h in zip(items, final[rid]):
                        if yaml.safe_load(text[slice(*lib.span(item))]) != h:
                            yield (*lib.span(item), flow(h))
                else:  # a record joined to another: the list is written again
                    gap = "\n" + " " * (items[0].start_mark.column - 2) + "- "
                    yield (items[0].start_mark.index, items[-1].end_mark.index, gap.join(flow(h) for h in final[rid]))

    def holder_expect(data):
        data = copy.deepcopy(data)
        for rec in (data.get("cards") or []) + (data.get("forces") or []):
            if rec["id"] in final and rec.get("honours"):
                rec["honours"] = final[rec["id"]]
        return data

    for files, edits_of, expect in ((order_files, order_edits, order_expect), (holder_files, holder_edits, holder_expect)):
        for path in files:
            total += lib.rewrite(path, edits_of, expect, write)
    if write and classes:
        CLASSES_OUT.write_text(json.dumps(classes, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
        print(f"the class of each changed sentence: {CLASSES_OUT}")
    print(f"{total} {'edits made' if write else 'edits to make (run with --write)'}")


if __name__ == "__main__":
    main()
