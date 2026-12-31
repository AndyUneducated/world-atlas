"""No code names a state (M315, docs/engineering.md principle 6): a state's, region's or island's traits are data.

What a state does differently is written on its record (or in a registry keyed by state), defined in schema/, and read
through one reader (atlas/traits.py; src/lib/read/region.ts). So nothing that is code ever has to say which state it
means, and this check fails the build when it does.

What is read: every file of pipeline/, src/ and scripts/ that is code or is read by code (.py, .ts, .tsx, .mjs, .json),
vite.config.ts and index.html; in each, every string, regular-expression literal, identifier and number (comments and
docstrings are prose, and may name what they explain), strings that stand side by side or are joined with + read as
one; and the names of the files themselves. Left out: pipeline/tools/migrations/ (the one-off conversions, kept with
their old rules), src/lib/schema/ (written by scripts/gen-schema.mjs from the definition) and the register of
exceptions itself.

What may not stand there, all of it taken from the data, so that a new region's names are held the day it is added:

- a card's id, or a piece of one: the marker of an id written apart ("country" beside a split, a test of a prefix);
- every name and short name, in every language, of a state, a first-level unit, a bloc, a party international and
  the land of a region, whatever its case; its Chinese stem (the name without its generic ending: 拉诺瓦 of 拉诺瓦岛);
  each word of a name that is no ordinary word (China of People's Republic of China) and its inflections (Chinese);
- every code that identifies a state or a land: ISO 3166-1, the World Geographic Code's letters and number, a
  landmass's code, a region's key.
  What an ordinary word is, and which endings a Chinese name loses, are lists in schema/card.json
  (`generic_name_words`). The data has no demonyms; the inflections stand in for them.

Nothing is exempt for being a value of an enumeration: a flag design named after its state is a state's name where
code tests it. The only exceptions are the registered ones (scripts/state-names.json): each names the file, the name,
why it is no state's trait, and either the exact line it stands on (`line`) or how many times it stands in the file
(`count`). A second use in the same file therefore fails, and so does an entry that no longer matches."""
from __future__ import annotations

import io
import json
import re
import tokenize
from pathlib import Path

from . import schema

ROOT = Path(__file__).resolve().parents[2]
EXCEPTIONS = ROOT / "scripts" / "state-names.json"
TREES = ("pipeline", "src", "scripts")
SUFFIXES = (".py", ".ts", ".tsx", ".mjs", ".json")
ALSO = ("vite.config.ts", "index.html")
SKIPPED = ("pipeline/tools/migrations/", "src/lib/schema/", "scripts/state-names.json")
CJK = re.compile(r"[\u3400-\u9fff]")
WORD = re.compile(r"[A-Za-z][a-z]+|[A-Z]+(?![a-z])")
LATIN_WORD = re.compile(r"[^\W\d_]+")
INFLECTED = r"(?:n|ns|an|ans|ian|ians|ese|i|is|ite|ites|ish|er|ers)"
TAKEN_APART = re.compile(r"\.split\(|\.partition\(|startswith\(|startsWith\(|endswith\(|endsWith\(|\.slice\(|\.removeprefix\(")


def _stems(name: str, endings: list[str]) -> set[str]:
    """A Chinese name and what is left of it as its generic endings are taken off, the longest that fits first."""
    out, cur = {name}, name
    while True:
        end = next((e for e in sorted(endings, key=len, reverse=True) if cur.endswith(e) and len(cur) - len(e) >= 2), None)
        if end is None:
            return out
        cur = cur[: -len(end)]
        out.add(cur)


def table(world) -> dict:
    """What the code may not use, each with what it names: {cjk: {text: what}, phrases: {lower text: what},
    words: {lower word: what}, codes: {code: what}, numbers: {digits: what}}."""
    generic = schema.load()["card"]["generic_name_words"]
    plain_zh, plain_latin = set(generic["zh"]), set(generic["latin"])
    t: dict[str, dict[str, str]] = {"cjk": {}, "phrases": {}, "words": {}, "codes": {}, "numbers": {}}

    def name(text, what: str) -> None:
        if not isinstance(text, str) or len(text.strip()) < 2:
            return
        text = text.strip()
        if CJK.search(text):
            for stem in _stems(text, generic["zh_endings"]):
                if stem not in plain_zh and len(stem) >= 2:
                    t["cjk"].setdefault(stem, what)
            return
        words = LATIN_WORD.findall(text)
        if len(words) > 1 or (words and words[0].lower() not in plain_latin):
            t["phrases"].setdefault(text.lower(), what)
        for w in words:
            if len(w) >= 4 and w.lower() not in plain_latin:
                t["words"].setdefault(w.lower(), what)

    def code(text, what: str) -> None:
        if isinstance(text, str) and text.strip():
            (t["numbers"] if text.strip().isdigit() else t["codes"]).setdefault(text.strip(), what)

    for sid, s in world.entities.items():
        unit = sid in world.divisions and s.get("subtype") == "dependency"
        if not (sid in world.states or unit or sid in world.blocs or sid in world.internationals):
            continue
        what = f"{sid}, a {'first-level unit' if unit else 'state' if sid in world.states else 'bloc or party international'}"
        for key in ("names", "short_names"):
            for text in (s.get(key) or {}).values():
                name(text, what)
        codes = s.get("codes") or {}
        for c in (codes.get("alpha3"), codes.get("numeric"), *(codes.get("iso3166_1") or {}).values()):
            code(c, f"a code of {sid}")
    for spec in world.generators:
        what = f"the region {spec['_region']}"
        t["codes"].setdefault(spec["_region"], what)
        if "-" not in spec["_region"]:
            t["words"].setdefault(spec["_region"], what)
        code(spec.get("ref_owner"), f"the landmass code of {what}")
        for text in {**(world.entities.get(spec["territory"]) or {}).get("names", {}), **(spec.get("island_names") or {})}.values():
            name(text, f"the land of {what}")
    return t


class Matcher:
    """The table as patterns over a piece of code."""

    def __init__(self, world):
        self.t = t = table(world)
        ids = schema.ids()
        self.card_id = re.compile(r"(?<![0-9A-Za-z_])(?:" + ids["written"] + r"|(?:" + "|".join(ids["marked"]) + r"):[a-z]{3,}|(?:" + "|".join(ids["marked"]) + r"):)")
        self.marked = set(ids["marked"])
        self.cjk = re.compile("|".join(sorted(map(re.escape, t["cjk"]), key=len, reverse=True))) if t["cjk"] else None
        self.phrase = re.compile(r"(?<![^\W\d_])(?:" + "|".join(sorted(map(re.escape, t["phrases"]), key=len, reverse=True)) + r")(?![^\W\d_])", re.I) if t["phrases"] else None
        # a word of a name, or its stem (the word without its last vowels) with an ending of an inflection
        self.stems = {}
        for w in t["words"]:
            stem = re.sub(r"[aeiouy]+$", "", w)
            self.stems[w] = stem if len(stem) >= 4 else w
        alts = [rf"{re.escape(w)}s?|{re.escape(self.stems[w])}[aeiouy]{{0,2}}{INFLECTED}" for w in sorted(t["words"], key=len, reverse=True)]
        self.word = re.compile(r"(?<![^\W\d_])(?:" + "|".join(alts) + r")(?![^\W\d_])", re.I) if alts else None
        self.code = re.compile(r"(?<![0-9A-Za-z])(?:" + "|".join(sorted(map(re.escape, t["codes"]), key=len, reverse=True)) + r")(?![0-9A-Za-z])") if t["codes"] else None
        self.number = re.compile(r"(?<![0-9.])(?:" + "|".join(sorted(t["numbers"], key=len, reverse=True)) + r")(?![0-9.])") if t["numbers"] else None

    def of_word(self, found: str) -> str:
        f = found.lower()
        hit = next((w for w in self.t["words"] if f == w or f == w + "s" or f.startswith(self.stems[w])), found)
        return self.t["words"].get(hit, "a state's name")

    def in_text(self, text: str) -> list[tuple[str, str]]:
        """(what was found, what it names) in a string, a regular expression or a file's text."""
        out = [(m.group(0), "a card's id, or the marker of one") for m in self.card_id.finditer(text)]
        rest = self.card_id.sub(" ", text)
        if self.cjk:
            out += [(m.group(0), self.t["cjk"][m.group(0)]) for m in self.cjk.finditer(rest)]
        if self.phrase:
            out += [(m.group(0), self.t["phrases"][m.group(0).lower()]) for m in self.phrase.finditer(rest)]
            rest = self.phrase.sub(" ", rest)
        if self.word:
            out += [(m.group(0), self.of_word(m.group(0))) for m in self.word.finditer(rest)]
        if self.code:
            out += [(m.group(0), self.t["codes"][m.group(0)]) for m in self.code.finditer(rest)]
        if self.number:
            out += [(m.group(0), self.t["numbers"][m.group(0)]) for m in self.number.finditer(rest)]
        return out

    def in_identifier(self, ident: str) -> list[tuple[str, str]]:
        """The same in an identifier or a file's name: its words, whatever their case, and as one run of letters."""
        spaced = " ".join(WORD.findall(ident))
        out = self.in_text(spaced) if spaced else []
        if self.code and (m := self.code.fullmatch(ident)):
            out.append((m.group(0), self.t["codes"][m.group(0)]))
        return list(dict.fromkeys(out))


def python_tokens(src: str) -> list[tuple[int, str, str]]:
    """(line, 's' string | 'i' identifier | 'n' number | 'o' operator, text) of a Python source, without comments and
    docstrings."""
    out, prev = [], tokenize.NEWLINE
    fstring = getattr(tokenize, "FSTRING_MIDDLE", None)
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type in (tokenize.COMMENT, tokenize.NL):
            continue
        if tok.type == tokenize.STRING:
            if prev not in (tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT):  # a string that is a statement is a docstring
                out.append((tok.start[0], "s", _unquoted(tok.string)))
        elif fstring is not None and tok.type == fstring:
            out.append((tok.start[0], "s", tok.string))
        elif tok.type == tokenize.NAME:
            out.append((tok.start[0], "i", tok.string))
        elif tok.type == tokenize.NUMBER:
            out.append((tok.start[0], "n", tok.string))
        elif tok.type == tokenize.OP:
            out.append((tok.start[0], "o", tok.string))
        prev = tok.type
    return out


def _unquoted(literal: str) -> str:
    body = literal.lstrip("rbfuRBFU")
    q = body[:3] if body[:3] in ('"""', "'''") else body[:1]
    return body[len(q):len(body) - len(q)]


REGEX_BEFORE = set("(=,:!&|?{};[<>+-*%~^") | {""}


def script_tokens(src: str) -> list[tuple[int, str, str]]:
    """The same of a TypeScript or JavaScript source: strings (a template literal whole, with the code inside its
    ${…}), regular-expression literals, identifiers and numbers."""
    out, i, n, line = [], 0, len(src), 1
    ident, number = re.compile(r"[A-Za-z_$][\w$]*"), re.compile(r"\d[\d_]*(?:\.\d+)?")
    last = ""
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
        elif src.startswith("/*", i):
            j = src.find("*/", i)
            j = n if j < 0 else j + 2
            line += src.count("\n", i, j)
            i = j
        elif c in "\"'`":
            j = i + 1
            while j < n and src[j] != c and not (c != "`" and src[j] == "\n"):
                j += 2 if src[j] == "\\" else 1
            out.append((line, "s", src[i + 1:j]))
            line += src.count("\n", i, j + 1)
            i, last = j + 1, "s"
        elif c == "/" and (last in REGEX_BEFORE or last in ("return", "typeof", "case")):
            j, cls = i + 1, False
            while j < n and src[j] != "\n" and (cls or src[j] != "/"):
                cls = (cls or src[j] == "[") and src[j] != "]"
                j += 2 if src[j] == "\\" else 1
            if j < n and src[j] == "/":
                out.append((line, "s", src[i + 1:j]))
                i, last = j + 1, "s"
            else:
                i, last = i + 1, "/"
        elif m := ident.match(src, i):
            out.append((line, "i", m.group(0)))
            i, last = m.end(), m.group(0) if m.group(0) in ("return", "typeof", "case") else "i"
        elif m := number.match(src, i):
            out.append((line, "n", m.group(0)))
            i, last = m.end(), "n"
        else:
            line += c == "\n"
            if not c.isspace():
                out.append((line, "o", c))
                last = c
            i += 1
    return out


def json_tokens(src: str) -> list[tuple[int, str, str]]:
    """Every key and string of a JSON file, each a string, on its line."""
    return [(src.count("\n", 0, m.start()) + 1, "s", json.loads(m.group(0))) for m in re.finditer(r'"(?:[^"\\]|\\.)*"', src)]


def files() -> list[Path]:
    out = [ROOT / f for f in ALSO if (ROOT / f).exists()]
    for tree in TREES:
        out += [p for p in sorted((ROOT / tree).rglob("*")) if p.suffix in SUFFIXES and p.is_file()
                and "node_modules" not in p.parts and "__pycache__" not in p.parts]
    return [p for p in out if not any(p.relative_to(ROOT).as_posix().startswith(s) for s in SKIPPED)]


def scan(world, paths: list[Path] | None = None) -> list[tuple[str, int, str, str, str]]:
    """(file, line, what was found, what it names, the line's text) for every place the code names a state, before
    the exceptions. Line 0 is the file's own name."""
    m = Matcher(world)
    found = []
    for path in paths or files():
        rel = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)
        src = path.read_text(encoding="utf-8")
        lines = src.split("\n")

        def say(line: int, hits) -> None:
            text = lines[line - 1].strip() if line else path.name
            found.extend((rel, line, name, what, text) for name, what in dict.fromkeys(hits))

        say(0, [h for part in Path(rel).parts for h in m.in_identifier(Path(part).stem)])
        if path.suffix == ".html":
            for k, text in enumerate(lines, 1):
                say(k, m.in_text(text))
            continue
        tokens = python_tokens(src) if path.suffix == ".py" else json_tokens(src) if path.suffix == ".json" else script_tokens(src)
        run: list[tuple[int, str]] = []  # strings standing side by side, or joined with +: read as one as well

        def close() -> None:
            if len(run) > 1:
                joined = "".join(s for _l, s in run)
                alone = {h for _l, s in run for h in m.in_text(s)}
                say(run[0][0], [h for h in m.in_text(joined) if h not in alone])
            run.clear()

        for k, (line, kind, text) in enumerate(tokens):
            if kind == "s":
                hits = m.in_text(text)
                # the marker of an id written apart: "country" beside a split or a test of a prefix
                if text in m.marked and TAKEN_APART.search(lines[line - 1]):
                    hits.append((text, "the marker of an id, taken apart from it"))
                say(line, hits)
                run.append((line, text))
                continue
            if not (kind == "o" and text == "+"):
                close()
            if kind == "i":
                say(line, m.in_identifier(text))
            elif kind == "n" and m.number and m.number.fullmatch(text.replace("_", "")) and len(text) >= 6:
                say(line, [(text, m.t["numbers"][text.replace("_", "")])])
        close()
    return found


def exceptions() -> list[dict]:
    return json.loads(EXCEPTIONS.read_text(encoding="utf-8"))["allow"] if EXCEPTIONS.exists() else []


def errors(world, paths: list[Path] | None = None) -> list[str]:
    """The faults: each place the code names a state that no registered exception covers, each exception that is not
    of the registered form, and each that no longer matches what it was registered for. `paths`: check these files
    instead, with no exceptions (used to show the check failing)."""
    allow = [] if paths else exceptions()
    out: list[str] = []
    where = "scripts/state-names.json"
    for a in allow:
        ok = isinstance(a, dict) and {"file", "name", "why"} <= set(a) and set(a) <= {"file", "name", "why", "line", "count"} \
            and ("line" in a) != ("count" in a) and all(isinstance(a[k], str) and a[k].strip() for k in ("file", "name", "why")) and len(a["why"]) >= 20 \
            and (isinstance(a.get("line", ""), str) and (isinstance(a.get("count", 1), int) and a.get("count", 1) > 0))
        if not ok:
            out.append(f"{where}: an exception gives file, name, why (a sentence) and either line (the exact line) or count (how many times): {a!r}")
    hits = scan(world, paths)
    per: dict[tuple[str, str], list] = {}
    for h in hits:
        per.setdefault((h[0], h[2]), []).append(h)
    covered: set[int] = set()
    for i, a in enumerate(allow):
        if not isinstance(a, dict) or "file" not in a or "name" not in a:
            continue
        mine = per.get((a["file"], a["name"]), [])
        if "line" in a:
            on = [h for h in mine if h[4] == a["line"].strip()]
            if not on:
                out.append(f"{where}: the exception for {a['name']!r} in {a['file']} names a line that is not there any more; remove it")
            covered |= {id(h) for h in on}
        elif "count" in a:
            rest = [h for h in mine if id(h) not in covered and not any(isinstance(b, dict) and b.get("file") == a["file"] and b.get("name") == a["name"]
                                                                        and "line" in b and h[4] == b["line"].strip() for b in allow)]
            if len(rest) != a["count"]:
                out.append(f"{where}: the exception for {a['name']!r} in {a['file']} is for {a['count']} uses, and there are {len(rest)}"
                           + (f" (lines {', '.join(str(h[1]) for h in rest[:8])})" if rest else "") + ": a new use is a state's trait in code, or the register is out of date")
            covered |= {id(h) for h in rest}
    seen = set()
    for h in hits:
        rel, line, name, what, _text = h
        if id(h) in covered or (rel, line, name) in seen:
            continue
        seen.add((rel, line, name))
        at = f"{rel}:{line}" if line else f"{rel} (the file's name)"
        out.append(f"{at}: the code names {name!r} ({what}): what a state does differently is data on its record, read "
                   f"through atlas/traits.py or src/lib/read/region.ts (docs/engineering.md 原则 6; a name that is no state's "
                   f"trait is registered, with the reason and its exact line or count, in scripts/state-names.json)")
    return out
