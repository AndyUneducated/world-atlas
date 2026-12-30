"""Card text against the build (M143): `verify.py` runs these on the merged entities.

- names: a name is short and has no full stop
- zh and en: the figures in a card's Chinese and English text are the same figures
- site sizes: a size a place's card quotes is the size it is drawn at
- a generated metro line's record: see check_generated_line_records

Until M314 this module also read records (世界最长的…) and a line's structures and river crossings out of the prose and
compared them with the build. Those are fields now: a record is declared (`records:`) and a figure is a token the build
fills (atlas/figures.py), so there is nothing to compare, on any machine."""
from __future__ import annotations

import re

STREETS = ("arterial_street", "collector_street")
HEDGES = ("之一", "仅次于", "第二", "曾是", "原是", "一度", "当时")


def check_generated_line_records(ents: dict) -> dict[str, list[str]]:
    """What is left of the old reading of records from prose (M314 moved the rest to fields and tokens,
    atlas/figures.py): a metro line is drawn by its region from the generator's `lines` and has no source record of
    its own, so its card can declare no `records` and its text is not refreshed by --text. This is the one check
    left that reads a fact out of prose; it is declared to stay until M316 (one pipeline for the full build and the
    text refresh), when such lines become source records and take `records` and tokens like any other card. Until
    then the one record their text claims is still read from it: 「世界(上)最短的地铁线」 is the shortest
    metro line of the build."""
    metros = [e for e in ents.values() if e.get("kind") == "route" and e.get("network") == "metro" and (e.get("stats") or {}).get("length_km")]
    bad = []
    for e in metros:
        text = "\n".join((e.get(k) or {}).get("zh", "") for k in ("notes", "background") if isinstance(e.get(k), dict))
        for m in re.finditer(r"世界(?:上)?最短的地铁线", text):
            if any(h in text[max(0, m.start() - 12): m.end() + 4] for h in HEDGES):
                continue
            best = min(metros, key=lambda r: r["stats"]["length_km"])
            if best["stats"]["length_km"] < e["stats"]["length_km"]:
                bad.append(f"{e['names']['zh']}: 「{m.group(0)}」 is {best['names']['zh']} ({best['stats']['length_km']:g} against {e['stats']['length_km']:g})")
    return {"a generated metro line's record holds (the lines no source record describes)": bad}


ZH_DIGIT = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def _zh_numeral(s: str) -> float:
    total = sec = cur = 0
    for ch in s:
        if ch in ZH_DIGIT:
            cur = ZH_DIGIT[ch]
        elif ch in "十百千":
            sec += (cur or 1) * {"十": 10, "百": 100, "千": 1000}[ch]
            cur = 0
        elif ch == "万":
            total += (sec + cur) * 10000
            sec = cur = 0
    return float(total + sec + cur)


UNIT_NUM = r"(\d[\d,]*(?:\.\d+)?|(?<![数几上零一二两三四五六七八九十百千万])[零一二两三四五六七八九十百千万]+)"
EN_NUM = r"(\d[\d,]*(?:\.\d+)?)"
SCALE = {"万": 1e4, "亿": 1e8, "thousand": 1e3, "million": 1e6, "billion": 1e9}
# the same quantity in each language: a figure is compared only with figures of the same unit
ZH_UNITS = [("km2", UNIT_NUM + r"\s?(万)?\s?平方公里"), ("kmh", r"时速\s?" + UNIT_NUM + r"\s?公里"),
            ("km", UNIT_NUM + r"(?:多)?\s?公里(?!每)"), ("m", UNIT_NUM + r"(?:多)?\s?米(?![³²])"), ("pct", r"(\d[\d.]*)\s?%"),
            ("usd", UNIT_NUM + r"\s?(亿|万)\s?美元")]
EN_UNITS = [("km2", EN_NUM + r"\s?(thousand|million)?\s?(?:km²|square kilometres)"), ("kmh", EN_NUM + r"\s?km/h"),
            ("km", EN_NUM + r"\s?(?:km|kilometres)(?!²|/h)"), ("m", EN_NUM + r"\s?(?:m|metres)\b(?![²³])"), ("pct", r"(\d[\d.]*)\s?%"),
            ("usd", r"(?:US)?\$\s?" + EN_NUM + r"\s?(billion|million)?|" + EN_NUM + r"\s?(billion|million)? (?:US )?dollars")]


def _figures(t: str, units) -> dict[str, set[float]]:
    out: dict[str, set[float]] = {}
    for unit, pat in units:
        for m in re.finditer(pat, t):
            g = [x for x in m.groups() if x]
            if not g:
                continue
            raw = g[0].replace(",", "")
            v = (float(raw) if re.fullmatch(r"[\d.]+", raw) else _zh_numeral(raw)) * (SCALE.get(g[1], 1) if len(g) > 1 else 1)
            if v >= 10:  # below 10 the spoken forms (九公里半, 一米七二, 两公里多) read too loosely to compare
                out.setdefault(unit, set()).add(v)
    return out


def check_names(ents: dict) -> dict[str, list[str]]:
    """A name is a name: short and without a full stop (M143: a script once wrote a route's background into the
    next route's name)."""
    bad = [f"{e['id']} {lang}: {v[:30]}…" for e in ents.values() for lang, v in (e.get("names") or {}).items()
           if isinstance(v, str) and (re.search(r"[。；]", v) or len(v) > (40 if lang == "zh" else 160) or re.search(r"[a-z]\. [A-Z][a-z]", v))]
    return {"names are names": bad}


def check_bilingual(ents: dict) -> dict[str, list[str]]:
    """A card's Chinese and English text give the same figures: for each unit (km, m, km², km/h, %, US$), a figure in
    one language with no match (3%) in the other while the other has a figure of that unit with no match either, the
    sign of a number changed in one language only (M137–M142 caught several by hand)."""
    bad = []
    for e in ents.values():
        if e.get("kind") == "route" and e.get("network") in STREETS:
            continue
        for key in ("notes", "background", "wonder"):
            f = e.get(key)
            if not isinstance(f, dict) or not f.get("zh") or not f.get("en"):
                continue
            zh, en = _figures(f["zh"], ZH_UNITS), _figures(f["en"], EN_UNITS)
            for unit in zh.keys() & en.keys():
                near = lambda v, others: any(abs(v - o) <= 0.03 * max(v, o) for o in others)  # noqa: E731
                oz = sorted(v for v in zh[unit] if not near(v, en[unit]))
                oe = sorted(v for v in en[unit] if not near(v, zh[unit]))
                if oz and oe:
                    bad.append(f"{e['names']['zh']} ({e['id']}) {key}: {unit} zh {oz[:3]}, en {oe[:3]}")
    return {"zh and en give the same figures": bad}


SIZE_NUM = r"(\d[\d,]*(?:\.\d+)?)\s?(米|公里)"
LONG_WIDE = [re.compile(r"长(?:约|近|达)?\s?" + SIZE_NUM + r"[，、 ]{0,2}(?:而)?宽(?:约|近|达)?\s?" + SIZE_NUM),
             re.compile(SIZE_NUM + r"\s?(?:长|×|x|乘)[、，]?\s?" + SIZE_NUM)]
RUNWAY = re.compile(r"跑道(?:长|全长)?(?:约|近|达)?\s?" + SIZE_NUM)
GROUND = re.compile(r"占地(?:约|近|达)?\s?(\d[\d,]*(?:\.\d+)?)\s?(公顷|平方公里|平方米|亩)")
GROUND_M2 = {"公顷": 1e4, "平方公里": 1e6, "平方米": 1.0, "亩": 666.7}


def check_site_sizes(places: dict) -> dict[str, list[str]]:
    """A size a place's card quotes is the size it is drawn at (site.size_m, often from its building type):
    length and width as given, a runway within 15% of the long side, a ground area within a factor of two.
    So a type's or a site's size cannot change under a card that states it."""
    metres = lambda v, unit: float(v.replace(",", "")) * (1000 if unit == "公里" else 1)  # noqa: E731
    bad = []
    for pid, p in places.items():
        size, t = (p.get("site") or {}).get("size_m"), (p.get("notes") or {}).get("zh", "")
        if not size or not t:
            continue
        for m in (m for pat in LONG_WIDE for m in pat.finditer(t)):
            if sorted([metres(m[1], m[2]), metres(m[3], m[4])]) != sorted(size):
                bad.append(f"{pid} {p['names']['zh']}: the card says {m[0]}, the site is {size[0]:g} × {size[1]:g} m")
        for m in RUNWAY.finditer(t):
            if abs(metres(m[1], m[2]) - max(size)) > 0.15 * max(size):
                bad.append(f"{pid} {p['names']['zh']}: the card says {m[0]}, the site is {max(size):g} m long")
        for m in GROUND.finditer(t):
            if not 0.5 <= float(m[1].replace(",", "")) * GROUND_M2[m[2]] / (size[0] * size[1]) <= 2:
                bad.append(f"{pid} {p['names']['zh']}: the card says {m[0]}, the site covers {size[0] * size[1] / 1e4:g} ha")
    return {"sizes in the text are the sizes drawn": bad}
