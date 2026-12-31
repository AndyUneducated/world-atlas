"""The words a name is made of besides what names its land or its people (M315, M323): one table, two readers.

schema/card.json `generic_name_words` is the table. `terms` are the words of this kind that have a word in both
languages, each `{zh, en: [the word or words it is in English]}`: what kind of body a state or unit is (共和国 /
Republic), what it says of itself (国家 / National), the form of its land (群岛 / Islands). `zh` and `latin` are the
ordinary words that are no such pair (a bloc's short name, north, upper). From the one table come

- the endings a zh name loses to give its stem, and the ordinary Latin words, for the code check (atlas/codecheck.py:
  no code names a state), and for verify.py's check of buildings named after their state;
- the rows the two full names of a state must both bear (atlas/traits.py name_errors).

So a word added for one purpose is known to the other. And one rule for "the same word in another form" (word_forms),
which the code check uses to find a name's inflections in code and the name check to find a short name's words in
the full name."""
from __future__ import annotations

import re

from . import schema

# the endings an inflection of a name's word takes (the data has no demonyms; these stand in for them)
INFLECTED = r"(?:n|ns|an|ans|ian|ians|ese|i|is|ite|ites|ish|er|ers)"
LATIN_WORD = re.compile(r"[^\W\d_]+")


def table() -> dict:
    return schema.load()["card"]["generic_name_words"]


def terms() -> list[dict]:
    return table()["terms"]


def endings() -> list[str]:
    """The endings a zh name loses to give its stem: every term's zh word."""
    return [t["zh"] for t in terms()]


def latin() -> set[str]:
    """The ordinary words of a name written in Latin letters, lower case: every word of a term's en, and the rest."""
    return {w.lower() for t in terms() for phrase in t["en"] for w in LATIN_WORD.findall(phrase)} | set(table()["latin"])


def definition_errors() -> list[str]:
    """The table's own form."""
    out, t = [], table()
    rows = t.get("terms")
    if not (isinstance(rows, list) and rows and all(
            isinstance(r, dict) and set(r) == {"zh", "en"} and isinstance(r["zh"], str) and r["zh"]
            and isinstance(r["en"], list) and r["en"] and all(isinstance(p, str) and p.strip() for p in r["en"]) for r in rows)):
        return ["schema/card.json generic_name_words.terms: each term is {zh: a word, en: [the word or words it is in the en name]}"]
    if len({r["zh"] for r in rows}) != len(rows):
        out.append("schema/card.json generic_name_words.terms: each zh word once")
    if again := sorted(set(t.get("latin") or []) & {w.lower() for r in rows for p in r["en"] for w in LATIN_WORD.findall(p)}):
        out.append(f"schema/card.json generic_name_words.latin lists {', '.join(again)}, which the terms already give: a word is written once")
    return out


def word_forms(word: str) -> str:
    """The pattern of a word of a name and its other forms: the word, its plural, and its stem (the word without its
    last vowels, four letters at least, else the word) with at most two vowels and an inflection's ending."""
    w = word.lower()
    stem = re.sub(r"[aeiouy]+$", "", w)
    return rf"{re.escape(w)}s?|{re.escape(stem if len(stem) >= 4 else w)}[aeiouy]{{0,2}}{INFLECTED}"


def same_word(a: str, b: str) -> bool:
    """Whether two words are one word, or one is a form of the other (word_forms)."""
    return bool(re.fullmatch(word_forms(a), b, re.I) or re.fullmatch(word_forms(b), a, re.I))
