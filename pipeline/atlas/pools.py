"""The name pools of M254 (world/names/pools/*.yaml; rules in docs/names.md): loading and checking.

A pool file gives one language's names, or a layer of them:

    lang: art-x-ranova
    part: highland given names            # what the file holds, for people reading it
    tags: {highland: 高原, coast: 沿海}    # the tags its entries may carry, each with a gloss
    given:  [{o: Tahiry, zh: 塔希里, sex: m, freq: 3, era: 1960-2010, tags: [highland], meaning: 希望}, …]
    family: [{o: Rakotomalala, zh: 拉科托马拉拉, freq: 4, tags: [highland], meaning: …}, …]
    layers: {christian: {given: […]}, …}  # names only some people take (docs/names.md 第三节)

`errors(paths)` returns every problem; the build and `python pipeline/tools/pools.py check` both use it.
"""
from __future__ import annotations

import collections
import re
from pathlib import Path

from . import languages, schema
from .translit import SPELLERS
from .world import load_yaml

ROOT = Path(__file__).resolve().parents[2]
POOLS = ROOT / "world" / "names" / "pools"
# the languages a pool may be of: those a card may be named in (schema/enums.json name_lang) and three that only people
# are named in (Japanese, Pali for dharma names, and the pool of foreigners' names)
LANGS = set(languages.all_langs())
FEMININE = re.compile(r"[娜娅莉妮琳丽黛莎蕾]")  # characters a transcribed man's name does not use
CJK = re.compile(r"[\u3400-\u9fff·]+")
REAL = re.compile(r"马达加斯加|非洲|印度|阿拉伯|中国|美国|\b(?:Madagascar|Africa|India|Arab|China|America)\b")
ERA = re.compile(r"^(1[89]\d\d|20[0-5]\d)-(1[89]\d\d|20[0-5]\d)$")
KEYS = {"o", "zh", "sex", "freq", "era", "tags", "meaning", "note"}
WEIGHT = {5: 16, 4: 8, 3: 4, 2: 2, 1: 1}  # draw weight by commonness


def load(paths: list[Path] | None = None) -> list[tuple[Path, dict]]:
    paths = paths or sorted(POOLS.glob("*.yaml"))
    return [(p, load_yaml(open(p, encoding="utf-8")) or {}) for p in paths]


def entries(doc: dict):
    """(kind, layer or '', entry) for every name in a pool file."""
    for kind in ("given", "family"):
        for e in doc.get(kind) or []:
            yield kind, "", e
    for layer, spec in (doc.get("layers") or {}).items():
        for kind in ("given", "family"):
            for e in (spec or {}).get(kind) or []:
                yield kind, layer, e


def errors(paths: list[Path] | None = None) -> list[str]:
    out: list[str] = []
    seen: dict[tuple[str, str, str], str] = {}  # (lang, kind, o; with zh for Chinese and Japanese) → file
    zh_of: dict[tuple[str, str], set[str]] = collections.defaultdict(set)  # (lang, o) → its Chinese spellings
    for path, doc in load(paths):
        f = path.name
        lang = doc.get("lang")
        if lang not in LANGS:
            out.append(f"{f}: lang {lang!r} is not one of {sorted(LANGS)}")
            continue
        tags = set(doc.get("tags") or {})
        if not doc.get("part"):
            out.append(f"{f}: part (what the file holds) is missing")
        for kind, layer, e in entries(doc):
            where = f"{f}: {kind}{'/' + layer if layer else ''} {e.get('o') if isinstance(e, dict) else e!r}"
            if not isinstance(e, dict):
                out.append(f"{where}: an entry is a mapping")
                continue
            if extra := set(e) - KEYS:
                out.append(f"{where}: unknown keys {sorted(extra)}")
            o, zh = e.get("o"), e.get("zh")
            if not o or not isinstance(o, str):
                out.append(f"{where}: o (the name as written) is missing")
                continue
            if not zh or not isinstance(zh, str) or not CJK.fullmatch(zh):
                out.append(f"{where}: zh must be written in Han characters")
                continue
            if kind == "given" and e.get("sex") not in ("m", "f", "u"):
                out.append(f"{where}: sex is m, f or u")
            if kind == "family" and e.get("sex") not in (None, "m", "f", "u"):
                out.append(f"{where}: sex is m, f or u")
            if e.get("freq") not in WEIGHT:
                out.append(f"{where}: freq is 1–5")
            if (era := e.get("era")) is not None:
                m = ERA.match(str(era))
                if not m or int(m.group(1)) > int(m.group(2)):
                    out.append(f"{where}: era is a range of birth years, like 1960-2010")
            if bad := set(e.get("tags") or []) - tags:
                out.append(f"{where}: tags {sorted(bad)} are not among the file's tags")
            if REAL.search(o + zh):
                out.append(f"{where}: names a real place")
            if lang not in ("zh", "ja") and e.get("sex") == "m" and FEMININE.search(zh):
                out.append(f"{where}: a man's name does not use 娜娅莉妮琳丽黛莎蕾")
            if (spell := SPELLERS.get(languages.row(lang)["zh_spelling"])) and not re.search(r"[^a-zA-Z'\- ]", o):  # a language spelled by rule
                want = "".join(spell(w, e.get("sex", "u") if kind == "given" else "u") for w in re.split(r"[-' ]", o) if w)
                if zh != want:
                    out.append(f"{where}: zh {zh} should be {want} (pipeline/atlas/translit.py)")
            # Chinese and Japanese homophones written differently are different names (梓涵, 子涵)
            key = (lang, kind + ("/" + layer if layer else ""), o + ("|" + zh if lang in ("zh", "ja") else ""))
            if key in seen:
                out.append(f"{where}: also in {seen[key]}")
            seen[key] = f
            zh_of[(lang, o)].add(zh)
    for (lang, o), zs in zh_of.items():
        if len(zs) > 1 and lang not in ("zh", "ja"):
            out.append(f"{lang} {o}: spelled {'、'.join(sorted(zs))}; one name has one spelling in zh")
    return out


def summary(paths: list[Path] | None = None) -> dict[str, collections.Counter]:
    c: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for _, doc in load(paths):
        for kind, layer, _e in entries(doc):
            c[doc.get("lang", "?")][kind + ("/" + layer if layer else "")] += 1
    return c
