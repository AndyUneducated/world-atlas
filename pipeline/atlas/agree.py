"""What two cards, or the two languages of one text, say of the same thing agrees (M327).

Three faults that readers found by eye in M322, each of which now stops a build:

    name_errors(world)      one thing, one name: a text whose Chinese names a card by its name, and whose English
                            names it by that name with one word changed or misspelled, or hyphened another way
    year_errors(world)      a year written beside a conflict's link is one of that conflict's years
    leader_errors(world)    what a party's card says of its leader's years is what the leader's own card says

All three read the sources alone (`build.py --check` runs them) and compare two things authors wrote; none takes a
fact from prose. Each says in its own words what it does not see. A finding names the card the text is on, where in
it, the card named and the two names or years: no more of a card's text than that.

The module is not among those the map is made with (atlas/cache.py): a change here rebuilds no region."""
from __future__ import annotations

import difflib
import re
from collections import Counter

from . import figures, schema

LINK = re.compile(r"\[\[(" + schema.ids()["loose"] + r")\]\]")
TOKEN = re.compile(r"\{\{.*?\}\}")
HAN = re.compile(r"[\u4e00-\u9fff]")
NAME_KEYS = ("names", "short_names", "aliases")  # where a record says what it is called: not text that names another


ID_LINE = re.compile(r"^\s*-?\s*\{?\s*id:\s*[\"']?([a-z]+[_:][a-z0-9_]+)", re.M)
PARTS = {"flag_notes": "registry/flags", "flag": "registry/flags", "organs": "party-structure", "departments": "party-structure",
         "officers": "party-structure", "units": "party-structure", "profile": "party-structure"}


def files(world) -> dict[tuple[str, str], str]:
    """(id, the first key of a text's place, or "") → the file that text is written in, from the repository's root: a
    finding says where to mend it. A record's parts kept in files of their own (its flag record, its structure) are
    found by the id those files give; the rest is the file the loader read the record from."""
    out: dict[tuple[str, str], str] = {}
    root = world.root.parent

    def ids_in(folder: str) -> dict[str, str]:
        return {m[1]: path.relative_to(root).as_posix() for path in sorted((world.root / folder).glob("*.yaml"))
                for m in ID_LINE.finditer(path.read_text(encoding="utf-8"))}

    for eid, e in world.entities.items():
        if isinstance(e.get("_source"), str):
            out[eid, ""] = e["_source"]
    for kind in ("person", "force"):
        for path, doc in world.filed[kind].items():
            for rows in doc.values():
                for r in rows if isinstance(rows, list) else []:
                    if isinstance(r, dict) and isinstance(r.get("id"), str):
                        out[r["id"], ""] = path.relative_to(root).as_posix()
    for key in ("parties", "organizations"):
        for r in world.politics.get(key) or []:
            if isinstance(r, dict) and isinstance(r.get("id"), str):
                out.setdefault((r["id"], ""), "world/politics.yaml")
    for folder in ("companies", "people/orders"):
        for rid, path in ids_in(folder).items():
            out[rid, ""] = path
    for folder in sorted(set(PARTS.values())):
        found = ids_in(folder)
        for key, f in PARTS.items():
            if f == folder:
                out.update({(rid, key): path for rid, path in found.items()})
    return out


def where(known: dict, rid: str, at: str) -> str:
    """" (the file)" for a text at this place of this record, or nothing where no file is known."""
    f = known.get((rid, re.split(r"[.\[]", at, maxsplit=1)[0])) or known.get((rid, ""))
    return f" ({f})" if f else ""


# ---- one thing, one name ----------------------------------------------------------------------------------------------
#
# How a text names a card: a link is written [[id]] and the build writes the card's name in its place, so a link cannot
# name a thing wrongly. Words can. A card's names are its `names`, its `short_names` and its `aliases` ({zh: […],
# en: […]}, on a force or a conflict), a person's the registry's; these are "its forms" below, and a declared alias is
# the way to say that a thing really has a second name.
#
# The rule. Where the Chinese of a text has a card's Chinese form in it (the longest form that fits at each place; at
# least four characters, three for a person), the English of the same text is read:
#   - if a form of the card is in it, as written or in another case: nothing to say;
#   - if it has a form of the card with one word changed in place, every other word and the order the same ("Port
#     Authority of Kalmira" for Port Bureau of Kalmira; "Fraternal Railway" for Fraternity Railway; "Nizhdor" for
#     Nizhdol): a finding. A name of one or two words only where the changed word is nearly the same word (NEAR: a
#     misspelling, a second transliteration), since a two-word name with its class word changed is as often another
#     thing (the Ostava River, the Ostava Valley); a name of three words or more for any word;
#   - if it has a form of the card but for a hyphen where the name has a space, or a space where it has a hyphen
#     ("Firana Rare-Earth Mine" for Firana Rare Earth Mine, "One Heart Red Guards" for One-Heart Red Guards): a
#     finding, wherever it stands in the text and whether or not the name is also written rightly beside it (M329:
#     a common compound takes the space in names, a proper name keeps the hyphen its card gives it). Words all in
#     lower case are a description and not the name ("the search-and-rescue squadron"), and so is a first word
#     whose only capital is the sentence's;
#   - anything else (the English does not name it, names it by a pronoun, a description or a shorter form): nothing.
# What passes by rule, and is no finding:
#   - an inflection of a word (Tsimarovo, Tsimarovans; Army, Armies; Refugee, Refugees');
#   - a changed word that is itself a name of another card (Salambar Refugee Legal Aid Centre is not the Nosifara
#     one), and a changed name that is as a whole another card's;
#   - a changed name that is a shorter form of another of the card's own forms (1st Drone Group for the Andrina Drone
#     Group, whose other form is 1st Drone Group (Ambohara));
#   - a changed word the card's own record uses (an order's Knight and Cross, a party's Group in parliament: a part
#     of the thing, which its card names);
#   - a name that stands inside a longer run of capitalised words (Kastrian National Army Air Force), which is
#     another, longer name; two numbers (the 26th Group Army is not the 80th).
# What it does not see: a thing with no card (a people, a trade union no card is written for: those would need a
# glossary); a name changed by more than one word, or translated a second way in a name of one or two words
# (Stargaze Observatory, Wangxing Observatory); a class word moved (Isoka Massif, Mount Isoka); one compound spelled
# with a hyphen in one card's name and with a space in another's (each text is held to the card it names, not the
# cards to each other); and the Chinese side (Chinese has no spaces: "one word changed" cannot be told there).

CONNECT = frozenset({"of", "the", "and", "for", "de", "in", "on", "at", "to", "la", "du", "des", "van", "von", "al", "el", "a", "an"})
WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’]*")
JOIN = re.compile(r"[\s\-\u2010\u2011]+")           # what stands between two words of a name: a space or a hyphen
LOWER = re.compile(r"(?<![A-Za-z'’\-])[a-z]{3,}(?![A-Za-z'’\-])")
BREAK = re.compile(r"[^A-Za-z0-9'’,\- \u2010-\u2015]")   # what ends a run of words that may be one name
ENDINGS = frozenset({"", "s", "es", "n", "an", "ans", "ian", "ians", "ese", "i", "is", "ic", "ish", "ite", "ites", "ies", "ns"})
STEM_ENDS = frozenset({"", "a", "o", "y", "e", "ia"})
NUMBER = re.compile(r"\d|(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth|"
                    r"sixteenth|seventeenth|eighteenth|nineteenth|twentieth|one|two|three|four|five|six|seven|eight|nine|ten)$")
NEAR = 0.7         # how alike two words are that are one word spelled two ways (difflib's ratio)
HOME_KEYS = ("state", "based", "issuer", "parent", "hq_in")  # where a record says which state it is of
MIN_ZH = 4         # a card's Chinese form is looked for from this many characters …
MIN_ZH_PERSON = 3  # … a person's from this many


def pairs(o, at: str = ""):
    """Every {zh, en} text of a record: (where, zh, en). A record's own names are not text about another card."""
    if isinstance(o, dict):
        if isinstance(o.get("zh"), str) and isinstance(o.get("en"), str):
            yield at, o["zh"], o["en"]
        for k, v in o.items():
            if isinstance(v, (dict, list)) and not (at == "" and k in NAME_KEYS):
                yield from pairs(v, f"{at}.{k}" if at else str(k))
    elif isinstance(o, list):
        for n, v in enumerate(o):
            if isinstance(v, (dict, list)):
                yield from pairs(v, f"{at}[{n}]")


def forms(rec: dict) -> tuple[set[str], set[str]]:
    """(the Chinese, the English) forms of a record's name: names, short_names, aliases."""
    zh, en = set(), set()
    for k in ("names", "short_names"):
        v = rec.get(k)
        if isinstance(v, dict):
            zh |= {v["zh"]} if isinstance(v.get("zh"), str) else set()
            en |= {v["en"]} if isinstance(v.get("en"), str) else set()
    al = rec.get("aliases")
    if isinstance(al, dict):
        zh |= {x for x in al.get("zh") or [] if isinstance(x, str)}
        en |= {x for x in al.get("en") or [] if isinstance(x, str)}
    return zh, en


def _low(s: str) -> str:
    return s.lower().replace("’", "'")


def runs(text: str) -> list[list[tuple[str, str, int, int]]]:
    """The words of a text in runs that no punctuation but a comma or a hyphen breaks: (as written, lowered, start, end)."""
    out, at = [], 0
    for seg in BREAK.split(text):
        run = [(m.group(), _low(m.group()), at + m.start(), at + m.end()) for m in WORD.finditer(seg)]
        if run:
            out.append(run)
        at += len(seg) + 1
    return out


def words(text: str) -> list[str]:
    return [w[1] for run in runs(text) for w in run]


def inflected(a: str, b: str) -> bool:
    """Two words that are one word inflected: a common stem, and endings of the usual kinds on either."""
    a, b = a.replace("'", ""), b.replace("'", "")
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    ra, rb = a[n:], b[n:]
    return n >= 3 and ((ra in STEM_ENDS and rb in ENDINGS) or (rb in STEM_ENDS and ra in ENDINGS) or {ra, rb} <= {"s", ""})


def near(a: str, b: str) -> bool:
    return a[0] == b[0] and abs(len(a) - len(b)) <= 3 and min(len(a), len(b)) >= 5 and difflib.SequenceMatcher(None, a, b).ratio() >= NEAR


def _proper(written: str) -> bool:
    return written[0].isupper() or written[0].isdigit()


class Names:
    """Every card's forms, made once for a run."""

    def __init__(self, world):
        from . import traits  # noqa: PLC0415
        self.world, self.level, self._home = world, traits.state_level(world), {}
        self._people = {c.get("id"): c for c in world.person_cards}
        self.records = list(figures.sources(world))
        self.by_zh: dict[str, dict] = {}     # a Chinese form → {en: its cards' English forms, ids: the cards}
        self.whole: set[tuple] = set()       # every English form, as its words
        self.single: set[str] = set()        # every word that is by itself an English form of a card
        self.own: dict[str, set[str]] = {}   # card → every word its own record writes in English
        self.named: set[str] = set()         # every word of any English form
        for _kind, rid, rec in self.records:
            zh, en = forms(rec)
            self._add(rid, zh, en, MIN_ZH)
        for p in world.people:
            if isinstance(p.get("zh"), str) and isinstance(p.get("en"), str):
                self._add(p["id"], {p["zh"]}, {p["en"]}, MIN_ZH_PERSON)
        self.starts: dict[str, list[str]] = {}
        for z in self.by_zh:
            self.starts.setdefault(z[:2], []).append(z)
        for v in self.starts.values():
            v.sort(key=len, reverse=True)
        self._records = {rid: rec for _kind, rid, rec in self.records}
        # every word the atlas writes in lower case somewhere: an ordinary word. One it never does is a name, and a
        # name changed for another name is another thing (the Jaalikiluk Dairy Co-operative is not the Lekor one)
        self.ordinary: set[str] = set()
        for _kind, _rid, rec in self.records:
            for box, key, _at, lang in figures.texts(rec):
                if lang == "en":
                    self.ordinary.update(LOWER.findall(box[key]))
        # the first word of every office the atlas names (a post's English, a seat's title) and every word of a rank:
        # "Minister of Justice" is an office in the Ministry of Justice, not a second name for it
        self.offices: set[str] = set()
        for _kind, _rid, rec in self.records:
            for row in rec.get("posts") or [] if isinstance(rec.get("posts"), list) else []:
                if isinstance(row, dict) and isinstance(row.get("en"), str):
                    self.offices.update(words(LINK.sub(" ; ", row["en"]))[:1])
            for key in ("ranks", "enlisted_ranks"):
                for r in rec.get(key) or [] if isinstance(rec.get(key), list) else []:
                    if isinstance(r, dict) and isinstance(r.get("en"), str):
                        self.offices.update(words(r["en"]))
            for box, key, at, lang in figures.texts(rec):
                if lang == "en" and at.endswith("title.en"):
                    self.offices.update(words(LINK.sub(" ; ", box[key]))[:1])

    def _add(self, rid: str, zh: set[str], en: set[str], least: int) -> None:
        for e in en:
            ws = tuple(words(e))
            self.whole.add(ws)
            self.named.update(ws)
            if len(ws) == 1:
                self.single.add(ws[0])
        for z in zh:
            if len(z) >= least and HAN.search(z):
                d = self.by_zh.setdefault(z, {"en": set(), "ids": []})
                d["en"] |= en
                d["ids"].append(rid)

    def home(self, rid: str) -> frozenset:
        """The states a card is of (its own state or the states above it): empty where it says none."""
        if rid not in self._home:
            rec = self._records.get(rid) or self._people.get(rid) or {}
            ids: set[str] = set()
            for x in (rid, *(rec.get(k) for k in HOME_KEYS)):
                if isinstance(x, str) and x in self.world.entities:
                    ids |= {x, *self.world.ancestors(x)}
            self._home[rid] = frozenset(ids & self.level)
        return self._home[rid]

    def own_words(self, rid: str) -> set[str]:
        """Every English word a card's own record writes (its grades, its organs, its notes)."""
        if rid not in self.own:
            rec = self._records.get(rid) or {}
            self.own[rid] = {w for box, key, _at, lang in figures.texts(rec) if lang == "en" for w in words(box[key])}
        return self.own[rid]

    def found_in(self, zh: str, rid: str) -> list[str]:
        """The Chinese forms of other cards a Chinese text has in it: the longest at each place, links left out."""
        bare = TOKEN.sub(" ", LINK.sub(" ", zh))
        out: dict[str, None] = {}
        i, n = 0, len(bare)
        while i < n - 1:
            hit = next((z for z in self.starts.get(bare[i:i + 2], ()) if bare.startswith(z, i)), None)
            if hit:
                if rid not in self.by_zh[hit]["ids"]:
                    out[hit] = None
                i += len(hit)
            else:
                i += 1
        return list(out)

    def another(self, word: str) -> bool:
        """A word that is, or is an inflection of, a name some card bears alone: it names another thing."""
        return word in self.single or any(inflected(word, s) for s in self._near_single(word))

    def _near_single(self, word: str):
        return [s for s in self.single if s[:3] == word[:3]] if len(word) >= 4 else []

    def joined_otherwise(self, en_forms: list[str], plain: str) -> tuple[str, str, str, str] | None:
        """A form of the card written with a hyphen for a space or a space for a hyphen, as misnamed() returns it."""
        low = _low(plain)
        flat = JOIN.sub(" ", low)
        right = {JOIN.sub(lambda m: m.group() if m.group().strip() else " ", _low(e)) for e in en_forms}
        for e in en_forms:
            parts = JOIN.split(_low(e))
            if len(parts) < 2 or " ".join(parts) not in flat:
                continue
            for m in re.finditer(r"(?<![a-z0-9\-])" + r"[\s\-\u2010\u2011]+".join(map(re.escape, parts)) + r"(?![a-z0-9])", low):
                seen = plain[m.start():m.end()]
                if re.sub(r"\s+", " ", m.group()) in right:
                    continue
                written = JOIN.split(seen)
                opens = not plain[:m.start()].strip() or plain[:m.start()].rstrip()[-1] in ".;:!?"
                if not any(_proper(w) and not (n == 0 and opens and _low(w) in self.ordinary) for n, w in enumerate(written) if w):
                    continue  # a description in lower case
                gaps = JOIN.findall(e)
                mended = written[0] + "".join(g + w for g, w in zip(gaps, written[1:]))
                return "a hyphen stands for a space of the name, or a space for its hyphen", e, seen, mended
        return None

    def misnamed(self, zh_form: str, plain: str, text_runs: list, rid: str, at: str, bare_zh: str) -> tuple[str, str, str, str] | None:
        """(which fault, the card's form, the words the English has, those words mended) where the English names the
        card of this Chinese form by one of its forms with one word changed; None where it does not."""
        d = self.by_zh[zh_form]
        en_forms = sorted(d["en"])
        if joined := self.joined_otherwise(en_forms, plain):
            return joined
        form_words = [words(e) for e in en_forms]
        low = _low(plain)
        if any(_low(e) in low for e in en_forms):
            return None
        mine = self.home(rid)
        # a card of another state: a thing of the same Chinese name here may be another thing
        abroad = bool(mine) and all(self.home(i) and not self.home(i) & mine for i in d["ids"])
        n = bare_zh.count(zh_form)
        # a sibling in the Chinese (金日山 beside 金日山梯田, 文化政策司 beside 科学政策司): the English may be naming that one
        sibling = len(zh_form) >= 4 and (bare_zh.count(zh_form[:-2]) > n or bare_zh.count(zh_form[2:]) > n)
        part = at.endswith(tuple(NAME_KEYS))  # a part's own name (a unit of it, an office in it): named after the whole
        said = {t[1] for run in text_runs for t in run}
        for e, f in zip(en_forms, form_words):
            m, k = len(f), sum(1 for w in f if w not in CONNECT)
            for run in text_runs:
                for j in range(len(run) - m + 1):
                    diff = [x for x in range(m) if run[j + x][1] != f[x]]
                    if len(diff) != 1:
                        continue
                    x = diff[0]
                    old, new, written = f[x], run[j + x][1], run[j + x][0]
                    if old in CONNECT or new in CONNECT or not _proper(written) or new.endswith("'") or new.endswith("'s"):
                        continue
                    if NUMBER.match(new) or inflected(old, new) or new in self.offices:
                        continue  # a numbered part or another unit; one word inflected; an office in it
                    seen = plain[run[j][2]:run[j + m - 1][3]]
                    if seen.count(",") != e.count(",") or any(_low(seen) in _low(g) for g in en_forms):
                        continue  # two things a comma parts; a shorter form of another of its own names
                    before, after = (run[j - 1] if j else None), (run[j + m] if j + m < len(run) else None)
                    if any(t is not None and t[1] not in CONNECT and _proper(t[0]) for t in (before, after)):
                        continue  # inside a longer name
                    window = tuple(t[1] for t in run[j:j + m])
                    if window in self.whole or self.another(new):
                        continue  # another card
                    if any(len(g) > m and any(tuple(g[a:a + m]) == window for a in range(len(g) - m + 1)) for g in form_words):
                        continue  # a shorter form of another of its own names
                    if any(new in self.own_words(i) for i in d["ids"]):
                        continue  # a part of the thing, which its card names
                    alike = near(old, new)
                    if not alike and (k < 3 or sibling or part or abroad or new not in self.ordinary or old in said):
                        continue
                    as_named = runs(e)[0][x][0] if len(runs(e)) == 1 else old
                    a, b = run[j + x][2] - run[j][2], run[j + x][3] - run[j][2]
                    return ("a word of the name is spelled another way" if alike else "a word of the name is another word"), e, seen, seen[:a] + as_named + seen[b:]
        return None


def name_findings(world) -> list[tuple[str, str, str, str, str, str, str, str]]:
    """(the card the text is on, where, the card named, its Chinese form, the fault, the card's form, what the English
    has, what it would have with the word mended)."""
    names = Names(world)
    out = []
    for _kind, rid, rec in names.records:
        for at, zh, en in pairs(rec):
            hits = names.found_in(zh, rid)
            if not hits:
                continue
            plain = LINK.sub(" ; ", en)
            text_runs = runs(plain)
            bare_zh = TOKEN.sub(" ", LINK.sub(" ", zh))
            for h in hits:
                if got := names.misnamed(h, plain, text_runs, rid, at, bare_zh):
                    out.append((rid, at, names.by_zh[h]["ids"][0], h, *got))
    return out


def name_errors(world) -> list[str]:
    """One thing, one name (the rule is at the head of this section)."""
    known = files(world)
    return [f"{rid} {at}{where(known, rid, at)}: its zh text names {xid} ({zh}) and its en text calls it \"{seen}\": {fault}; "
            f"the card's name is \"{form}\" (write \"{mended}\"; or, if the thing has this second name, its card declares it: aliases: {{en: […]}})"
            for rid, at, xid, zh, fault, form, seen, mended in name_findings(world)]


# ---- a year beside a conflict's link ---------------------------------------------------------------------------------
YEAR = re.compile(r"(?<![\d.,])(1[89]\d\d|20\d\d)(?![\d.,]\d|\d)")
SENTENCE = re.compile(r"[^。；;!?！？\n]+")


def war_years(c: dict) -> tuple[int | None, int]:
    """A conflict's first and last year (9999 for one not over; None for one that gives no start)."""
    a, b = str(c.get("start"))[:4], str(c.get("end"))[:4]
    return (int(a) if a.isdigit() else None), (int(b) if b.isdigit() else 9999)


C = r"\[\[(?P<c>cfl_[a-z0-9]+)\]\]"
Y = r"(?P<y>1[89]\d\d|20\d\d)"
SPAN = r"(?:\s*[–—\-~至到]\s*(?P<z>1[89]\d\d|20\d\d))?"
# a year tied to a conflict's link by the words between them: (the pattern, what the year must be)
TIED = [(re.compile(p), what) for p, what in (
    (C + r"(?: had| was| were)?(?: finally)? (?:ended|ends|ending|over|came to an end|closed)(?: only)? in " + Y, "end"),
    (r"(?:end|close|ceasefire|armistice|truce) (?:of|to|in) the " + C + r" in " + Y, "end"),
    (C + r"(?: had)? (?:began|begun|broke out|started|opened) in " + Y, "start"),
    (r"(?:outbreak|start|beginning) of the " + C + r" in " + Y, "start"),
    (C + r"(?: of| in|,)? \(?" + Y + SPAN, "in"),
    (r"(?<![\d–—\-])" + Y + SPAN + r" " + C, "in"),
    (C + r"\s*[于在]?\s*" + Y + r"\s*年(?:\s*\d+\s*月)?(?:结束|停火|停战|告终|落幕)", "end"),
    (Y + r"\s*年(?:\s*\d+\s*月)?\s*" + C + r"(?:结束|停火|停战|告终|落幕)", "end"),
    (C + r"\s*[于在]?\s*" + Y + r"\s*年(?:\s*\d+\s*月)?(?:爆发|打响|开始|开战)", "start"),
    (Y + r"\s*年(?:\s*\d+\s*月)?\s*" + C + r"(?:爆发|打响|开始|开战)", "start"),
    (C + r"\s*[（(]\s*" + Y + SPAN, "in"),
    (Y + SPAN + r"\s*年的?\s*" + C, "in"),
)]


def year_findings(world) -> list[tuple[str, str, str, int, int, str, int]]:
    """(the card the text is on, where, the conflict, its first year, its last, what the year is tied as, the year)
    for each year a text ties to a conflict's link that the conflict's card does not bear out."""
    from . import careers  # noqa: PLC0415
    wars = careers.conflicts(world)
    out = []
    for _kind, rid, rec in figures.sources(world):
        for box, key, at, _lang in figures.texts(rec):
            text = box[key]
            if "[[cfl_" not in text:
                continue
            seen = set()
            for pattern, what in TIED:
                for m in pattern.finditer(text):
                    cid = m["c"]
                    if cid not in wars or (m.start("c"), m.start("y")) in seen:
                        continue
                    seen.add((m.start("c"), m.start("y")))  # the first pattern that ties a year rules on it
                    a, b = war_years(wars[cid])
                    if a is None:
                        continue
                    years = [int(m["y"])] + ([int(m["z"])] if "z" in m.groupdict() and m["z"] else [])
                    if what == "end" and b != 9999 and years[0] != b or what == "start" and years[0] != a or any(not a <= y <= b for y in years):
                        out.append((rid, at, cid, a, b, what, years[0] if len(years) == 1 or not a <= years[0] <= b else years[1]))
    return out


def year_errors(world) -> list[str]:
    known = files(world)
    say = {"end": "as the year it ended", "start": "as the year it began", "in": "as a year of it"}
    return [f"{rid} {at}{where(known, rid, at)}: gives {y} {say[what]} beside [[{cid}]], whose card gives {a}–{'' if b == 9999 else b} "
            f"(the text and the conflict's card say one thing: mend the one that is wrong)"
            for rid, at, cid, a, b, what, y in year_findings(world)]


# ---- a person a card names, in both languages ------------------------------------------------------------------------
def holders(o, registered: dict[str, str]) -> list[dict]:
    """Every person a record names as one of its own: a name ({zh, en}) that is a registered person's (`registered`:
    English name → id) wherever in the record it stands, as {zh, en, id}."""
    out = []
    if isinstance(o, dict):
        if isinstance(o.get("zh"), str) and isinstance(o.get("en"), str) and o["en"] in registered:
            out.append({"zh": o["zh"], "en": o["en"], "id": registered[o["en"]]})
        for v in o.values():
            out += holders(v, registered)
    elif isinstance(o, list):
        for v in o:
            out += holders(v, registered)
    return out


def name_parts(h: dict) -> tuple[str, set[str], str, set[str]]:
    """How running text may name a person: (the short Chinese name, every two characters of that short name, the short
    English name, every capitalised word of the English name). A name's brackets are left out (（化名）, (nom de
    guerre)); of a name in 「」 the quoted part is the name. A text that has the short name of one language names
    the person; it is the other language's lack of any part at all that is a finding, so that a title (长老), a
    particle (van de) or a style worn in one language only raises none."""
    zh = re.sub(r"[（(][^）)]*[）)]", "", h["zh"])
    zh = m[1] if (m := re.search(r"「([^」]+)」", zh)) else zh
    en = re.sub(r"\([^)]*\)", "", h["en"])
    words = [w for w in re.findall(r"[^\W\d_]+", en) if len(w) >= 3 and w[0].isupper()]
    last = re.split(r"[·・]", zh)[-1]
    return last, {last[i:i + 2] for i in range(max(len(last) - 1, 1))}, (words[-1] if words else en.strip()), {w.lower() for w in words}


def leader_findings(world) -> list[tuple[str, str, str, str, str, str]]:
    """(the card, where, the person, the name one language has, the language that lacks it, the name it lacks) for
    each text of a party or an organisation, in both languages, that names one of the record's own people (its
    leader, an officer, the head of a faction) in one language and not in the other. What it does not see: a person
    the record does not itself name; what the text says of the person (that is read against the person's card by
    whoever writes it)."""
    registered = {p["en"]: p["id"] for p in world.people if isinstance(p.get("en"), str)}
    out = []
    for key in ("parties", "organizations"):
        for rec in world.politics.get(key) or []:
            parts = {h["id"]: name_parts(h) for h in holders(rec, registered)}
            own_names = sorted({v for k in NAME_KEYS for v in ([(rec.get(k) or {}).get("en")] if not isinstance((rec.get(k) or {}).get("en"), list)
                                                               else rec[k]["en"]) if isinstance(v, str)}, key=len, reverse=True)
            texts: dict[str, dict[str, str]] = {}
            for box, k, at, lang in figures.texts(rec):
                if lang in ("zh", "en") and len(box[k]) > 40:  # running text: a name's own field is no text about the person
                    texts.setdefault(at.rsplit(".", 1)[0] if at.endswith((".zh", ".en")) else at, {})[lang] = box[k]
            for at, pair in sorted(texts.items()):
                if set(pair) != {"zh", "en"}:
                    continue
                said = {w.lower() for w in re.findall(r"[^\W\d_]+", pair["en"])}
                bare = pair["en"]  # without the record's own names: Kade in Nieuwe Kade Software is not its chairman
                for own in own_names:
                    bare = bare.replace(own, ";")
                for pid, (zh, grams, en, words) in sorted(parts.items()):
                    in_en = bool(re.search(r"\b" + re.escape(en) + r"\b", bare))
                    in_zh = zh in pair["zh"]
                    if in_zh and not words & said:
                        out.append((rec["id"], at, pid, zh, "en", en))
                    elif in_en and not in_zh and not any(g in pair["zh"] for g in grams):
                        out.append((rec["id"], at, pid, en, "zh", zh))
    return out


def leader_errors(world) -> list[str]:
    known = files(world)
    return [f"{rid} {at}{where(known, rid, at)}: names {pid} ({has}) in one language and not in the other (the {lacks} text has no {want}): "
            f"the two languages of a text name the same people" for rid, at, pid, has, lacks, want in leader_findings(world)]
