"""A state's traits are data (M315, docs/engineering.md principle 6): where each is written, and that none is missing.

Whatever a state, a region or an island does differently is written once, on its own record or in one registry keyed
by state, never in code. This module is the pipeline's side of that: the table of the traits (`STATE`, `REGION`: where
each lives, who must have it), the readers the other modules share, and the checks. docs/schema.md 「国家和地区的特性」
is the same table for people; src/lib/read/region.ts reads the built side.

    errors(world)            build.py --check (atlas/worldcheck.py): every state, first-level unit and region has every
                             trait it must have; each fault names the state, the trait and the file to write it in
    card_errors(world, ents) a row of atlas/checks.py: what only the built cards can show
    region_records(...)      the regions as the site reads them (manifest.json `regions`), written by the write stage

Adding a trait: write it on the record, define it in schema/, add its row here and in docs/schema.md."""
from __future__ import annotations

from pathlib import Path

import yaml

from . import schema

ROOT = Path(__file__).resolve().parents[2]


def _load(rel: str) -> dict:
    path = ROOT / rel
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}


# ---- who is what -----------------------------------------------------------------------------------------------------
def state_level(world) -> set[str]:
    """The ids of the state-level bodies: every state, and each territory of a state that is not on the map (only its
    territories are drawn, and a card there belongs to the territory)."""
    return set(world.states) | {did for did, d in world.divisions.items() if world.off_map(d.get("parent"))}


def on_map(world) -> list[str]:
    """The states drawn on the map."""
    return sorted(sid for sid in world.states if not world.off_map(sid))


def landless(d: dict) -> bool:
    """A state that controls none of the land it claims (a government in exile): nothing lies in it."""
    return "area" in (d.get("uncontrolled") or [])


def regime_of(world, sid: str) -> str | None:
    """The family of a state-level body's regime (schema/enums.json regime): a state's `nation.regime` (M324); a
    territory that is a state-level body has no `nation` and says its own `regime` (M318). The one reader of both:
    the bands of general officers (atlas/ranks.py) read a state's, the shares of careers (atlas/careers.py) either."""
    d = world.entities.get(sid) or {}
    nation = d.get("nation")
    return nation.get("regime") if isinstance(nation, dict) else d.get("regime")


def name(world, eid: str) -> str:
    e = world.entities.get(eid) or {}
    return f"{eid} {(e.get('names') or {}).get('zh', '')}".strip()


# ---- the registries keyed by state: file, the key its states sit under ("" = top level), who must be in it, and what
#      the trait is. `mapped`: every state drawn on the map; `all`: every state
REGISTRIES = (
    ("world/people/honours.yaml", "states", "mapped", "its people's titles and honours (the rules their cards are held to)"),
    ("world/people/looks.yaml", "", "mapped", "how its people are drawn (dress, setting, look)"),
    ("world/names/profiles.yaml", "states", "mapped", "how its people are named (the languages of their names)"),
    ("world/registry/plates.yaml", "states", "mapped", "its number plates"),
)
STREET_NAMES = {"people", "words"}
UNIT_WORDS = ("capital", "emblems", "adjective")  # what every kind of first-level unit has a word for
STATE_LEVEL_WORDS = ("election", "seats", "self_rule", "leaders", "parliaments", "counted")  # and one that is a state-level body, besides
SPELLING_RULES = ("south_slavic_latin",)  # pipeline/tools/rename.py SPELLINGS, which the build does not import
POMP = {"low": 4, "normal": 10, "high": 200}  # world/people/honours.yaml `pomp`: the most honours a card of the state lists


def errors(world) -> list[str]:
    """What is wrong with the traits the sources give: a state, unit or region that lacks one it must have, or has
    one that is not its to have."""
    out: list[str] = []
    level = state_level(world)
    systems = schema.names("road_system")
    for did, d in [*world.off_map_states().items(), *world.divisions.items()]:
        if did in level and world.off_map(did):
            # a state that is off the map says it only where a road is its own (one that runs between its territories);
            # card_errors holds every road to its state's system, so a state that needs it and lacks it is refused there
            if "road_system" in d and d["road_system"] not in systems:
                out.append(f"{name(world, did)}: road_system is one of {', '.join(systems)}")
        elif did in level:
            if d.get("road_system") not in systems:
                out.append(f"{name(world, did)}: no road_system: a state-level body says what it calls the classes of its roads, one of "
                           f"{', '.join(systems)} (schema/enums.json road_system; written on its record in {d.get('_source')})")
        elif "road_system" in d:
            out.append(f"{name(world, did)}: road_system is a state-level body's (a state, or a territory of a state that is not on the map); "
                       f"this is part of {name(world, next((a for a in world.ancestors(did) if a in level), ''))}")
        # M318: a state-level body says the year it was founded (no post or career entry in it starts earlier:
        # atlas/careers.py), and a territory among them the family of its own government; nothing else says either
        founded = d.get("founded")
        if did in level and not (isinstance(founded, int) and not isinstance(founded, bool) and -3000 <= founded <= 2049):
            out.append(f"{name(world, did)}: no founded: a state-level body says the year the present state or territory was founded "
                       f"(founded: <year>, on its record in {d.get('_source')})")
        elif did not in level and "founded" in d and did in world.divisions:
            out.append(f"{name(world, did)}: founded is a state-level body's (a town's age is traits.founded)")
        if "regime" in d and (did not in level or isinstance(d.get("nation"), dict)):
            out.append(f"{name(world, did)}: regime is written by a territory that is a state-level body (a state says nation.regime)")
        elif "regime" in d and d["regime"] not in schema.values("regime"):
            out.append(f"{name(world, did)}: regime is one of {', '.join(schema.values('regime'))}")
        if d.get("subtype") == "dependency" and d.get("unit_type") not in schema.values("unit_type"):
            out.append(f"{name(world, did)}: no unit_type: a first-level unit says what kind it is, one of {', '.join(schema.values('unit_type'))} "
                       f"(schema/enums.json unit_type; in {d.get('_source')})")
        if "military_power" in (d.get("traits") or {}) and did not in world.states:
            out.append(f"{name(world, did)}: traits.military_power is a state's")
        # every state says whether it is a military power: none is taken for the lesser kind by leaving it out
        if did in world.states and "traits" in d and not isinstance(d["traits"].get("military_power"), bool):
            out.append(f"{name(world, did)}: no traits.military_power: a state says whether it is a military power, true or false "
                       f"(its level-2 forces are then filled in from 1,000 strong, not 5,000; {d.get('_source')})")
    # a station says what it serves, and nothing else does (the region build writes it on the stations it lays out)
    services = schema.values("station_service")
    for pid, p in world.places.items():
        if (p.get("subtype") == "station") != ("serves" in p) or p.get("serves", services[0]) not in services:
            out.append(f"{name(world, pid)}: " + (f"a station says what it serves: serves, one of {', '.join(services)} ({p.get('_source')})"
                                                  if p.get("subtype") == "station" else "serves is a station's"))
    # a first-level unit that is a state-level body of its own is called by the words of its kind: all of them
    unit_words = {k: set(row.get("words") or {}) for k, row in schema.names("unit_type").items()}
    whole = set(STATE_LEVEL_WORDS)
    for did in sorted(level - set(world.states)):
        unit = world.divisions[did].get("unit_type")
        if unit in unit_words and (missing := sorted(whole - unit_words[unit])):
            out.append(f"{name(world, did)}: a {unit} that is a state-level body, and schema/enums.json unit_type.{unit}.words has no "
                       f"{', '.join(missing)} (what its election, seats and parliament are called)")
    # the registries keyed by state
    for rel, key, who, what in REGISTRIES:
        doc = _load(rel)
        have = (doc.get(key) or {}) if key else doc
        for sid in (on_map(world) if who == "mapped" else sorted(world.states)):
            if sid not in have:
                out.append(f"{name(world, sid)}: not in {rel}: {what}")
    # what the code reads of each entry is stated in it: nothing is taken for a usual value by being left out
    for sid, rules in (_load("world/people/honours.yaml").get("states") or {}).items():
        if (rules or {}).get("pomp") not in POMP or not isinstance((rules or {}).get("cult"), bool):
            out.append(f"world/people/honours.yaml: {sid}: states pomp ({', '.join(POMP)}: how many honours a card may list) and cult (true | false: "
                       f"whether its cards may give titles of praise)")
    from . import flagcheck, languages, naming, translit  # noqa: PLC0415  the registries with traits of their own check them
    out += flagcheck.system_errors(world) + naming.trait_errors() + road_ref_errors(world)
    out += languages.errors(tuple(naming.RULES), SPELLING_RULES, tuple(translit.SPELLERS))
    out += region_errors(world)
    return out


def _both(t) -> bool:
    return isinstance(t, dict) and all(isinstance(t.get(k), str) and t[k].strip() for k in ("zh", "en"))


def region_errors(world) -> list[str]:
    """Each region's own traits (world/generator/<region>.yaml): what its land is called, which region the islands
    are measured against, and what each nation its streets are named by says of its street names."""
    out: list[str] = []
    langs = set(schema.values("name_lang"))
    pools = set((world.politics.get("names") or {}))
    for spec in world.generators:
        region, root = spec["_region"], world.entities.get(spec["territory"]) or {}
        # the land's name: the root card's where the root is the land (an island, a territory); the generator's own
        # where the root is a state that holds none of it (a claim), for then no card is the land
        if landless(root) != ("island_names" in spec):
            out.append(f"region {region}: " + (f"its root {name(world, spec['territory'])} holds no land, so no card names the land: write island_names "
                                               f"(zh, en) in world/generator/{region}.yaml" if landless(root) else
                                               f"island_names is for a region whose root holds no land; this one's land is named by its root, {name(world, spec['territory'])}"))
        elif "island_names" in spec and not _both(spec["island_names"]):
            out.append(f"region {region}: island_names gives the land's name in zh and en")
        ends = spec.get("city_endings")
        if ends is not None and not (isinstance(ends, dict) and set(ends) <= langs and all(isinstance(v, list) and v and all(isinstance(x, str) and x for x in v) for v in ends.values())):
            out.append(f"region {region}: city_endings gives, by language, the endings of its cities' names that are the name of its land (a list each)")
        if "yardstick" in spec and spec["yardstick"] is not True:
            out.append(f"region {region}: yardstick: true marks the one region the other islands are measured against; leave it out elsewhere")
        nations = ((spec.get("streets") or {}).get("nation_naming") or {}).get("nations") or {}
        for nid in nations:
            says = (world.divisions.get(nid) or {}).get("street_names")
            where = f"{name(world, nid)}: street_names"
            if not isinstance(says, dict) or not set(says) <= STREET_NAMES or "people" not in says:
                out.append(f"{where}: a state the streets of region {region} are named by (streets.nation_naming) says whose names they bear: "
                           f"street_names: {{people: <language>, words: <language>}} on its record ({(world.divisions.get(nid) or {}).get('_source')})")
                continue
            if says["people"] not in pools and says["people"] not in ((world.politics.get("local_names") or {}).get(nid) or {}):
                out.append(f"{where}.people: {says['people']} has no pool of names (world/politics.yaml names, local_names)")
            if "words" in says and says["words"] not in langs:
                out.append(f"{where}.words: {says['words']} is no language (schema/enums.json name_lang)")
        for nid, d in world.divisions.items():
            if "street_names" in d and nid not in nations and world.region_of(nid) is spec:
                out.append(f"{name(world, nid)}: street_names, and region {region}'s streets.nation_naming does not name it")
    marked = [s["_region"] for s in world.generators if s.get("yardstick")]
    if len(marked) != 1:
        out.append(f"regions: exactly one region is the yardstick the islands are measured against (yardstick: true in its "
                   f"world/generator file); {len(marked)} are ({', '.join(marked) or 'none'})")
    return out


def definition_errors() -> list[str]:
    """The traits' own definitions held to themselves (schema/enums.json): a road system names networks, each with
    the name of a road of it and the heading of its list; a unit's words are names in both languages."""
    out = []
    networks = schema.names("network")
    for system, row in schema.names("road_system").items():
        for net, word in (row.get("words") or {}).items():
            if net not in networks:
                out.append(f"schema/enums.json: road_system.{system}.words names {net}, which is no network")
            if not (_both(word) and _both(word.get("heading")) and set(word) == {"zh", "en", "heading"}):
                out.append(f"schema/enums.json: road_system.{system}.words.{net} gives the road's name (zh, en) and the heading of its list (heading: zh, en)")
        if not row.get("words"):
            out.append(f"schema/enums.json: road_system.{system} names no road (words)")
    for unit, row in schema.names("unit_type").items():
        for key, word in (row.get("words") or {}).items():
            if not (_both(word) and set(word) == {"zh", "en"}):
                out.append(f"schema/enums.json: unit_type.{unit}.words.{key} is a name in zh and en")
        if not set(UNIT_WORDS) <= set(row.get("words") or {}):
            out.append(f"schema/enums.json: unit_type.{unit}.words gives at least {', '.join(UNIT_WORDS)}: what its capital and its emblems are called "
                       f"and the word its bodies are named with")
    return out


def road_refs(sid: str | None) -> dict[str, str]:
    """network → the pattern of a state's road numbers that are no sequence (world/registry/numbering.yaml `roads`)."""
    from .military import numbering  # noqa: PLC0415
    return (((numbering().get(sid) or {}).get("roads") or {}).get("refs") or {}) if sid else {}


def road_ref_errors(world) -> list[str]:
    import re  # noqa: PLC0415
    from .military import numbering  # noqa: PLC0415
    out, level, networks = [], state_level(world), schema.values("network")
    for sid, row in numbering().items():
        if not isinstance(row, dict) or "roads" not in row:
            continue
        roads, where = row["roads"], f"world/registry/numbering.yaml: {sid}: roads"
        if sid not in level:
            out.append(f"{where}: {sid} is no state-level body")
        if not (isinstance(roads, dict) and set(roads) == {"system", "refs"} and _both(roads["system"]) and isinstance(roads["refs"], dict) and roads["refs"]):
            out.append(f"{where} gives system (zh, en: how those numbers run) and refs (network: the pattern of the numbers)")
            continue
        for net, pattern in roads["refs"].items():
            try:
                ok = net in networks and isinstance(pattern, str) and bool(re.compile(pattern))
            except re.error:
                ok = False
            if not ok:
                out.append(f"{where}.refs.{net}: a network and the regular expression of its numbers")
    return out


# ---- on the built cards ----------------------------------------------------------------------------------------------
def road_system_of(route: dict, entities: dict) -> tuple[str | None, str | None]:
    """(the body whose road system a route is named by, that system): its state, or for a road across several states
    the first of them. The same rule as the site's roadClass."""
    sid = route.get("state") or next(iter(route.get("spans") or []), None)
    return sid, (entities.get(sid) or {}).get("road_system")


def card_errors(world, entities: dict) -> list[str]:
    """What only the built cards can show: every road with a card is of a class its state's road system names, and the
    states a road crosses share one system; a station serves what its lines are; every region has a name and states."""
    out: list[str] = []
    systems = schema.names("road_system")
    road_networks = {n for row in systems.values() for n in row.get("words") or {}}
    metro = {v for v, row in schema.names("network").items() if row.get("class") == "metro"}
    for eid, e in entities.items():
        if e.get("kind") == "route" and e.get("network") in road_networks:
            sid, system = road_system_of(e, entities)
            if system not in systems:
                out.append(f"{eid}: a road of no state with a road_system (its state: {sid})")
            elif e["network"] not in systems[system]["words"]:
                out.append(f"{eid} {e['names']['zh']}: a {e['network']} in {name(world, sid)}, whose road system `{system}` names no such road "
                           f"(schema/enums.json road_system.{system}.words)")
            if len(mixed := {(entities.get(s) or {}).get("road_system") for s in e.get("spans") or []}) > 1:
                out.append(f"{eid} {e['names']['zh']}: crosses states of different road systems ({', '.join(sorted(map(str, mixed)))}); it can be called by one only")
        if e.get("kind") == "place" and e.get("subtype") == "station" and "serves" in e:
            lines = {(entities.get(l) or {}).get("network") for l in e.get("lines") or []}
            if lines and (lines <= metro) != (e["serves"] == "metro"):
                out.append(f"{eid} {e['names']['zh']}: serves is {e['serves']}, and its lines are {', '.join(sorted(map(str, lines)))}")
    out += quote_errors(entities)
    seen: dict[str, str] = {}
    for r in region_records(world, entities):
        if not _both(r.get("names")):
            out.append(f"region {r['key']}: no name for its land")
        if not r["states"]:
            out.append(f"region {r['key']}: no state-level body holds land in it")
        for sid in r["states"]:
            if sid in seen:
                out.append(f"{name(world, sid)}: holds land in two regions ({seen[sid]}, {r['key']}); a state-level body is drawn in one")
            seen[sid] = r["key"]
    level = state_level(world)
    for sid in sorted(level):
        d = world.entities[sid]
        if sid not in seen and not world.off_map(sid) and not landless(d):
            out.append(f"{name(world, sid)}: a state-level body on the map that is in no region (world/generator/*.yaml)")
    return out


ARTICLES = {"the", "of", "and", "for"}  # the words of an English name that are no part of what it says
JOINTS = "与暨之的和及"  # and their like in a zh name
NAMED_BODIES = ("division", "bloc")  # the kinds of record whose short name is a form of the full one (name_errors)


def _words(name: str) -> list[str]:
    return [w for w in name.replace(",", " ").split() if w.lower() not in ARTICLES]


def _within(short: str, full: str) -> bool:
    """Whether the characters of `short` stand in `full`, in their order (an abbreviation takes some and leaves
    the rest)."""
    rest = iter(full)
    return all(c in rest for c in short)


def _cuts(zh: str, rows: list[dict]):
    """Every way of reading a zh name as rows of the table and the stretches between them: (the rows read, in
    order, and what is left). A stretch that is left holds no row whole: a word of the table that stands in the
    name is read as one, or is part of a longer one that is."""
    words = [(i, r["zh"]) for i, r in enumerate(rows)]

    def walk(at: int, run: str):
        if at == len(zh):
            if not any(w in run for _i, w in words):
                yield (), run
            return
        if not any(w in run for _i, w in words):  # the stretch before a row ends here
            for i, w in words:
                if zh.startswith(w, at):
                    for found, rest in walk(at + len(w), ""):
                        yield (i, *found), run + rest
        for found, rest in walk(at + 1, run + zh[at]):
            yield found, rest
    yield from walk(0, "")


def _borne(found: tuple, en: list[str], rows: list[dict]) -> list[str] | None:
    """The en name's words that are left when each row read in the zh name has taken one of its words or phrases
    from it; None where a row finds none, or a word of any row of the table is left over."""
    if not found:
        text = " " + " ".join(en).lower() + " "
        return None if any(f" {p.lower()} " in text for r in rows for p in r["en"]) else en
    for phrase in rows[found[0]]["en"]:
        ws = phrase.split()
        for at in range(len(en) - len(ws) + 1):
            if [w.lower() for w in en[at:at + len(ws)]] == [w.lower() for w in ws]:
                left = _borne(found[1:], [*en[:at], "\x00", *en[at + len(ws):]], rows)  # the gap keeps what was apart apart
                if left is not None:
                    return left
    return None


def _same_names(names: dict, land: dict | None, rows: list[dict]) -> str | None:
    """What is wrong between a zh and an en full name, in words, or None. `land`: the record's short names where
    they stand whole in both full names: what names the land, read as one word of its own, so that a land whose
    name holds a word of the table (北维京岛, a Freeport) is not taken apart."""
    if land:
        rows = [*rows, {"zh": land["zh"], "en": [land["en"]]}]
    en = _words(names["en"])
    for found, rest in _cuts(names["zh"], rows):
        left = _borne(found, en, rows)
        if left is not None and bool(rest.strip(JOINTS)) == bool([w for w in left if w != "\x00"]):
            return None
    zh_rows = max((f for f, _r in _cuts(names["zh"], rows)), key=len)
    said = "、".join(f"{rows[i]['zh']} ({' / '.join(rows[i]['en'])})" for i in zh_rows) or "none of the table's words"
    return (f"the full names {names['zh']} / {names['en']} do not say the same: the zh name reads as {said}, and no reading of it is borne out by the en name "
            f"word for word (each word of schema/card.json generic_name_words.terms that one name has, the other has; beside them both name something or neither). "
            f"A word of this kind that the table lacks is added to it; a land's name that holds such a word is the record's short name")


def name_errors(world) -> list[str]:
    """M323: a short name is made of its full name, and the full name says the same in both languages.

    - The full names, of every division that is a state, a registered country or a first-level unit, with or without
      a short name: the words of the one table of name words (atlas/namewords.py: what kind of body it is, what it
      says of itself, the form of its land) that stand in the zh full name stand in the en one, and none stands in
      the en one alone; and beside those words both names name something, or neither does. The zh name is read
      every way it can be cut into the table's words (a word that stands in it is always read, alone or inside a
      longer one), and it passes when the en name bears one reading out. A full name that drops in one language a
      word it has in the other (a "national", a "federation") is refused.
    - The short name, of every division and union of states that has one (a bloc, an international; an
      organisation's, a company's or a party's short name is a trade name or an abbreviation of another kind and is
      not held): the characters of the zh short name stand in the zh full name in their order, and each word of the
      en short name is a word of the en full name, in that form or another (namewords.same_word, the rule the code
      check knows a name's inflections by). A short name that holds an epithet the full name lacks is refused.
    What it does not see: whether what names the land is the same in both (the proper names are not compared; the
    short names, where they stand whole in both full names, are taken for the land's name unexamined); a word of the
    kind the table lists that the table does not have; a name in a third language; a bloc's or an international's
    full names (their words are of other kinds); and the zh short name beyond its characters' order (a bad
    abbreviation made of the full name's own characters passes)."""
    from . import figures, namewords  # noqa: PLC0415
    out = namewords.definition_errors()
    if out:
        return out
    rows = namewords.terms()
    states = set(state_level(world)) | set(world.off_map_states())
    for kind, rid, rec in figures.sources(world):
        names, short = rec.get("names"), rec.get("short_names")
        if kind not in NAMED_BODIES or not _both(names):
            continue
        if kind == "division" and (rid in states or rec.get("subtype") == "dependency"):
            whole = _both(short) and short["zh"] in names["zh"] and f" {short['en'].lower()} " in f" {' '.join(_words(names['en'])).lower()} "
            if said := _same_names(names, {"zh": short["zh"], "en": " ".join(_words(short["en"]))} if whole else None, rows):
                out.append(f"{rid}: {said}")
        if not _both(short):
            continue
        if not _within(short["zh"], names["zh"]):
            out.append(f"{rid}: the short name {short['zh']} is not made of the full name {names['zh']} (its characters, in their order): "
                       f"a short name is a shorter form of the full one")
        if lost := [w for w in _words(short["en"]) if not any(namewords.same_word(w, f) for f in _words(names["en"]))]:
            out.append(f"{rid}: the short name {short['en']} has {', '.join(lost)}, which the full name {names['en']} has not: "
                       f"a short name is a shorter form of the full one")
    return out


def road_word_errors(world, entities: dict) -> list[str]:
    """M317: card text that names a road by its number or its link calls it what its state's road system calls its
    class (the name its card is headed with: schema/enums.json road_system, `words`), or by the heading that system
    lists such roads under. 领道 K04A-S101 on an island whose system calls that road a 干线公路 is refused: the card
    says one thing in its heading and another in its text.

    Read in the sources' text of every card. Seen: a class word of any road system directly before the number or
    the link (领道 K04A-S101, 领道[[rte_…]]), directly after it (K04A-S101 领道), with or without a space, with the
    number in brackets after the word (领道（K04A-S101）), and in English with a plural s. A word is refused only
    when it is the word of another class: one of the road's own words that stands at the same place wins, and so
    does the plain noun the road's own word ends with (沿海高速公路 before a 国家高速公路's number says nothing
    else of it, though 高速公路 alone is what another system calls its own class).
    Not seen: a road named without its number or link (这条领道); a class word that stands further from the number
    than that (a word between them); and a class word no road system has."""
    import re  # noqa: PLC0415
    from . import figures  # noqa: PLC0415
    systems = schema.names("road_system")
    words = {"zh": set(), "en": set()}
    own: dict[str, list[dict]] = {}  # a road's number, or its id → what it may be called, by language (each road that bears the number)
    for row in systems.values():
        for w in row["words"].values():
            words["zh"] |= {w["zh"], w["heading"]["zh"]}
            words["en"] |= {w["en"].lower(), w["heading"]["en"].lower()}
    for eid, e in entities.items():
        if e.get("kind") != "route":
            continue
        _sid, system = road_system_of(e, entities)
        w = (systems.get(system) or {}).get("words", {}).get(e.get("network"))
        if w:
            may = {"zh": {w["zh"], w["heading"]["zh"]}, "en": {w["en"].lower(), w["heading"]["en"].lower()}}
            for key in (eid, e.get("ref")):
                if key:
                    own.setdefault(key, []).append(may)
    if not own:
        return []
    named = r"(?:\[\[(?P<{0}id>rte_[0-9a-z]{{6}})\]\]|(?P<{0}ref>[A-Z][A-Za-z]*-?[A-Z0-9][A-Z0-9-]*|[A-Z]+\d+[A-Z0-9-]*))"
    find = {}
    for l in words:
        # the class words in any case in English; a road's number is read as it is written (capitals and digits)
        word = ("(?i:" if l == "en" else "(?:") + "|".join(sorted(map(re.escape, words[l]), key=len, reverse=True)) + ")" + ("s?" if l == "en" else "")
        before = rf"(?P<w1>{word})\s?[（(]?\s?" + named.format("a")
        after = named.format("b") + rf"\s?(?P<w2>{word})" + (r"(?![A-Za-z])" if l == "en" else "")
        find[l] = re.compile(before + "|" + after)
    out = []
    for _kind, rid, rec in figures.sources(world):
        for box, key, at, lang in figures.texts(rec):
            if lang not in find:
                continue
            text = box[key]
            for m in find[lang].finditer(text):
                road = m.group("aid") or m.group("aref") or m.group("bid") or m.group("bref")
                if road not in own:
                    continue
                called = m.group("w1") or m.group("w2")
                plain = called.lower()
                plain = plain[:-1] if lang == "en" and plain.endswith("s") and plain[:-1] in words["en"] else plain
                if m.group("w1"):  # the word before: one of the road's own words may end where the found word ends
                    upto = text[:m.end("w1")].lower()
                    fits = lambda w: upto.endswith(w) or (lang == "en" and upto.endswith(w + "s"))  # noqa: E731
                else:              # the word after: one of the road's own words may start where the found word starts
                    since = text[m.start("w2"):].lower()
                    fits = lambda w: since.startswith(w)  # noqa: E731
                # the road's own word, or the plain noun its own word ends with (高速公路 of a 国家高速公路: 沿海高速公路 is no other class)
                if not any(fits(w) or w.endswith(plain) for may in own[road] for w in may[lang]):
                    out.append(f"{rid} {at}: calls {road} a {called!r}; its state's road system calls it {' / '.join(sorted(own[road][0][lang]))} "
                               f"(schema/enums.json road_system): the text follows the name the road's card is headed with")
    return out


def quote_errors(entities: dict, skip: bool = False) -> list[str]:
    """world/quotes.json (the lines the loader shows while the data comes) names cards by id with a copy of each
    card's name: every id is a built card, and the name is the card's name or its short name, in both languages, so
    the copy cannot go stale when a card is renamed or removed. Held on the built cards (some are lines and streets
    the build makes), by every build and verify.py."""
    import json  # noqa: PLC0415
    path = ROOT / "world" / "quotes.json"
    out = []
    for q in json.loads(path.read_text(encoding="utf-8")) if path.exists() else []:
        e = entities.get(q.get("id"))
        if e is None:
            out.append(f"world/quotes.json: {q.get('id')} is no card")
        elif not any(q.get("name") == {l: n.get(l) for l in ("zh", "en")} for n in (e.get("names") or {}, e.get("short_names") or {})):
            out.append(f"world/quotes.json: {q['id']}: the name copied there is no longer its card's name or short name")
        if not _both(q):
            out.append(f"world/quotes.json: {q.get('id')} has no line in zh and en")
    return out


def region_records(world, entities: dict) -> list[dict]:
    """Each region as the site reads it, in the generators' order: its key, the name of its land, and the state-level
    bodies that hold land in it, by code. Merged onto the region's built record (bounds, centre) in manifest.json."""
    level = state_level(world)
    out = []
    for spec in world.generators:
        root = world.entities[spec["territory"]]
        land = spec.get("island_names") or root.get("names") or {}
        members = world.region_members(spec)
        states = sorted((m for m in members if m in level and not world.off_map(m) and not landless(world.entities[m])),
                        key=lambda m: (str((world.entities[m].get("codes") or {}).get("numeric", "")), m))
        out.append({"key": spec["_region"], "names": {k: land[k] for k in ("zh", "en") if k in land}, "states": states})
    return out


def write_regions(world, entities: dict, built: list[dict]) -> list[dict]:
    """The manifest's regions: each built record (id, bounds, centre, quality) with the region's own traits."""
    by_root = {spec["territory"]: rec for spec, rec in zip(world.generators, region_records(world, entities))}
    drop = ("key", "names", "states")
    return [{**{k: v for k, v in r.items() if k not in drop}, **by_root[r["id"]]} for r in built]
