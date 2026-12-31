"""Figures and records in card text (M314, docs/engineering.md principle 5): the text does not hold them, it names them.

A card's text quotes what the build measured (a line's length, its longest bridge, an island's area, a force's
strength) with a token the build fills from the field, as `[[id]]` is filled with a name:

    {{stats.length_km~10}}                  a field of this card, rounded to the nearest 10 (~10- down, ~10+ up)
    {{rte_xxxxxx.structures.bridge.km~1}}   a field of another card
    {{stats.area_km2_mapped/10000~0.1}}     scaled (/ or *) before rounding: 万平方公里
    {{structures.bridge.names}}             a text field: the name in the language of the text
    {{record:longest_bridge@world}}         a record this card holds: 世界最长的桥梁, longest bridge in the world
    {{record:longest_tunnel@region:name}}   … in its region, by the region's name: 伊尔马拉岛最长的隧道 (the forms a
                                            scope has: word, name, its "the island's longest tunnel", …)
    {{rte_xxxxxx.record:longest_bridge@world}}   a record another card holds, said in this card's text

A number is produced bare (the unit stays in the text): plain digits in Chinese, thousands separators elsewhere.
A record's token produces the scope's words with the record's name, so the scope said and the scope checked are one:
the world's words are in schema/enums.json (`record_scope`), a region's in its generator file (`called`: word, name
and any other form a token may ask for); a record's name is in `record_kind`.

A record is a field: the card that holds it says `records: [{record, scope}]` and its own text carries the token;
another card's text names the holder in the token, and the build checks that card holds it. RECORDS below says what
each record measures and who competes for it.

    fill(entities, world)          the cards stage (cardstage.py figures-in-text): after every card exists and each knows where it
                                   belongs, before the cards are held to the facts and written; a token that cannot be
                                   filled stops the build. Tokens work in the text of every kind of card.
    source_errors(world)           build.py --check: token syntax, ids, paths and records on the sources of every kind,
                                   and the regions' and the enumerations' words
    record_errors, quote_errors, claim_errors, unfilled_errors
                                   rows of atlas/checks.py: records hold and say whose they are; the old way of writing is
                                   refused (quote_errors and claim_errors say exactly what is detected); no `{{` is left
"""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal
from typing import Callable

from . import debt, schema

TOKEN = re.compile(r"\{\{(.*?)\}\}")
ID = "(?:" + schema.ids()["loose"] + ")"  # the grammar of an id: schema/card.json `ids`
PATH = re.compile(r"^(?P<path>[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*)(?:(?P<op>[/*])(?P<by>\d+(?:\.\d+)?))?(?:~(?P<step>\d+(?:\.\d+)?)(?P<way>[+-])?)?$")
RECORD = re.compile(r"^(?:(?P<card>" + ID + r")\.)?record:(?P<key>[a-z][a-z0-9_]*)@(?P<scope>[a-z_]+)(?::(?P<form>[a-z_]+))?$")
LANGS = ("zh", "en")
TEXTS = ("notes", "background", "wonder")  # the text fields a card quotes its own figures in
POLAR_LAT = 66.5  # a road or river whose middle lies beyond a polar circle
ROUNDING = {None: ROUND_HALF_UP, "-": ROUND_FLOOR, "+": ROUND_CEILING}

ROADS = ("national_expressway", "territorial_expressway", "territorial_highway", "municipal_road")
EXPRESSWAYS = ("national_expressway", "territorial_expressway")
RAILS = ("intercity_rail", "freight_rail")
STREETS = ("arterial_street", "collector_street")


# ---- tokens ----------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Figure:
    card: str | None  # another card's id, or None for the card the text is on
    path: tuple[str, ...]
    op: str | None
    by: str | None
    step: str | None
    way: str | None = None  # None to the nearest step, "-" down, "+" up


@dataclass(frozen=True)
class Claim:
    card: str | None  # the card that holds the record, or None for the card the text is on
    key: str
    scope: str
    form: str  # which of the scope's words: word, or another form the scope has (name, …)


def parse(body: str, known: Callable[[str], bool]) -> Figure | Claim | str:
    """A token's inside as what it asks for, or a sentence saying what is wrong with it. `known` says whether a
    word is a card's id (the first step of a path may be one)."""
    if m := RECORD.match(body):
        if m["card"] and not known(m["card"]):
            return f"{m['card']} is not a card"
        if m["key"] not in schema.values("record_kind"):
            return f"{m['key']} is not a record (schema/enums.json `record_kind`)"
        if m["scope"] not in schema.values("record_scope"):
            return f"{m['scope']} is not a scope (schema/enums.json `record_scope`)"
        if m["form"] == "also":
            return "`also` is not a form of a scope's words"
        return Claim(m["card"], m["key"], m["scope"], m["form"] or "word")
    card = None
    if (i := re.match(ID + r"\.", body)) and known(i.group(0)[:-1]):
        card, body = i.group(0)[:-1], body[i.end():]
    if not (m := PATH.match(body)):
        return ("not a token: write {{field.path}} or {{id.field.path}}, with /N or *N and ~step (~step- down, ~step+ up) if wanted, "
                "or {{record:key@scope}}, {{record:key@scope:form}}, {{id.record:key@scope}}")
    if m["by"] is not None and Decimal(m["by"]) == 0 or m["step"] is not None and Decimal(m["step"]) == 0:
        return "a scale or a rounding step of 0"
    return Figure(card, tuple(m["path"].split(".")), m["op"], m["by"], m["step"], m["way"])


def number(v, f: Figure, lang: str) -> str:
    """A number as text writes it: scaled, rounded to the step (to the nearest, half up; or down, or up) with the
    step's decimals; plain digits in Chinese, thousands separators elsewhere."""
    d = Decimal(repr(v)) if isinstance(v, float) else Decimal(v)
    if f.op:
        d = d / Decimal(f.by) if f.op == "/" else d * Decimal(f.by)
    if f.step:
        step = Decimal(f.step)
        d = (d / step).quantize(Decimal(1), rounding=ROUNDING[f.way]) * step
        places = max(0, -step.as_tuple().exponent)
    else:
        d = d.normalize()
        places = max(0, -d.as_tuple().exponent)
    return f"{d:.{places}f}" if lang == "zh" else f"{d:,.{places}f}"


def _value(card: dict, path: tuple[str, ...]):
    cur = card
    for step in path:
        if not isinstance(cur, dict) or step not in cur:
            return None
        cur = cur[step]
    return cur


def regions(world, e: dict) -> frozenset:
    """The regions (world/generator/<name>.yaml: an island, a territory) a card is built in: those its place in the
    world names (itself, its ancestors, its state, the states it spans, where it stands)."""
    roots = {g["territory"]: g["_region"] for g in world.generators}
    out = set()
    for i in (e.get("id"), *(e.get("ancestors") or []), e.get("state"), *(e.get("spans") or []), e.get("parent"), e.get("in")):
        if i in roots:
            out.add(roots[i])
        elif i and (g := world.region_of(i)):
            out.add(g["_region"])
    return frozenset(out)


def words(world, scope: str, card: dict) -> tuple[dict | None, str | None]:
    """What text calls a scope, by form ({word: {zh, en}, name: …}): the world's from the enumeration, a region's
    from the generator of the one region the card is in. (None, why) where there is none."""
    if scope == "world":
        return schema.names("record_scope")["world"]["called"], None
    home = regions(world, card)
    if len(home) != 1:
        return None, f"{card.get('id')} is in {len(home) or 'no'} region{'s' if len(home) != 1 else ''}: a region's record is said of a card in one"
    spec = next(g for g in world.generators if g["_region"] in home)
    return {k: v for k, v in (spec.get("called") or {}).items() if k != "also"}, None


def phrase(world, tok: Claim, holder: dict, lang: str) -> tuple[str | None, str | None]:
    """A record as text says it: 世界最长的桥梁, longest bridge in the world."""
    name = schema.names("record_kind")[tok.key].get(lang)
    called, why = words(world, tok.scope, holder)
    if why:
        return None, why
    if not name or not isinstance((called.get(tok.form) or {}).get(lang), str):
        return None, (f"the {tok.scope}" + (f" of {holder.get('id')}" if tok.scope != "world" else "") + f" has no form `{tok.form}` in {lang} "
                      f"(`called` in {'schema/enums.json record_scope' if tok.scope == 'world' else 'its generator file'})")
    said = called[tok.form][lang]
    return (said + name if lang == "zh" else f"{said} {name}" if said.endswith("'s") else f"{name} {said}"), None


def _resolve(tok, eid: str, lang: str, entities: dict, world) -> tuple[str | None, str | None]:
    """(the text a token becomes, None) or (None, what is wrong)."""
    of = tok.card or eid
    if isinstance(tok, Claim):
        return phrase(world, tok, entities.get(of) or {}, lang)
    v = _value(entities.get(of) or {}, tok.path)
    if v is None:
        return None, f"{of} has no {'.'.join(tok.path)}"
    if isinstance(v, dict):
        if tok.op or tok.step:
            return None, f"{'.'.join(tok.path)} is a text: it takes no scale or rounding"
        return (v[lang], None) if isinstance(v.get(lang), str) else (None, f"{of}: {'.'.join(tok.path)} has no {lang} text")
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None, f"{of}: {'.'.join(tok.path)} is not a number or a text"
    return number(v, tok, lang), None


def worded(text: str, lang: str, world, card: dict, cards: dict) -> str:
    """A source text with its record tokens spelled out (a figure's token is left): for what reads the sources for
    words, not numbers (flagcheck's "meanings sourced"). `card` is the record the text is on, `cards` the built cards
    (a record another card holds is worded by where that card belongs); a token that cannot be worded is left."""
    def one(m):
        tok = parse(m.group(1), cards.__contains__)
        if not isinstance(tok, Claim):
            return m.group(0)
        return phrase(world, tok, cards[tok.card] if tok.card else card, lang)[0] or m.group(0)
    return TOKEN.sub(one, text) if "{{" in text else text


def texts(o, at: str = ""):
    """Every string of a record with where it is and the language it is in (None outside a {zh, en} text):
    (container, key, path, lang)."""
    if isinstance(o, dict):
        for k, v in o.items():
            here = f"{at}.{k}" if at else str(k)
            if isinstance(v, str):
                yield o, k, here, (k if k in LANGS else None)
            else:
                yield from texts(v, here)
    elif isinstance(o, list):
        for n, v in enumerate(o):
            if isinstance(v, str):
                yield o, n, f"{at}[{n}]", None
            else:
                yield from texts(v, f"{at}[{n}]")


def sources(world):
    """Every source record that becomes a card: (kind, id, the record without the loader's own keys)."""
    for kind, records in world.records_by_kind():
        for rid, r in records.items():
            yield kind, rid, {k: v for k, v in r.items() if not str(k).startswith("_")}
    # M316: a generated metro line's text is written in its generator, which is its source record for text
    for rid, r in world.generated_text().items():
        yield "route", rid, r


def fill(entities: dict, world) -> list[str]:
    """Fill every token in every card's text, in place. Returns what could not be filled: the build stops on it."""
    bad: list[str] = []
    for eid, e in entities.items():
        for k, v in e.items():  # a card's text may be the sources' own object (build.py copy_text): fill a copy, the sources keep their tokens
            if isinstance(v, (dict, list)) and any("{{" in box[key] for box, key, _, _ in texts(v)):
                e[k] = copy.deepcopy(v)
        for box, key, at, lang in texts(e):
            s = box[key]
            if "{{" not in s:
                continue
            if lang is None:
                bad.append(f"{eid} {at}: a {{{{token}}}} outside a zh or en text")
                continue

            def one(m, at=at, lang=lang):
                tok = parse(m.group(1), entities.__contains__)
                if isinstance(tok, str):
                    bad.append(f"{eid} {at}: {m.group(0)}: {tok}")
                    return m.group(0)
                out, why = _resolve(tok, eid, lang, entities, world)
                if why:
                    bad.append(f"{eid} {at}: {m.group(0)} cannot be filled: {why}")
                    return m.group(0)
                return out

            box[key] = TOKEN.sub(one, s)
    return bad


def filled(value, eid: str, entities: dict, world):
    """A source value as the build writes it: a copy with its tokens filled (what cannot be filled is left, and
    fill reports it). verify.py compares the sources with the finished cards through this (build.py source_key_errors)."""
    if not any("{{" in box[key] for box, key, _, _ in texts({"v": value})):
        return value
    box = {"v": copy.deepcopy(value)}
    for inner, key, _, lang in texts(box):
        if lang and "{{" in inner[key]:
            def one(m, lang=lang):
                tok = parse(m.group(1), entities.__contains__)
                return m.group(0) if isinstance(tok, str) else _resolve(tok, eid, lang, entities, world)[0] or m.group(0)
            inner[key] = TOKEN.sub(one, inner[key])
    return box["v"]


# ---- on the sources alone (--check) -------------------------------------------------------------------------------------

def _type_at(kind_name: str, path: tuple[str, ...]):
    """The type the definition gives a path of a kind's card, or None."""
    fields = schema.card_fields(kind_name)
    if path[0] not in fields:
        return None
    node = schema.resolve(fields[path[0]][0])
    for step in path[1:]:
        if node["t"] == "obj":
            below = schema.fields_of(node)
            if step not in below:
                return None
            node = schema.resolve(below[step][0])
        elif node["t"] == "map":
            node = schema.resolve(node["of"])
        else:
            return None
    return node


def _text_pair(v) -> bool:
    return isinstance(v, dict) and all(isinstance(v.get(lang), str) and v[lang] for lang in LANGS)


def word_errors(world) -> list[str]:
    """The words tokens write are all there: every record has a table entry and every entry a record; the world and
    every region say what text calls them (`called.word`, zh and en; other forms as they like), and their `also`
    (other words for them, refused before a record's name) names for each the form a token writes instead."""
    kinds = schema.names("record_kind")
    bad = [f"schema/enums.json: record {k} has no entry in atlas/figures.py RECORDS (what it measures, who competes)" for k in kinds if k not in RECORDS]
    bad += [f"atlas/figures.py RECORDS: {k} is not in schema/enums.json `record_kind`" for k in RECORDS if k not in kinds]
    for k, row in kinds.items():
        also = row.get("also") or {}
        if not isinstance(also, dict) or set(also) - set(LANGS) or not all(isinstance(v, list) and all(isinstance(x, str) and x for x in v) for v in also.values()):
            bad.append(f"schema/enums.json record_kind {k}: `also` lists other wordings of its name, {{zh: […], en: […]}}")
    homes = [("schema/enums.json record_scope world", schema.names("record_scope")["world"])]
    homes += [(f"world/generator/{g['_region']}.yaml", g) for g in world.generators]
    for where, home in homes:
        called = home.get("called")
        if not isinstance(called, dict) or not _text_pair(called.get("word")):
            bad.append(f"{where}: `called.word` (zh, en) says what card text calls it where it states a record's scope: "
                       f"{{word: {{zh: 全岛, en: on the island}}, name: {{zh: …, en: on …}}}}")
            continue
        also = called.get("also") or {}
        forms = {k: v for k, v in called.items() if k != "also"}
        bad += [f"{where}: called.{k} is a text (zh, en)" for k, v in forms.items() if not _text_pair(v)]
        if not isinstance(also, dict) or set(also) - set(LANGS) or not all(isinstance(v, dict) for v in also.values()):
            bad.append(f"{where}: `also` maps other words for it to the form a token writes instead, {{zh: {{岛上: word}}, en: {{\"island's\": word}}}}")
            continue
        bad += [f"{where}: also.{lang}: {w!r} stands for the form {f!r}, which it does not have" for lang, row in also.items() for w, f in row.items() if f not in forms]
    return bad


def source_errors(world) -> list[str]:
    """build.py --check, on the sources of every kind of card: every token is well formed and in a zh or en text;
    a figure names a card that exists and a path its kind's definition gives a number or a text; a record names a
    record and a scope of the enumerations, and a holder that exists and is of the record's kind; and a card's
    `records` are records of its kind. Each fault names the card, the field and the token."""
    bad = word_errors(world)
    kind_of = {rid: kind for kind, rid, _ in sources(world)}
    for kind, rid, r in sources(world):
        for box, key, at, lang in texts(r):
            s = box[key]
            if "{{" not in s and "}}" not in s:
                continue
            if lang is None:
                bad.append(f"{rid} {at}: a {{{{token}}}} outside a zh or en text")
                continue
            if "{{" in TOKEN.sub("", s) or "}}" in TOKEN.sub("", s):
                bad.append(f"{rid} {at}: a stray {{{{ or }}}}")
            for m in TOKEN.finditer(s):
                tok = parse(m.group(1), kind_of.__contains__)
                where = f"{rid} {at}: {m.group(0)}"
                if isinstance(tok, str):
                    bad.append(f"{where}: {tok}")
                elif isinstance(tok, Claim):
                    of = kind_of[tok.card or rid]
                    if of != RECORDS[tok.key].kind:
                        bad.append(f"{where}: {tok.key} is a record of a {RECORDS[tok.key].kind}, and {tok.card or rid} is a {of}"
                                   + ("" if tok.card else f": say whose record it is, {{{{<id>.record:{tok.key}@{tok.scope}}}}}"))
                    elif tok.card == rid:
                        bad.append(f"{where}: the card's own record is written without its id")
                else:
                    of = kind_of[tok.card or rid]
                    node = _type_at(of, tok.path)
                    path = ".".join(tok.path)
                    if node is None:
                        unknown = re.fullmatch(ID, tok.path[0]) and not tok.card
                        bad.append(f"{where}: " + (f"{tok.path[0]} is not a card" if unknown else f"{tok.card or rid} is a {of}, which has no field {path} (schema/kinds/{of}.json)"))
                    elif node["t"] not in ("num", "int", "text"):
                        bad.append(f"{where}: {path} of a {of} is not a number or a text")
                    elif node["t"] == "text" and (tok.op or tok.step):
                        bad.append(f"{where}: {path} is a text: it takes no scale or rounding")
        for row in r.get("records") or []:
            if isinstance(row, dict) and row.get("record") in RECORDS and kind != RECORDS[row["record"]].kind:
                bad.append(f"{rid}: records: {row['record']} is a record of a {RECORDS[row['record']].kind}")
    return bad


# ---- records -----------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Record:
    """What a record measures and who competes for it. `figure` is the field measured (a token path), `fits` says
    which cards of `kind` compete, `least` turns the record round (the shortest)."""
    kind: str
    figure: str
    fits: Callable[[dict], bool]
    least: bool = False

    def measure(self, e: dict):
        v = _value(e, tuple(self.figure.split(".")))
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _net(*networks: str) -> Callable[[dict], bool]:
    return lambda e: e.get("network") in networks


def _wheeled(e: dict) -> bool:
    return e.get("network") in RAILS and not e.get("maglev") and (e.get("network") != "freight_rail" or bool(e.get("conventional")))


def _polar(e: dict) -> bool:
    return abs((e.get("center") or [0, 0])[1]) >= POLAR_LAT


def _line(e: dict) -> bool:
    return e.get("network") not in STREETS


def _dry(e: dict) -> bool:
    """A line whose longest tunnel is not under the sea (stats.undersea_tunnel_km says which are)."""
    return _line(e) and "undersea_tunnel_km" not in (e.get("stats") or {})


def _sub(*subtypes: str) -> Callable[[dict], bool]:
    return lambda e: e.get("subtype") in subtypes


# how text calls a line's structures of each kind, where it says one is the line's longest
STRUCTURE_WORDS = {"bridge": ("特大桥|高架桥|跨海大桥|大桥|桥", "bridge|viaduct"), "tunnel": ("隧道", "tunnel"), "snow_shed": ("防雪棚", "snow shed|shed")}
LENGTH, BRIDGE, TUNNEL, SHED = "stats.length_km", "structures.bridge.km", "structures.tunnel.km", "structures.snow_shed.km"
RECORDS: dict[str, Record] = {
    "longest_expressway": Record("route", LENGTH, _net(*EXPRESSWAYS)),
    "longest_polar_expressway": Record("route", LENGTH, lambda e: e.get("network") in EXPRESSWAYS and _polar(e)),
    "longest_road": Record("route", LENGTH, _net(*ROADS)),
    "longest_railway": Record("route", LENGTH, _net(*RAILS)),
    "longest_wheeled_railway": Record("route", LENGTH, _wheeled),
    "longest_conventional_railway": Record("route", LENGTH, lambda e: e.get("network") == "intercity_rail" and bool(e.get("conventional"))),
    "fastest_railway": Record("route", "tech.operating_speed_kmh", _net(*RAILS)),
    "longest_bridge": Record("route", BRIDGE, _line),
    "longest_road_bridge": Record("route", BRIDGE, _net(*ROADS)),
    "longest_railway_bridge": Record("route", BRIDGE, _net(*RAILS)),
    "longest_wheeled_railway_bridge": Record("route", BRIDGE, _wheeled),
    "longest_tunnel": Record("route", TUNNEL, _line),
    "longest_road_tunnel": Record("route", TUNNEL, _net(*ROADS)),
    "longest_railway_tunnel": Record("route", TUNNEL, _net(*RAILS)),
    "longest_mountain_tunnel": Record("route", TUNNEL, _dry),
    "longest_road_mountain_tunnel": Record("route", TUNNEL, lambda e: e.get("network") in ROADS and _dry(e)),
    "longest_snow_shed": Record("route", SHED, _line),
    "longest_railway_snow_shed": Record("route", SHED, _net(*RAILS)),
    "largest_island": Record("natural", "stats.area_km2_mapped", _sub("island")),
    "largest_lake": Record("natural", "stats.area_km2_mapped", _sub("lake")),
    "largest_ice_cap": Record("natural", "stats.area_km2_mapped", _sub("glacier")),
    "longest_river": Record("natural", "stats.length_km", _sub("river")),
    "longest_polar_river": Record("natural", "stats.length_km", lambda e: e.get("subtype") == "river" and _polar(e)),
    "highest_peak": Record("natural", "stats.elevation_m", _sub("peak")),
    "highest_volcano": Record("natural", "stats.elev_max_m", _sub("volcano")),
    "highest_city": Record("division", "stats.elev_center_m", _sub("locality")),
    "shortest_metro": Record("route", LENGTH, _net("metro"), least=True),
}


class Standing:
    """Who holds what, on the built cards: a record's competitors by kind, each card's regions once."""

    def __init__(self, world, entities: dict):
        from . import linux  # noqa: PLC0415
        self.world, self.entities = world, entities
        # M316: a record is measured by the Linux build's figures (world/registry/linux-build.json), so that it is
        # judged on every machine as the deployed build judges it. A card that has the figure here and none there is
        # noted (`missing`): the record is older than the map, and record_errors says what to run.
        self.pinned = linux.pinned()
        self.missing: set[tuple[str, str]] = set()
        self.by_kind: dict[str, list[dict]] = {}
        self._regions: dict[str, frozenset] = {}
        for e in entities.values():
            if e.get("kind") in {r.kind for r in RECORDS.values()}:
                self.by_kind.setdefault(e["kind"], []).append(e)

    def measure(self, rec, e: dict):
        """A card's figure for a record: the Linux build's. None where the card has none on this machine either."""
        v = self.pinned.get(e["id"], {}).get(rec.figure)
        if v is None and rec.measure(e) is not None:
            self.missing.add((e["id"], rec.figure))
        return v

    def regions(self, e: dict) -> frozenset:
        if e["id"] not in self._regions:
            self._regions[e["id"]] = regions(self.world, e)
        return self._regions[e["id"]]

    def against(self, e: dict, key: str, scope: str) -> str | None:
        """Why a card does not hold a record, or None if it does: it competes for it, has the figure, is in one
        region (for a region's record), and no competitor in the scope has a better figure."""
        rec = RECORDS[key]
        if e.get("kind") != rec.kind or not rec.fits(e) or rec.measure(e) is None:
            return f"{key} does not fit it (it does not compete, or has no {rec.figure})"
        if (mine := self.measure(rec, e)) is None:
            return None  # the record of the Linux build lacks it: record_errors says so once, for all (`missing`)
        home = self.regions(e)
        if scope == "region" and len(home) != 1:
            return f"{key}@region: the card is in {len(home) or 'no'} region{'s' if len(home) != 1 else ''}, and a region's record is held in one"
        best = None
        for x in self.by_kind.get(rec.kind, ()):
            if x is e or not rec.fits(x) or (v := self.measure(rec, x)) is None or not (scope == "world" or home & self.regions(x)):
                continue
            if (v < mine if rec.least else v > mine) and (best is None or (v < best[0] if rec.least else v > best[0])):
                best = (v, x)
        return f"{key}@{scope} is held by {best[1]['id']} {best[1]['names']['zh']} ({best[0]:g} against {mine:g})" if best else None

    def holder(self, key: str, scope: str, home: frozenset) -> list[dict]:
        """The cards that hold a record in the world, or in a region (the ones `home` shares): one, or several tied."""
        rec = RECORDS[key]
        pool = [x for x in self.by_kind.get(rec.kind, ()) if rec.fits(x) and self.measure(rec, x) is not None
                and (scope == "world" or len(self.regions(x)) == 1 and home & self.regions(x))]
        if not pool:
            return []
        top = (min if rec.least else max)(self.measure(rec, x) for x in pool)
        return [x for x in pool if self.measure(rec, x) == top]


def record_tokens(r: dict):
    """The record tokens of a source record's zh and en text: (path, lang, claim)."""
    for box, k, at, lang in texts({k: v for k, v in r.items() if k != "names"}):
        if lang and "{{" in box[k]:
            for body in TOKEN.findall(box[k]):
                if m := RECORD.match(body):
                    yield at, lang, Claim(m["card"], m["key"], m["scope"], m["form"] or "word")


def record_errors(world, entities: dict) -> list[str]:
    """Every record said anywhere is held, and says whose it is:
    - a record a card declares (`records:`) holds (Standing.against), is listed once, and the card's own text
      carries its token, without an id, in both languages;
    - a record token without an id, in the text of any kind of card, is a record that card declares;
    - a record token with an id names a card that holds the record: the build measures it there, whether or not
      that card's own text says so."""
    standing = Standing(world, entities)
    bad: list[str] = []
    for kind, rid, src in sources(world):
        e = entities.get(rid)
        if e is None:
            continue
        name = e["names"]["zh"]
        declared = [(r["record"], r["scope"]) for r in e.get("records") or []]
        own = {lang: set() for lang in LANGS}
        for at, lang, tok in record_tokens(src):
            if tok.card is None:
                own[lang].add((tok.key, tok.scope))
                if (tok.key, tok.scope) not in declared:
                    bad.append(f"{rid} {name} {at}: {{{{record:{tok.key}@{tok.scope}}}}} is a record the card does not declare (records:); "
                               f"another card's record names its holder: {{{{<id>.record:{tok.key}@{tok.scope}}}}}")
            elif tok.card in entities and tok.key in RECORDS:
                if why := standing.against(entities[tok.card], tok.key, tok.scope):
                    bad.append(f"{rid} {name} {at}: {{{{{tok.card}.record:{tok.key}@{tok.scope}}}}}: {tok.card} {entities[tok.card]['names']['zh']}: {why}")
        for key, scope in dict.fromkeys(declared):
            if declared.count((key, scope)) > 1:
                bad.append(f"{rid} {name}: records: {key}@{scope} is listed twice")
            if why := standing.against(e, key, scope):
                bad.append(f"{rid} {name}: records: {why}")
            bad += [f"{rid} {name}: declares {key}@{scope} but its {lang} text does not say so: write {{{{record:{key}@{scope}}}}}"
                    for lang in LANGS if (key, scope) not in own[lang]]
    if standing.missing:
        gone = sorted(standing.missing)
        bad.append(f"the record of the Linux build (world/registry/linux-build.json) has no {gone[0][1]} for {gone[0][0]}"
                   + (f" and {len(gone) - 1} more figures" if len(gone) > 1 else "") + ": the map has changed since it was made, and a "
                   "record is judged by the Linux build's figures alone. Make the Linux build (npm run data:linux), or push and bring in "
                   "the record CI uploads (python pipeline/tools/machines.py pull)")
    return bad


# ---- the old way is refused ---------------------------------------------------------------------------------------------
#
# These checks read prose. They are not a source of facts: they refuse a way of writing (a figure typed where a token
# belongs, a record claimed in words), so what they detect is stated exactly, and what they cannot is in
# docs/schema.md.

NUM = r"(?<![\d.,])(?P<n>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
NEAR = 0.15  # the migration's line between a figure the build corrects and one an author must look at
# the word before a number that says which way it was rounded: over 240 is 243 rounded down, nearly 30 is 28 rounded up
ZQ = r"(?P<q>约|近|达|不到|超过)?"
EQ = r"(?:(?P<q>about|some|roughly|around|a little over|just over|over|more than|nearly|almost|just under|a little under|under|less than|only about|only) )?"
WAYS = {"-": ("a little over", "just over", "over", "more than", "超过"), "+": ("nearly", "almost", "just under", "a little under", "under", "less than", "近", "不到")}
# M324: a head count written in Chinese numerals (四万四千人, 两千五百名) is a head count too: from a hundred up, so that
# 三人 and 十几名 are not read as figures
HAN_DIGITS = "〇零一二两三四五六七八九"
HAN_NUM = rf"(?P<h>(?=[{HAN_DIGITS}十百千万]*[百千万])[{HAN_DIGITS}十][{HAN_DIGITS}十百千万]*)"
PEOPLE = {"zh": r"(?:" + NUM + r"\s?(?P<wan>万)?|" + HAN_NUM + r")(?:余|多|来)?\s?(?:人|名)",
          "en": NUM + r"\s?(?:troops|personnel|men|strong|soldiers|sailors|airmen|marines|members|people|staff|officers and men)\b"}
FORCE_LINK = re.compile(r"\[\[(mil_[0-9a-z]{6})\]\]")


@dataclass(frozen=True)
class Quote:
    """One way text quotes a field, and what tells that this field is meant:
    any    the wording alone: it names the field and the card as its subject. Read from the sources only, so the
           same on every machine: this is what quote_errors refuses.
    The other three compare the text with the build's own values, which differ a little between machines, so they
    are not checks: they are how the migration (tools/migrations/m314_figures.py) recognised the quotes it rewrote.
    named  the build's name of the line's longest structure, typed out, with a length beside it
    near   the wording names the field but not whose: counted when the number is within NEAR of the card's field
    exact  only the unit says what is quoted: counted when the number is the field's value at the number's own
           precision (and no other field of the card gives the same number)
    `first`: only in the first sentence of `notes` (to its first full stop or semicolon), whose subject is the card."""
    field: str
    lang: str
    pattern: re.Pattern
    mode: str = "any"
    first: bool = False
    least: float = 0  # an exact quote counts from this value up (small numbers coincide)


def han_number(s: str) -> int | None:
    """四万四千 → 44000, 两千五百 → 2500, 一万二 → 12000 (a digit after a unit stands for the next unit down); None for
    a string that is no number (几百, 数千)."""
    digit = {c: i for i, c in enumerate("〇一二三四五六七八九")} | {"零": 0, "两": 2}
    unit = {"十": 10, "百": 100, "千": 1000}
    total = section = cur = 0
    last = 1
    for c in s:
        if c in digit:
            cur = digit[c]
        elif c in unit:
            section, cur, last = section + (cur or 1) * unit[c], 0, unit[c]
        elif c == "万":
            total, section, cur, last = total + (section + cur or 1) * 10000, 0, 0, 10000
        else:
            return None
    return total + section + (cur * last // 10 if cur and last >= 100 and not s.endswith(("零", "〇")) and len(s) > 1 and s[-2] in "百千万" else cur)


def read_number(m) -> float:
    g = m.groupdict()
    if g.get("h"):
        n = han_number(g["h"])
        return float(n) if n is not None else float("nan")
    v = float(m["n"].replace(",", ""))
    if g.get("wan"):
        v *= 1e4
    if g.get("k"):
        v *= {"thousand": 1e3, "million": 1e6}[g["k"].strip()]
    return v


def steps(raw: str) -> list[str]:
    """The rounding steps a written number may stand for, finest first: 7400 → 1, 10, 100; 1345 → 1; 10.5 → 0.1."""
    raw = raw.replace(",", "")
    if "." in raw:
        return ["0." + "0" * (len(raw.split(".")[1]) - 1) + "1"]
    zeros = len(raw) - len(raw.rstrip("0")) if raw.strip("0") else 0
    return ["1" + "0" * k for k in range(zeros + 1)]


def scale_of(m) -> tuple[str | None, str | None]:
    g = m.groupdict()
    if g.get("wan"):
        return "/", "10000"
    if g.get("k"):
        return "/", {"thousand": "1000", "million": "1000000"}[g["k"].strip()]
    return None, None


def way_of(m) -> str | None:
    """Which way the word before a number says it was rounded (over 240: down; nearly 30: up), or None."""
    q = m.groupdict().get("q")
    return next((way for way, said in WAYS.items() if q in said), None)


def tail_for(m, step: str | None = None) -> str:
    """A token's scale and rounding for a written number: its own scale (万, thousand), the given step or the
    coarsest its digits allow, and the way its wording rounds."""
    op, by = scale_of(m)
    return (f"{op}{by}" if op else "") + f"~{step or steps(m['n'])[-1]}" + (way_of(m) or "")


def reproduce(value, m) -> str | None:
    """The token tail (scale, step and way) with which a field's value prints as the number written, or None: to the
    nearest step, or the way the wording rounds (over 240 for 243)."""
    op, by = scale_of(m)
    for way in dict.fromkeys((None, way_of(m))):
        for step in steps(m["n"]):
            if number(value, Figure(None, (), op, by, step, way), "zh") == m["n"].replace(",", ""):
                return (f"{op}{by}" if op else "") + f"~{step}" + (way or "")
    return None


def _names(e: dict, lang: str) -> list[str]:
    out = [(e.get(k) or {}).get(lang) for k in ("names", "short_names")]
    return [re.escape(n) for n in out if n]


def quotes(e: dict) -> list[Quote]:
    """The ways a card's text quotes its own fields (only those the card has). The migration rewrote every match as
    a token; quote_errors refuses new ones of mode `any`."""
    out: list[Quote] = []
    has = lambda path: _value(e, tuple(path.split("."))) is not None  # noqa: E731
    own_zh = "|".join(_names(e, "zh")) or "(?!)"
    own_en = "|".join(_names(e, "en")) or "(?!)"
    start_zh = "(?:^|[，。；：\n])"
    q = lambda field, lang, pattern, **k: out.append(Quote(field, lang, re.compile(pattern), **k))  # noqa: E731

    def subject(field: str, wording: str) -> None:
        """A Chinese wording whose subject is the card: right after its name, or (the subject left out) after a
        comma in the first sentence; elsewhere after a comma it counts when the number is near the field."""
        q(field, "zh", rf"(?:{own_zh}){wording}")
        q(field, "zh", rf"{start_zh}{wording}", first=True)
        q(field, "zh", rf"{start_zh}{wording}", mode="near")

    no_speed = r"(?<!时速)(?<!限速)(?<!小时)(?<!时速 )(?<!限速 )(?<!小时 )(?<!速度 )(?<!速度)"
    stretch = rf"(?:有|长达|流程|全程长|绵延|延伸)(?:约|近|达)?\s?{NUM}\s?公里"  # 从源头到河口有 N 公里
    if e.get("kind") == "route" and e.get("network") not in STREETS:
        if has(LENGTH):
            subject(LENGTH, rf"全长{ZQ}\s?{NUM}\s?公里(?!每)")
            q(LENGTH, "zh", rf"(?:这条路|这条线|线路|全线)全长{ZQ}\s?{NUM}\s?公里(?!每)", mode="near")
            q(LENGTH, "zh", stretch, first=True)
            runs = rf"(?:runs (?:for )?(?:about |some |roughly )?{NUM} km|is (?:about |some |roughly )?{NUM.replace('<n>', '<n2>')} km long)"
            q(LENGTH, "en", rf"(?:The )?(?:{own_en}) {runs}")
            q(LENGTH, "en", rf"(?:^|(?<=[.;] )|(?<=\n))(?:It|The (?:road|line|route|railway|expressway|highway|motorway)) {runs}", mode="near")
            # the card's first sentence ending on its length: "… to Sveten Central, about 640 km." / ", about 250 km in roughly an hour"
            q(LENGTH, "en", rf", {EQ}{NUM} km(?=[.;]|$| in (?:about|roughly|around|just|a little|under|over|some)\b)", first=True)
            q(LENGTH, "zh", rf"{no_speed}{NUM}\s?公里(?!每|/)", mode="exact", least=20)
            q(LENGTH, "en", rf"{NUM}\s?(?:km|kilometres)\b(?!/h|²)", mode="exact", least=20)
        for kind, s in (e.get("structures") or {}).items():
            path = f"structures.{kind}.km"
            token = r"\{\{structures\." + kind + r"\.names\}\}"
            # the structure's name (a token: its name typed out is refused by itself) with a typed length beside it, in
            # any wording: in its clause, in the clause after it that opens on its length, or within the sentence in English
            q(path, "zh", rf"{token}[^，。；：、（）\n{{}}]*?{NUM}\s?公里")
            q(path, "zh", rf"{NUM}\s?公里[^，。；：、（）\n{{}}]*?{token}")
            q(path, "zh", rf"{token}[^。；\n{{}}]{{0,12}}?[，（](?:全长|长)?(?:约|近|达)?\s?{NUM}\s?公里")
            q(path, "en", rf"{token}[^.;{{}}]{{0,60}}?{NUM} km\b(?!/h)")
            q(path, "en", rf"{NUM}[ -]km(?:-long)? (?:long )?{token}")
            zh_name, en_name = re.escape(s["names"]["zh"]), re.escape(s["names"]["en"])
            q(path, "zh", rf"{zh_name}[^。；，、\d{{}}]{{0,6}}?(?:长约|全长约|约|长|（约)\s?{NUM}\s?公里", mode="named")
            q(path, "zh", rf"(?:长)?约\s?{NUM}\s?公里(?:长)?的{zh_name}", mode="named")
            q(path, "en", rf"{en_name},? (?:is |runs |of |at )?(?:about |some )?{NUM} km\b(?!/h)", mode="named")
            q(path, "en", rf"{NUM}[ -]km(?:-long)? {en_name}", mode="named")
            q(path, "en", rf"{en_name}[^.;{{}}]{{0,60}}?{NUM} km\b(?!/h)", mode="exact")
            # a structure said to be the line's longest of its kind, whatever name it is given
            zh_noun, en_noun = STRUCTURE_WORDS[kind]
            q(path, "zh", rf"(?:{zh_noun})(?:长约|全长约|长)\s?{NUM}\s?公里，是(?:全线|线路|沿线|这条路上|这条线上)最长的")
            q(path, "en", rf"(?:about |some )?{NUM} km,? is (?:the|its) longest (?:{en_noun})\b")
        if has("engineering.river_bridges"):
            f = "engineering.river_bridges"
            for p in (rf"{NUM}\s?座跨河桥", rf"跨河桥(?:梁)?\s?{NUM}\s?座", rf"跨越\s?{NUM}\s?条河流", rf"跨越河流\s?{NUM}\s?次", rf"跨过\s?{NUM}\s?条河"):
                q(f, "zh", p)
            q(f, "en", rf"{NUM} river (?:bridges|crossings)")
            q(f, "en", rf"crosses {NUM} rivers")
            q(f, "en", rf"crosses rivers {NUM} times")
    if e.get("kind") == "natural":
        km2_zh, km2_en = rf"{NUM}\s?(?P<wan>万)?\s?平方公里", rf"{NUM}\s?(?P<k>thousand |million )?(?:km²|square kilometres)"
        metres = r"\s?(?:m|metres)\b(?![²³])"
        area, basin = has("stats.area_km2_mapped"), has("stats.drainage_km2")
        if area:
            f = "stats.area_km2_mapped"
            subject(f, rf"(?:总)?面积{ZQ}\s?{km2_zh}")
            q(f, "zh", km2_zh, mode="exact", least=10)
            q(f, "en", km2_en, mode="exact", least=10)
        if basin:
            f = "stats.drainage_km2"
            subject(f, rf"流域(?:面积)?{ZQ}\s?{km2_zh}")
            q(f, "zh", km2_zh, mode="exact", least=10)
            q(f, "en", km2_en, mode="exact", least=10)
        if area != basin:  # the one area the card has: any square kilometres in its first sentence are it
            f = "stats.area_km2_mapped" if area else "stats.drainage_km2"
            q(f, "zh", rf"{ZQ}\s?{km2_zh}", first=True)
            q(f, "en", rf"{EQ}{km2_en}", first=True)
        if has("stats.length_km"):
            subject("stats.length_km", rf"(?:全长|河长|长){ZQ}\s?{NUM}\s?公里")
            q("stats.length_km", "zh", stretch, first=True)
            q("stats.length_km", "zh", rf"公里（{NUM}\s?公里）", first=True)
            q("stats.length_km", "en", rf"{EQ}{NUM} km long\b", first=True)
            q("stats.length_km", "en", rf"km long \({NUM} km\)", first=True)
            q("stats.length_km", "zh", rf"{NUM}\s?公里", mode="exact", least=20)
            q("stats.length_km", "en", rf"{NUM}\s?(?:km|kilometres)\b(?!/h|²)", mode="exact", least=20)
        if has("stats.width_km"):
            subject("stats.width_km", rf"宽{ZQ}\s?{NUM}\s?公里")
            q("stats.width_km", "en", rf"{EQ}{NUM} km wide\b", first=True)
        if has("stats.elevation_m"):
            subject("stats.elevation_m", rf"海拔{ZQ}\s?{NUM}\s?米")
            q("stats.elevation_m", "en", rf", {EQ}{NUM}{metres}(?: high)?(?=[,;.]| and| with| in)", first=True)
        if has("stats.prominence_m"):
            q("stats.prominence_m", "zh", rf"相对高度{ZQ}\s?{NUM}\s?米", mode="near")
        if has("stats.elev_max_m"):
            q("stats.elev_max_m", "zh", rf"最高处(?:海拔)?(?:约|只有|仅)?\s?{NUM}\s?米", mode="near")
            q("stats.elev_max_m", "en", rf"rising to {EQ}{NUM}{metres}", first=True)
        if has("stats.elev_mean_m"):
            q("stats.elev_mean_m", "zh", rf"平均海拔{ZQ}\s?{NUM}\s?米", mode="near")
            q("stats.elev_mean_m", "en", rf"(?:an average height of|averaging|an average of) {EQ}{NUM}{metres}", first=True)
        for f in ("stats.elevation_m", "stats.prominence_m", "stats.elev_max_m", "stats.elev_mean_m"):
            if has(f):
                q(f, "zh", rf"{NUM}\s?米(?![²³])", mode="exact", least=50)
                q(f, "en", rf"{NUM}{metres}", mode="exact", least=50)
    return out


UNITS = {"km": (r"\s?公里(?!每|/)", r"\s?(?:km|kilometres)\b(?!/h|²)"), "kmh": (r"\s?公里", r"\s?km/h"),
         "km2": (r"\s?(?P<wan>万)?\s?平方公里", r"\s?(?P<k>thousand |million )?(?:km²|square kilometres)"),
         "m": (r"\s?米(?![²³])", r"\s?(?:m|metres)\b(?![²³])")}


def unit_of(figure: str) -> str:
    """The unit a field is quoted in, from the field's own name (…_km, …_kmh, …_km2…, …_m)."""
    last = figure.split(".")[-1]
    return "kmh" if last.endswith("_kmh") else "km2" if "km2" in last else "km" if last.endswith("km") else "m"


def found(e: dict, src: dict, modes: tuple[str, ...] = ("any",)) -> list[tuple[str, str, re.Match, Quote]]:
    """Every plain figure in a card's source text (notes, background, wonder) that quotes one of its fields, by the
    card's quotes() of the given modes: (text key, lang, match, quote). And in a `wonder`, a plain number in the unit
    of a record the card declares quotes that record's figure (the record its clause names, else the nearest before)."""
    out, taken = [], set()

    def add(key, lang, m, quote):
        span = (key, lang, *m.span("n"))
        if span not in taken:
            taken.add(span)
            out.append((key, lang, m, quote))

    table = quotes(e)
    body = {k: v for k, v in src.items() if k in TEXTS and isinstance(v, dict) and all(isinstance(v.get(lang), str) for lang in LANGS)}
    w = body.get("wonder")
    if w and e.get("records"):
        figures = [RECORDS[r["record"]].figure for r in e["records"]]
        for lang in LANGS:
            for unit in sorted({unit_of(f) for f in figures}):
                pattern = re.compile(NUM + UNITS[unit][LANGS.index(lang)])
                for m in pattern.finditer(w[lang]):
                    # of the records measured in the number's unit: the one its clause names, else the nearest before it
                    of = lambda text: [f for f in (RECORDS[r["key"]].figure for r in (RECORD.match(t) for t in TOKEN.findall(text)) if r and r["key"] in RECORDS)  # noqa: E731
                                       if unit_of(f) == unit]
                    cut = [0, *(c.end() for c in re.finditer("[；;]", w[lang])), len(w[lang])]
                    a = max(c for c in cut if c <= m.start())
                    here = of(w[lang][a:min(c for c in cut if c > m.start())])
                    fig = here[0] if len(here) == 1 else next(iter(reversed(of(w[lang][:m.start()]))), next(f for f in figures if unit_of(f) == unit))
                    add("wonder", lang, m, Quote(fig, lang, pattern))
    for mode in (m for m in ("any", "named", "near", "exact") if m in modes):
        for key, t in body.items():
            for quote in table:
                if quote.mode != mode or (quote.first and key != "notes"):
                    continue
                text = t[quote.lang]
                end = len(text)
                if quote.first:  # the first sentence
                    stop = re.search(r"[。；]" if quote.lang == "zh" else r"[.;](?: |\n|$)", text)
                    end = stop.end() if stop else end
                for m in quote.pattern.finditer(text, 0, end):
                    g = m.groupdict()
                    if g.get("n") is None and g.get("n2") is not None:
                        m = _Renamed(m)
                    v = _value(e, tuple(quote.field.split(".")))
                    if mode == "near" and abs(read_number(m) - v) > NEAR * abs(v):
                        continue
                    if mode == "exact":
                        if read_number(m) < quote.least or reproduce(v, m) is None:
                            continue
                        same = {x.field for x in table if x.mode == "exact" and x.lang == quote.lang and x.pattern.pattern == quote.pattern.pattern
                                and reproduce(_value(e, tuple(x.field.split("."))), m) is not None}
                        if len(same) > 1:
                            continue
                    add(key, quote.lang, m, quote)
    return out


class _Renamed:
    """A match whose number is in the group n2 (the second alternative of a pattern), read as n."""

    def __init__(self, m: re.Match):
        self._m = m
        self.re = m.re

    def __getitem__(self, k):
        return self._m["n2" if k == "n" else k]

    def groupdict(self):
        g = self._m.groupdict()
        return {**g, "n": g.get("n2")}

    def span(self, k=0):
        return self._m.span("n2" if k == "n" else k)

    def start(self, k=0):
        return self._m.start("n2" if k == "n" else k)

    def group(self, k=0):
        return self._m.group("n2" if k == "n" else k)


def sentences(text: str, lang: str):
    """(start, sentence) of a text, cut at full stops, semicolons and line ends."""
    at = 0
    for part in re.split(r"(?<=[。；\n])" if lang == "zh" else r"(?<=[.;])\s|\n", text):
        yield text.find(part, at), part
        at = text.find(part, at) + len(part)


def strengths(world) -> dict[str, int]:
    return {f["id"]: f["strength"] for f in world.forces if isinstance(f.get("strength"), int) and not isinstance(f["strength"], bool)}


def headcounts(kind: str, rid: str, src: dict, strength: dict[str, int], active: dict[str, int] | None = None):
    """The typed head-counts in a record's zh and en text that are a force's strength: (path, lang, match, the id of
    the force whose strength it is, or None for the record's own). Detected from the sources alone (`strength` is a
    source field): in a force's own text, a count of people (N 人, N 名, N troops / personnel / strong …) equal to its
    `strength`, or any count after 全团 / 全旅 / 全队 … or 兵力; in any record's text, a count of people equal to
    the strength of a force the same sentence links ([[mil_…]]); on the card of a person with a post in a force, a
    count of people equal to that force's strength, or to the regular strength of the person's state (`active`:
    state → nation.military.active; the last element is then the state's id). A count is digits or Chinese numerals
    from a hundred up (M324). Not seen: English number words, and a figure that was already out of date when typed."""
    commands = [p["body"] for p in src.get("posts") or [] if isinstance(p, dict) and p.get("body") in strength] if kind == "person" else []
    for box, k, at, lang in texts({a: b for a, b in src.items() if a != "names"}):
        if lang is None:
            continue
        s = box[k]
        seen = set()
        if kind == "force" and rid in strength:
            whole = re.compile(r"(?:全(?:军|师|旅|团|营|队|舰队|支队|联队|大队|中队|部队)|兵力(?:约|为|共)?)\s?" + PEOPLE["zh"]) if lang == "zh" else \
                re.compile(r"(?:a|its|total|full) strength of (?:about |some )?" + NUM)
            for m in whole.finditer(s):
                seen.add(m.end())
                yield at, lang, m, None
            for m in re.finditer(PEOPLE[lang], s):
                if read_number(m) == strength[rid] and m.end() not in seen:
                    seen.add(m.end())
                    yield at, lang, m, None
        for start, sentence in sentences(s, lang):
            linked = [i for i in FORCE_LINK.findall(sentence) if i != rid and i in strength]
            for m in re.finditer(PEOPLE[lang], sentence) if linked else ():
                of = [i for i in dict.fromkeys(linked) if strength[i] == read_number(m)]
                if len(of) == 1 and start + m.end() not in seen:
                    seen.add(start + m.end())
                    yield at, lang, _Shifted(m, start), of[0]
        # M324: on the card of a person with a post in a force, a count of people equal to that force's strength, or to
        # the regular strength of the person's state, is that figure: a typed one stays behind when the figure changes
        for m in re.finditer(PEOPLE[lang], s) if commands else ():
            of = next((i for i in commands if strength[i] == read_number(m)), None) or (src.get("state") if (active or {}).get(src.get("state")) == read_number(m) else None)
            if of and m.end() not in seen:
                seen.add(m.end())
                yield at, lang, m, of


class _Shifted:
    """A match found in a sentence, placed in the whole text."""

    def __init__(self, m: re.Match, by: int):
        self._m, self._by = m, by

    def __getitem__(self, k):
        return self._m[k]

    def groupdict(self):
        return self._m.groupdict()

    def span(self, k=0):
        a, b = self._m.span(k)
        return a + self._by, b + self._by

    def group(self, k=0):
        return self._m.group(k)


def quote_errors(world, entities: dict) -> list[str]:
    """A card's text does not type a figure the build has. Detected:
    - in the sources alone, on a line, a natural feature, a city or a place: the wordings of quotes() that name a
      field of the card with the card as their subject (mode `any`: 全长约 N 公里 after the card's name or in the first
      sentence; any square kilometres in the first sentence of a feature that has one area; "…, about N km." closing
      a line's first sentence; a plain length beside {{structures.<kind>.names}} in any wording; N 座跨河桥; …), and in
      a `wonder` a plain number in the unit of a record the card declares;
    - on a line: the build's name of its longest bridge, tunnel or snow shed typed out in its text, with or without
      a length (the name is the build's: {{structures.<kind>.names}}). This one reads the built name;
    - on any kind of record: a force's strength typed as a head-count (headcounts).
    One case is one field of one card, however many times and in whichever language it is typed."""
    failing: dict[str, str] = {}
    strength = strengths(world)
    active = {sid: n for sid, d in world.states.items() if isinstance(n := ((d.get("nation") or {}).get("military") or {}).get("active"), int) and n > 0}
    for kind, rid, src in sources(world):
        e = entities.get(rid)
        if e is None:
            continue
        name = e["names"]["zh"]
        if kind in ("route", "natural", "division", "place"):
            for key, lang, m, quote in found(e, src):
                v = _value(e, tuple(quote.field.split(".")))
                failing.setdefault(f"{rid} {quote.field}", f"{rid} {name} {key}.{lang}: 「{m.group(0)}」 types a figure the build has ({quote.field}): "
                                                           f"write {{{{{quote.field}{reproduce(v, m) or tail_for(m)}}}}}")
            for sk, st in (e.get("structures") or {}).items():
                for box, k, at, lang in texts({k: src[k] for k in TEXTS if k in src}):
                    if lang and st["names"].get(lang) and st["names"][lang] in box[k]:
                        failing.setdefault(f"{rid} structures.{sk}.names", f"{rid} {name} {at}: types the name of its longest {sk} "
                                                                           f"({st['names'][lang]}): write {{{{structures.{sk}.names}}}}")
        for at, lang, m, of in headcounts(kind, rid, src, strength, active):
            path = "nation.military.active" if of in active and of not in strength else "force.strength"
            token = f"{{{{{of + '.' if of else ''}{path}{tail_for(m) if m.groupdict().get('wan') else ''}}}}}"
            failing.setdefault(f"{rid} {of or ''} {path}".replace("  ", " "), f"{rid} {name} {at}: 「{m.group(0)}」 types the {'regular strength' if path != 'force.strength' else 'strength'} "
                                                                             f"of {of or 'the force'}: write {token}")
    return debt.settle("figure_in_prose", failing)


HEDGES_ZH = ("之一", "仅次于", "第二", "之外", "曾是", "原是", "一度", "当时")
SUPERLATIVE = {"zh": re.compile(r"最(?:长|短|快|高|大)"), "en": re.compile(r"\b(?:longest|shortest|fastest|highest|tallest|largest|biggest)\b")}
ORDINAL_EN = re.compile(r"\b(?:second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth|sixteenth|"
                        r"seventeenth|eighteenth|nineteenth|twentieth|\d+(?:st|nd|rd|th))[ -]$")


def hedged(text: str, start: int, end: int, lang: str) -> bool:
    """A record's name that is not a claim to the record: one of several, second to another, a thing of the past."""
    if lang == "zh":
        return any(h in text[max(0, start - 12): end + 4] for h in HEDGES_ZH)
    return bool(ORDINAL_EN.search(text[:start])) or text[end:].startswith(" after ")


@dataclass(frozen=True)
class Said:
    """A record claimed in words: where (the whole claim, and the record's name in it), which record, in which scope
    and by which of the scope's forms, and whether the words are the very ones a token writes."""
    start: int
    end: int
    key: str
    scope: str
    form: str
    exact: bool


class Speech:
    """How text states a record for the cards of some regions: the scopes' words (the world's from the enumeration,
    each region's from its generator: every form, and `also` with the form it stands for) and the records' names
    (with `also`, their other wordings)."""

    def __init__(self, world, home: frozenset):
        kinds = schema.names("record_kind")
        self.names = {lang: {row[lang]: (k, True) for k, row in kinds.items()} for lang in LANGS}
        for k, row in kinds.items():
            for lang, others in (row.get("also") or {}).items():
                self.names[lang].update({w: (k, False) for w in others})
        scopes = [("world", schema.names("record_scope")["world"]["called"])]
        scopes += [("region", g["called"]) for g in world.generators if g["_region"] in home]
        self.zh: dict[str, tuple] = {}
        self.after: dict[str, tuple] = {}
        self.before: dict[str, tuple] = {}
        for scope, called in scopes:
            for form, text in called.items():
                if form != "also":
                    self.zh.setdefault(text["zh"], (scope, form, True))
                    (self.before if text["en"].endswith("'s") else self.after).setdefault(text["en"], (scope, form, True))
            also = called.get("also") or {}
            for w, form in (also.get("zh") or {}).items():
                self.zh.setdefault(w, (scope, form, False))
            for w, form in (also.get("en") or {}).items():
                (self.before if w.endswith("'s") else self.after).setdefault(w, (scope, form, False))
        alt = lambda ws: "(?:" + "|".join(sorted(map(re.escape, ws), key=len, reverse=True)) + ")" if ws else "(?!)"  # noqa: E731
        self._zh = re.compile(rf"(?P<w>{alt(self.zh)})(?P<p>上|内|的)?(?P<name>{alt(self.names['zh'])})")
        en = alt(self.names["en"])
        self._en = re.compile(rf"(?P<b>{alt(self.before)}) (?P<name>{en})\b|\b(?P<name2>{en}) (?P<a>{alt(self.after)})(?![A-Za-z])")
        record = r"\{\{(?:" + ID + r"\.)?record:[^{}]*\}\}"
        self.doubled = {"zh": re.compile(rf"{alt(self.zh)}(?:上|内|的)?{record}"),
                        "en": re.compile(rf"{alt(self.before)} {record}|{record} {alt(self.after)}(?![A-Za-z])")}

    def claims(self, text: str, lang: str) -> list[Said]:
        """Every record claimed in words in a text (hedged or not: the caller asks hedged())."""
        out = []
        if lang == "zh":
            for m in self._zh.finditer(text):
                key, own = self.names["zh"][m["name"]]
                scope, form, exact = self.zh[m["w"]]
                out.append(Said(m.start(), m.end(), key, scope, form, own and exact and not m["p"]))
        else:
            for m in self._en.finditer(text):
                name = m["name"] or m["name2"]
                key, own = self.names["en"][name]
                scope, form, exact = self.before[m["b"]] if m["b"] else self.after[m["a"]]
                out.append(Said(m.start(), m.end(), key, scope, form, own and exact))
        return out


def claim_errors(world, entities: dict) -> list[str]:
    """A record is not claimed in words. Detected, in the sources of every kind of card:
    (1) in any zh or en text but the names: a scope's words directly before a record's name (in English also after
        it: "X in the world", "the island's X"), typed out instead of {{record:…}}. The scope's words are the
        world's (schema/enums.json record_scope: 世界, in the world, and its `also`: 全球, world's) and those of the
        card's own region (its generator's `called`: 领地 / 全岛 / 全州 …, the region's name, and `also`: 岛上, 州内,
        island's …), in Chinese with 上 / 内 / 的 after them or not; a record's name is its name in record_kind or one
        of its `also` (最长的桥 for 最长的桥梁), whatever follows it. Not when hedged (之一, 仅次于, 第二, 之外, 曾是, 原是,
        一度, 当时 beside it; in English an ordinal before it or "after" behind it: the seventh largest island, the largest
        island after the main one).
    (2) a scope's words typed beside a record's token (世界上{{record:…@region}}): the token writes the scope.
    (3) in the `wonder` of a card of a kind that has records (RECORDS): a superlative of what records measure (最长
        最短 最快 最高 最大; longest, shortest, fastest, highest, tallest, largest, biggest) outside a token: such a
        wonder is a record the build can check; a new kind of record is added to schema/enums.json and RECORDS."""
    measured = {r.kind for r in RECORDS.values()}
    speech: dict[frozenset, Speech] = {}
    failing: dict[str, str] = {}
    for kind, rid, src in sources(world):
        e = entities.get(rid)
        if e is None:
            continue
        home = regions(world, e)
        if home not in speech:
            speech[home] = Speech(world, home)
        for box, k, at, lang in texts({k: v for k, v in src.items() if k != "names"}):
            if lang is None:
                continue
            s = box[k]
            for c in speech[home].claims(s, lang):
                if not hedged(s, c.start, c.end, lang):
                    failing[f"{rid} {at} {s[c.start:c.end]}"] = (
                        f"{rid} {e['names']['zh']} {at}: 「{s[c.start:c.end]}」 claims a record in words: if it is this card's, declare it "
                        f"(records:) and write {{{{record:{c.key}@{c.scope}}}}}; if another's, {{{{<id>.record:{c.key}@{c.scope}}}}}")
            for m in speech[home].doubled[lang].finditer(s):
                failing[f"{rid} {at} {m.group(0)}"] = (f"{rid} {e['names']['zh']} {at}: 「{m.group(0)}」 says the scope beside a record's token: "
                                                       f"the token writes it (@world, @region, @region:name …), so the scope said is the scope checked")
            if at.startswith("wonder.") and kind in measured and (m := SUPERLATIVE[lang].search(TOKEN.sub("", s))):
                failing[f"{rid} {at} {m.group(0)}"] = (f"{rid} {e['names']['zh']} {at}: 「{m.group(0)}」: a wonder that is a record is declared "
                                                       f"(records:) and written {{{{record:<key>@<scope>}}}}; a new kind of record is added to schema/enums.json and RECORDS")
    return debt.settle("record_in_prose", failing)


def unfilled_errors(world, entities: dict) -> list[str]:
    """No card reaches the site with a token in it."""
    return [f"{eid} {at}: a {{{{token}}}} was not filled" for eid, e in entities.items()
            for box, k, at, _ in texts(e) if "{{" in box[k] or "}}" in box[k]]

