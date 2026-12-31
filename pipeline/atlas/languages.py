"""What each language calls things and how it builds a name: world/names/languages.yaml (M315).

Until M315 the build had a table or an if-chain per language in city.py (station and line names), streets.py (how a
street's name is put together) and naming.py (a person's name), and a language missing from one silently got no
name. Every language now has one row that states every key, `null` where it has no such word; the build reads the
row, and the rules that are truly a language's grammar are functions chosen by the rule's name in the row, never by
the language's code. `errors()` is part of build.py --check."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

from . import schema

PATH = Path(__file__).resolve().parents[2] / "world" / "names" / "languages.yaml"
POOL_ONLY = ("ja", "pli", "foreign")  # languages only people are named in: Japanese, Pali for dharma names, foreigners' names
KEYS = ("station", "freight_station", "metro_line", "city_endings", "street", "person", "zh_spelling")
STREET_RULES = ("own", "stem_first", "word_first", "compound")
FORMS = ("family_first", "japanese", "patronymic", "monastic", "plain")
PERSON_KEYS = {"form", "rules", "spelling", "state_form", "house_name_share"}


def all_langs() -> tuple[str, ...]:
    """Every language that needs a row: those a card may be named in, and those only people are named in."""
    return (*schema.values("name_lang"), *POOL_ONLY)


@lru_cache(maxsize=None)
def table() -> dict[str, dict]:
    return (yaml.safe_load(PATH.read_text(encoding="utf-8")) or {}).get("languages") or {} if PATH.exists() else {}


def row(lang: str) -> dict:
    """A language's row. A language without one is refused by --check; here it is an error, never a silent blank."""
    try:
        return table()[lang]
    except KeyError:
        raise ValueError(f"world/names/languages.yaml has no row for {lang}") from None


def named(stem: dict, what: str, *more) -> dict:
    """What is named after `stem` (a place's names by language), in every language that has the word `what` (station,
    freight_station, metro_line) and the stem a name: {language: name}, in the languages' order."""
    out = {}
    for lang in schema.values("name_lang"):
        fmt = row(lang)[what]
        if fmt and stem.get(lang):
            out[lang] = fmt.format(stem[lang], *more)
    return out


def with_rule(rule: str) -> tuple[str, ...]:
    """The languages whose people are named by a rule (person.rules)."""
    return tuple(lang for lang, r in table().items() if rule in ((r.get("person") or {}).get("rules") or []))


def errors(person_rules: tuple[str, ...] = (), spellings: tuple[str, ...] = (), zh_rules: tuple[str, ...] = ()) -> list[str]:
    """Every language has a row and every row states every key, with a value of its kind; the rules a row names are
    rules the build has (given by the modules that hold them)."""
    out, rows = [], table()
    where = "world/names/languages.yaml"
    for lang in all_langs():
        if lang not in rows:
            out.append(f"{where}: no row for {lang}: a language states what it calls a station, a line and a street and how its people are "
                       f"named (null where it has no such word)")
    for lang, r in rows.items():
        if lang not in all_langs():
            out.append(f"{where}: {lang} is no language of the atlas (schema/enums.json name_lang, or a pool-only language)")
            continue
        if not isinstance(r, dict) or set(r) != set(KEYS):
            out.append(f"{where}: {lang} states exactly {', '.join(KEYS)} (missing: {', '.join(sorted(set(KEYS) - set(r or {}))) or 'none'}; "
                       f"unknown: {', '.join(sorted(set(r or {}) - set(KEYS))) or 'none'})")
            continue
        for k, holes in (("station", 1), ("freight_station", 1), ("metro_line", 2)):
            if r[k] is not None and not (isinstance(r[k], str) and r[k].count("{}") == holes):
                out.append(f"{where}: {lang}.{k} is a name with {holes} place{'s' if holes > 1 else ''} to fill ({{}}), or null")
        if not (isinstance(r["city_endings"], list) and all(isinstance(e, str) and e for e in r["city_endings"])):
            out.append(f"{where}: {lang}.city_endings lists the endings dropped from a city's name (an empty list for none)")
        if r["street"] is not None and r["street"] not in STREET_RULES:
            out.append(f"{where}: {lang}.street is one of {', '.join(STREET_RULES)}, or null")
        p = r["person"]
        if not (isinstance(p, dict) and {"form", "rules", "spelling"} <= set(p) and set(p) <= PERSON_KEYS and p["form"] in FORMS and isinstance(p["rules"], list)):
            out.append(f"{where}: {lang}.person states form (one of {', '.join(FORMS)}), rules (a list) and spelling (a rule, or null)")
            continue
        if person_rules and (bad := [x for x in p["rules"] if x not in person_rules]):
            out.append(f"{where}: {lang}.person.rules names {', '.join(map(str, bad))}, no rule of atlas/naming.py RULES ({', '.join(person_rules)})")
        if spellings and p["spelling"] is not None and p["spelling"] not in spellings:
            out.append(f"{where}: {lang}.person.spelling is one of {', '.join(spellings)}, or null")
        if zh_rules and r["zh_spelling"] is not None and r["zh_spelling"] not in zh_rules:
            out.append(f"{where}: {lang}.zh_spelling is one of {', '.join(zh_rules)}, or null")
    return out
