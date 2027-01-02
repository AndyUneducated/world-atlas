"""The checks of the world sources (build.py --check): what World has loaded, held to its rules.

`source_errors` is the check the table registers (atlas/checks.py, `the sources hold together`); the rest are its
parts. They read a World and change nothing in it (pipeline/tests/faults.py holds them to that: the map is made from
the same world after them). They were World's methods until M331. They stand apart so that nothing the map is made by
holds them: atlas/world.py, the loader, is in the map's cache key, and this module and the lists only a check reads
are in none (atlas/cache.py: the key follows the imports of the map's modules, and no module of the map may import
this one; a build stops if code here runs while the map is made). An edit to a check rebuilds no region."""
from __future__ import annotations

import re

from . import filing, placeforms, schema
from .world import (BACKGROUND_NETWORKS, COASTAL_LAYOUTS, FACILITY_LAYOUTS, ID_PATTERN, METRO_LINE_TEXT,
                    OPERATOR_KIND, RAIL_NETWORKS, REQUIRED_LANGS, SITE_VARIANTS, STATE_UNITS,
                    TEXT_KEYS)

# The lists of allowed values below that a card carries come from the cards' definition (schema/enums.json, M313):
# one list, which the site's types and tables of names are generated from too.
# The levels: a state (country: one of the registry's, off the map; one drawn on it; a government in exile) has
# no parent; a territory (dependency) is a country's; a city (locality) is a territory's or a state's; a
# district (borough) is a territory's city's, or a state's city's (M238: a ward drawn over the city after its layout).
DIVISION_SUBTYPES = schema.values("division_type")
PARENT_SUBTYPES = {"country": (), "dependency": ("country",), "locality": ("dependency", "country"), "borough": ("locality",)}
# World Geographic Code (docs/codes.md, M168): the globe in 10° zones, rows A–R from the south, columns 01–36
# from 180°W (K04 = 10°–20°N, 150°–140°W). A state or territory has a three-letter code, a numeric code (its
# capital's zone as four digits, then its serial in the zone: 130501) and from them its calling code and domain;
# a division below it extends its parent's code by two digits a level (VAN-01, VAN-01-03), a city has a city
# code (VAN SVT). Real countries (China, the United States) keep their ISO 3166-1 codes.
ALPHA3 = re.compile(r"[A-Z]{3}")
ZONE = re.compile(r"([A-R])(\d\d)")
CITY_CODE = re.compile(r"[A-Z]{3} [A-Z]{3}")


def zone_digits(zone: str) -> str:
    """A zone's four-digit form: K04 → 1104."""
    return f"{ord(zone[0]) - 64:02d}{zone[1:]}"


# How a first-level unit stands towards its state's government, and its residents' citizenship (M149).
STANCES = schema.values("stance")
# Organisations other than parties (politics.yaml organizations:, M149): what kind each is.
ORG_TYPES = schema.values("org_type")  # company: M300, world/companies/
CITIZENSHIP = schema.values("citizenship")
# What a state may mark not applicable (na:), giving the reason: a government in exile has no people of its own.
NA_FIELDS = schema.values("na_field")
# What a state may claim without controlling it (uncontrolled:); its card marks them so.
UNCONTROLLED_FIELDS = schema.values("uncontrolled")
SITE_LAYOUTS = ("complex", "hall", "courtyard", "slab", "lshape", "block", "campus", "ring", "stadium", "tower", "dome", "park", "plaza", "market",
                *FACILITY_LAYOUTS)
HARBOUR_TERMINALS = ("container", "bulk", "oil", "roro")
# operating speed of each rail tier, km/h: [floor, ceiling)
RAIL_TIER_SPEEDS = {"conventional": (80, 400), "high_speed": (400, 500), "maglev": (500, 10**6), "vacuum": (600, 10**6)}
# Road networks and the class of road each builds (generated feeders and access roads are municipal roads).
NETWORK_CLASS = {k: row["class"] for k, row in schema.names("network").items() if k.endswith(("_expressway", "_highway", "_road"))}
OPERATOR_KINDS = tuple(dict.fromkeys(OPERATOR_KIND.values()))
# A territory's or city's emblems (symbols:), and a territory's basic facts (facts:).
LOCAL_SYMBOLS = schema.values("local_symbol")
LOCAL_FACTS = ("calling_code", "time_zone", "driving")
# A wonder on a line is one of its built structures (named in the build); elsewhere it is the entity itself.
WONDER_STRUCTURES = schema.values("structure_kind")
TRAIT_KEYS = ("industries", "heritage", "age", "income", "ethnicity", "founded", "military_power")
ROUTE_SHIELDS = schema.values("shield_style")  # territorial route shield designs, see src/lib/shields.ts
FLAGS = schema.values("territory_flag")  # territory flag designs, drawn in src/lib/flags.tsx
# City flags: the layouts src/lib/cityFlags.tsx draws; state flags, each its own drawing in src/lib/nationFlags.tsx; the
# charges src/lib/emblems.tsx, charges.tsx and chargesHeraldic.tsx draw. The site's tables are typed by the same
# lists (src/lib/schema/cards.gen.ts), so a name with no drawing does not compile.
FLAG_LAYOUTS = schema.values("flag_layout")
NATION_FLAGS = schema.values("flag_design")
FLAG_CHARGES = schema.values("flag_charge")
# A state's card block (nation: in a region's nation, a government in exile or a country): kinds of state and the facts it lists.
NATION_KEYS = ("ideology", "government", "regime", "head", "power", "bloc", "bloc_role", "recognition", "executive", "legislature", "judiciary", "military", "wars",
               "allies", "rivals", "backers", "religion", "freedom", "refugees", "symbols", "facts", "heir", "predecessors", "offices",
               "culture", "travel", "name_langs")
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
POLITICS_SYSTEMS = schema.values("electoral_system")
# a party's place on the scales of expert party surveys, 0 to 10: economic left to right, social
# green-alternative-libertarian to traditional-authoritarian-nationalist, the territory's self-rule to
# the centre's, and ecology to growth
PARTY_AXES = schema.values("party_axis")
PARTY_ORGANISATION = schema.values("party_organisation")
# what kind of party it is (M131): sets the leader's title when the party gives none, its second office and the
# rest of its leadership (politics.PARTY_OFFICES)
PARTY_TYPES = ("leninist", "socialist", "centre", "grassroots", "community", "front", "convention", "religious", "monarchist",
               "traditional", "armed", "regime")
# where a party stands at home: leads the government, sits in it, is a licensed partner of the ruling party,
# holds the majority in a parliament that forms no government, opposes it, or holds no seats; a party of a
# fixed-chamber state with no seat there is lawful but unseated (extra), outlawed, clandestine, in exile or
# an armed organisation
PARTY_STANDINGS = tuple(v for v, row in schema.names("party_standing").items() if row.get("seated"))
# a party with no seat is lawful outside the chamber, or illegal at home and seated abroad (the atlas lists no
# underground or armed groups: an outlawed party works from exile and backs them from there)
UNSEATED_STANDINGS = tuple(v for v, row in schema.names("party_standing").items() if row.get("unseated"))
STREET_STYLES = ("planned", "mixed", "organic")
BUILDING_MIX_KEYS = ("slabs", "towers", "perimeter", "houses", "podium", "industrial", "civic", "park")
# Landforms the generator detects and names by location (see pipeline/atlas/coast.py).
DETECT_KINDS = ("island", "bay", "fjord", "cape", "strait", "estuary", "river", "peak", "pass", "glacier")
# Natural feature subtypes: the detected landforms, those the generator draws (ranges, ridges, volcanoes,
# plateaus, lakes) and named groups of islands (archipelago).
FEATURE_SUBTYPES = schema.values("natural_type")
STRUCTURE_KINDS = ("bridge", "tunnel")  # a line's structure_names: its longest bridge or tunnel


def both(v) -> bool:
    """A text given in both required languages (zh and en)."""
    return isinstance(v, dict) and all(v.get(lang) for lang in REQUIRED_LANGS)


def _polyline(pts) -> bool:
    return isinstance(pts, list) and len(pts) >= 2 and all(isinstance(p, list) and len(p) == 2 for p in pts)


def _ring(path) -> bool:
    return isinstance(path, list) and len(path) >= 3 and all(isinstance(p, list) and len(p) == 2 for p in path)


# How a further chamber of a legislature is filled (M181): by election, by the delegations of a state's units, by
# appointment, by birth, by office, by lot, by the trades and bodies of a corporate state, or by several of these.
CHAMBER_BASES = schema.values("chamber_basis")


def chamber_errors(leg: dict) -> list[str]:
    """A legislature's further chambers (chambers:, after its first): each has names, seats, a basis, what it may
    do (powers) and groups (names, seats, color) filling its seats, all in zh and en; relations, how the chambers
    settle a disagreement, is given wherever there is more than one."""
    both = lambda v: isinstance(v, dict) and all(v.get(lang) for lang in REQUIRED_LANGS)
    out = []
    for i, c in enumerate(leg.get("chambers", []) or []):
        groups = c.get("groups", [])
        if "quota" in c:  # delegated by the units: the build fills the groups from their governments
            groups = [{"names": {"zh": "-", "en": "-"}, "seats": sum(c["quota"].values()), "color": "#000000"}]
        if not (both(c.get("names")) and isinstance(c.get("seats"), int) and c["seats"] > 0 and c.get("basis") in CHAMBER_BASES
                and both(c.get("powers")) and groups and sum(g.get("seats", 0) for g in groups) == c["seats"]
                and all(both(g.get("names")) and isinstance(g.get("seats"), int) and HEX.match(str(g.get("color", ""))) for g in groups)):
            out.append(f"chamber {i + 2}: names, seats, basis ({', '.join(CHAMBER_BASES)}), powers and groups filling its seats")
    if (leg.get("chambers") or leg.get("upper")) and not both(leg.get("relations")):
        out.append("a legislature of more than one chamber says how they settle a disagreement (relations, zh and en)")
    return out


def source_errors(world) -> list[str]:
    # the modules of the cards, which read the world: imported here and not at the top, since military.py takes the
    # flag rules from this module
    from . import codecheck, figures, military, traits  # noqa: PLC0415
    return (schema.definition_errors() + traits.definition_errors() + codecheck.errors(world) + traits.errors(world) + _source_key_errors(world) + filing.errors(world) + military.source_errors(world) + figures.source_errors(world) + world.structure_errors + world.flag_record_errors + _international_errors(world) + _bloc_errors(world) + _state_and_entity_errors(world) + _division_errors(world) + _route_errors(world)
            + _line_errors(world) + _feature_errors(world) + _place_errors(world) + _railway_errors(world)
            + _crossing_errors(world) + _generator_errors(world) + _politics_errors(world) + _organization_errors(world))


def flag_errors(d: dict, drawn_ok: bool = False) -> list[str]:
    """A city flag names a known layout, #RRGGBB tinctures and known charges. A party's or organisation's flag
    (drawn_ok) may instead name a drawing in src/lib/nationFlags.tsx, for flags after a real model (2026-12-18)."""
    f = d.get("flag")
    if drawn_ok and isinstance(f, str):
        return [] if f in NATION_FLAGS else [f"{f!r} is not a drawing in src/lib/nationFlags.tsx"]
    if not isinstance(f, dict):
        return ["missing: a city flag gives at least a layout and its colours"]
    out = []
    if f.get("layout") not in FLAG_LAYOUTS:
        out.append(f"layout {f.get('layout')!r} is not one of {', '.join(FLAG_LAYOUTS)}")
    colours = [*(f.get("colors") or []), *(f[k] for k in ("charge_color", "outline") if k in f), *(x.get("color") for x in f.get("extra", []))]
    if not f.get("colors") or not all(HEX.match(str(c)) for c in colours):
        out.append("colours must be #RRGGBB")
    for name in [f.get("charge"), *(x.get("charge") for x in f.get("extra", []))]:
        if name is not None and name not in FLAG_CHARGES:
            out.append(f"charge {name!r} is not drawn in src/lib/charges.tsx, chargesHeraldic.tsx or emblems.tsx")
    if "legend" in f and not d["names"].get(f["legend"]):
        out.append(f"legend language {f['legend']} has no name to write")
    return out


def _local_errors(world, d: dict) -> list[str]:
    """A territory's or city's emblems, and a territory's calling code, time zone, driving side and faiths."""
    out = []
    s = d.get("symbols", {})
    if not isinstance(s, dict) or set(s) - set(LOCAL_SYMBOLS) or not all(both(v) for v in s.values()):
        out.append(f"symbols name any of {', '.join(LOCAL_SYMBOLS)} (zh, en)")
    # M312: what a territory or province calls its emblems (区花, 州花, 省花) is its own usage, so it says so; a
    # city's are always the city's (市花), and say nothing
    f = d.get("facts", {})
    if not isinstance(f, dict) or set(f) - set(LOCAL_FACTS) or d["subtype"] != "dependency" and f \
            or not all(isinstance(f[k], str) for k in ("calling_code", "time_zone") if k in f) or f.get("driving", "right") not in ("left", "right"):
        out.append("a territory's facts may give calling_code, time_zone and driving (left, right)")
    rel = d.get("religion")
    if rel is not None and (d["subtype"] != "dependency" or not all(both(r.get("names")) and isinstance(r.get("share"), (int, float)) for r in rel)
                            or abs(sum(r["share"] for r in rel) - 100) > 0.5):
        out.append("a territory's religion lists faiths (names zh, en) with shares adding up to 100")
    return out


def _code_errors(world, d: dict) -> list[str]:
    """A state's or territory's codes (docs/codes.md): a state that is not on the map (`off_map`) its ISO 3166-1
    code, every other one a three-letter code, a numeric code from its zone and serial, and the calling code and
    domain that follow from them (or none, — or 无)."""
    codes = d.get("codes", {})
    if world.off_map(d["id"]):
        iso = codes.get("iso3166_1", {})
        ok = re.fullmatch(r"[A-Z]{2}", str(iso.get("alpha2", ""))) and ALPHA3.fullmatch(str(iso.get("alpha3", ""))) and re.fullmatch(r"\d{3}", str(iso.get("numeric", "")))
        return [] if set(codes) == {"iso3166_1"} and ok else ["a state that is off the map keeps the code of the standard for country codes: codes.iso3166_1 (alpha2, alpha3, numeric)"]
    out = []
    zone, num = str(codes.get("zone", "")), str(codes.get("numeric", ""))
    if set(codes) != {"alpha3", "numeric", "zone"} or not ALPHA3.fullmatch(str(codes.get("alpha3", ""))) or not ZONE.fullmatch(zone) \
            or not 1 <= int(zone[1:] or 0) <= 36 or not re.fullmatch(zone_digits(zone) + r"\d\d", num) or num.endswith("00"):
        return ["codes give alpha3 (three letters), zone (A–R and 01–36) and numeric (the zone's four digits and a two-digit serial from 01)"]
    facts = (d.get("nation") or {}).get("facts") or d.get("facts") or {}
    none = ("—", "无")
    if facts.get("calling_code") not in (None, *none, "+" + num.lstrip("0")):
        out.append(f"calling_code is +{num.lstrip('0')} (from the numeric code), or — where there is none")
    if facts.get("tld") not in (None, *none, "." + codes["alpha3"].lower()):
        out.append(f"tld is .{codes['alpha3'].lower()} (from the three-letter code), or — where there is none")
    return out


def _nation_errors(world, d: dict) -> list[str]:
    """A state's card block, the same for a region's nations, a government in exile and a country: what kind
    of state it is, who holds power, its bloc, armed forces, wars, faiths, freedoms, refugees, symbols and
    facts, each text in zh and en; and a card's worth of notes."""
    n = d.get("nation")
    if not isinstance(n, dict):
        return ["a nation needs its card block (nation:)"]
    out = []
    if extra := set(n) - set(NATION_KEYS):
        out.append(f"nation: unknown keys {', '.join(sorted(extra))}")
    if len(d.get("notes", {}).get("zh", "")) < 800:
        out.append("a nation's card (notes.zh) needs at least 800 characters")
    if not (n.get("ideology") and all(both(x) for x in n["ideology"])) or not both(n.get("government")) or not both(n.get("power")):
        out.append("nation: ideology (tags), government and power need zh and en")
    head = n.get("head", {})
    if not (both(head.get("title")) and both(head.get("name"))):
        out.append("nation: head gives the head of state's title and name (zh, en)")
    if n.get("bloc") is not None and n["bloc"] not in world.blocs:
        out.append(f"nation: bloc {n['bloc']} is not in world/registry/blocs.yaml")
    if not isinstance(n.get("recognition"), int):
        out.append("nation: recognition is how many of the world's other states recognise it (a whole number)")
    mil = n.get("military", {})
    if not (isinstance(mil.get("active"), int) and isinstance(mil.get("reserve"), int) and mil.get("strength") in (1, 2, 3, 4, 5)
            and isinstance(mil.get("forces"), list) and both(mil.get("equipment"))):
        out.append("nation: military gives active and reserve personnel, strength 1–5, forces and equipment (zh, en)")
    if not both(mil.get("service")):
        out.append("nation: military.service gives the military service age and obligation (zh, en), as the CIA does")
    for f in mil.get("forces") or []:
        if not both(f.get("names")):
            out.append("nation: each military force has names (zh, en); its branches are its force cards' (world/military), written by the build")
    for w in n.get("wars", []):
        if not (both(w.get("names")) and both(w.get("role")) and w.get("status") in ("active", "ceasefire", "frozen", "dispute", "ended")):
            out.append("nation: each war has names, the nation's role (zh, en) and a status: active, ceasefire, frozen, dispute or ended")
    for rel in ("allies", "rivals", "backers"):
        if bad := [x for x in n.get(rel, []) if x not in world.entities]:
            out.append(f"nation: unknown {rel} {', '.join(bad)}")
    none = lambda b: both(b.get("none")) and len(b) == 1
    out += [f"nation: {e}" for e in chamber_errors(n.get("legislature", {}))]
    elected = d["id"] in world.politics.get("legislatures", {})
    if elected and {"executive", "legislature", "judiciary"} & set(n):
        out.append("nation: a nation with an elected legislature in world/politics.yaml gives its government there")
    if not elected:
        leg = n.get("legislature", {})
        groups = leg.get("groups", [])
        if not none(leg) and not (both(leg.get("names")) and isinstance(leg.get("seats"), int) and groups
                and all(both(g.get("names")) and isinstance(g.get("seats"), int) and HEX.match(str(g.get("color", ""))) for g in groups)
                and sum(g["seats"] for g in groups) == leg["seats"]):
            out.append("nation: a fixed legislature has names, seats and groups (names, seats, color) filling them, or none (zh, en)")
        ex = n.get("executive", {})
        if not none(ex) and not (both(ex.get("names")) and all(both(m) for m in ex.get("ministries", []))
                                 and all(both(ex[k].get("title")) and both(ex[k].get("name", ex[k].get("title"))) for k in ("head", "deputy") if k in ex)
                                 and both(ex.get("notes", ex.get("names"))) and set(ex) <= {"names", "head", "deputy", "ministries", "notes"}):
            out.append("nation: executive gives names and ministries (zh, en), and may give head and deputy (title, name) and notes; or none")
        ju = n.get("judiciary", {})
        if not none(ju) and not (all(both(ju.get(k)) for k in ("names", "title", "law")) and isinstance(ju.get("judges"), int)
                                 and 1 <= ju["judges"] <= 15 and both(ju.get("notes", ju.get("law"))) and set(ju) <= {"names", "title", "law", "judges", "notes"}):
            out.append("nation: judiciary gives names, title, law (zh, en) and 1 to 15 judges, and may give notes; or none")
    if not all(isinstance(o, dict) and set(o) <= {"names", "title", "name"} and both(o.get("names")) and both(o.get("title"))
               and both(o.get("name", o.get("title"))) for o in n.get("offices", [])):
        out.append("nation: each office gives names and its holder's title (zh, en), and may name the holder; otherwise one is drawn")
    c = n.get("culture", {})
    if not isinstance(c, dict) or set(c) - {"holiday", "dish", "sport"} or not all(both(v) for v in c.values()):
        out.append("nation: culture may name the holiday, dish and sport (zh, en)")
    if (tr := n.get("travel")) is not None and not (isinstance(tr, dict) and tr.get("level") in (1, 2, 3, 4) and both(tr.get("note")) and len(tr) == 2):
        out.append("nation: travel gives the advice level (1 normal precautions to 4 do not travel) and a note (zh, en)")
    pools = world.politics.get("names", {}) | world.politics.get("local_names", {}).get(d["id"], {})
    if (nl := n.get("name_langs")) is not None and not (isinstance(nl, dict) and nl and all(
            lg in pools and isinstance(v, (int, float)) and v > 0 for lg, v in nl.items())):
        out.append("nation: name_langs gives the languages its officeholders are named in (with shares), each with a name pool")
    people = ([n["heir"]] if "heir" in n else []) + n.get("predecessors", [])
    if not all(isinstance(p, dict) and both(p.get("title")) and both(p.get("name")) and both(p.get("note", p.get("name"))) for p in people):
        out.append("nation: the heir and each predecessor give a title and name, and a predecessor may give a note (zh, en)")
    rel = n.get("religion", [])
    if not rel or not all(both(r.get("names")) and isinstance(r.get("share"), (int, float)) for r in rel) or abs(sum(r["share"] for r in rel) - 100) > 0.5:
        out.append("nation: religion lists faiths (names zh, en) with shares adding up to 100")
    fr = n.get("freedom", {})
    if set(fr) != {"political", "civil", "press", "economic"} or not all(isinstance(v, int) and 0 <= v <= 100 for v in fr.values()):
        out.append("nation: freedom scores political, civil, press and economic, each 0–100")
    ref = n.get("refugees", {})
    if not (isinstance(ref.get("hosted"), int) and isinstance(ref.get("abroad"), int)):
        out.append("nation: refugees gives hosted and abroad (whole numbers)")
    if not all(both(n.get("symbols", {}).get(k)) for k in ("anthem", "flower", "animal")):
        out.append("nation: symbols name the anthem, flower and animal (zh, en)")
    f = n.get("facts", {})
    if not (both(f.get("currency")) and f.get("driving") in ("left", "right")
            and all(isinstance(f.get(k), str) for k in ("currency_code", "time_zone", "calling_code", "tld"))):
        out.append("nation: facts give currency (zh, en), currency_code, time_zone, calling_code, tld and driving (left, right)")
    if not all(isinstance(f[k], (int, float)) and 0 <= f[k] <= 100 for k in ("gini", "unemployment", "inflation", "literacy") if k in f):
        out.append("nation: facts may give gini, unemployment, inflation (%) and literacy (%), each a number from 0 to 100")
    return out


def _state_errors(world, d: dict) -> list[str]:
    """What every state gives, the same for one off the map, one drawn on it and a government in exile: its
    card block, colour, flag, capital, codes (ISO 3166-1 for a state off the map, the World Geographic Code for
    the rest), people, land and traits,
    and its climate in words where the map draws none of its cities; what it marks not applicable (na:)
    it leaves out."""
    out = _nation_errors(world, d)
    na = d.get("na", {})
    skip = set(na.get("fields", []))
    if na and not (set(na) == {"fields", "note"} and both(na["note"]) and skip and skip <= set(NA_FIELDS)):
        out.append(f"na lists what does not apply, of {', '.join(NA_FIELDS)}, and a note (zh, en) saying why")
    if "parent" in d:
        out.append("a state has no parent")
    if not HEX.match(str(d.get("color", ""))):
        out.append("a state needs a colour (#RRGGBB) for its map tint and card accents")
    if d.get("flag") not in NATION_FLAGS:
        out.append("a state's flag is one of the drawings in src/lib/nationFlags.tsx")
    if not both(d.get("flag_notes")):
        out.append("a flag needs flag_notes (zh, en): what its colours and charges stand for")
    # `capital` is a city on the map; a state that is not on it (`off_map`) gives its capital's names instead, as
    # `capital_name` (M313: one field, one type)
    if ("capital" in d) == ("capital_name" in d) or ("capital_name" in d) != world.off_map(d["id"]):
        out.append("a state names its capital: capital (a city on the map) or, where the state is off the map (world/registry/countries.yaml), capital_name (zh, en)")
    elif "capital" in d and world.divisions.get(d["capital"] if isinstance(d["capital"], str) else "", {}).get("subtype") != "locality":
        out.append("capital is a city on the map (the names of a capital off the map go in capital_name)")
    elif "capital_name" in d and not both(d["capital_name"]):
        out.append("capital_name gives the names (zh, en) of a capital that is not on the map")
    out += _code_errors(world, d)
    if "population" in skip:
        if "population" in d:
            out.append("population is marked not applicable (na:), and given")
    elif not (isinstance(d.get("population"), (int, float)) and d["population"] > 0):
        out.append("a state gives its population")
    if not (isinstance(d.get("area_km2"), (int, float)) and d["area_km2"] > 0):
        out.append("a state gives its area_km2")
    if (unc := d.get("uncontrolled")) is not None and not (isinstance(unc, list) and unc and set(unc) <= set(UNCONTROLLED_FIELDS)):
        out.append(f"uncontrolled lists what the state claims but does not control, of {', '.join(UNCONTROLLED_FIELDS)}")
    if "traits" in skip:
        if "traits" in d:
            out.append("traits are marked not applicable (na:), and given")
    else:
        out += _trait_errors(world, d.get("traits", {}))
        if missing := [k for k in ("industries", "heritage", "age") if k not in d.get("traits", {})]:
            out.append(f"traits need {', '.join(missing)}")
        if d["id"] not in world.economy.get("base_gdp_per_capita", {}):
            out.append("a state needs its base_gdp_per_capita in world/economy.yaml")
    mapped = d["id"] in world.divisions and d["id"] in world._parents
    if "climate" not in skip and not mapped and not both(d.get("climate_notes")):
        out.append("a state with no cities on the map describes its climate (climate_notes, zh and en)")
    if "elections" in skip and d["id"] in world.politics.get("legislatures", {}):
        out.append("elections are marked not applicable (na:), and world/politics.yaml holds them")
    return out


def _trait_errors(world, traits: dict) -> list[str]:
    """A division's or country's traits name known industries, heritage, age and ethnicity."""
    econ, out = world.economy, []
    if extra := set(traits) - set(TRAIT_KEYS):
        out.append(f"unknown traits {', '.join(sorted(extra))} (use {', '.join(TRAIT_KEYS)})")
    if bad := [i for i in traits.get("industries", []) if i not in econ.get("industries", {})]:
        out.append(f"industries {', '.join(bad)} not in world/economy.yaml")
    for key, table in (("heritage", "heritage"), ("age", "age")):
        if key in traits and traits[key] not in econ.get(table, {}):
            out.append(f"{key} {traits[key]} not in world/economy.yaml")
    if "founded" in traits and not (isinstance(traits["founded"], int) and -3000 <= traits["founded"] <= 2049):
        out.append("founded is the year the place was founded (an integer, negative before year 1)")
    if "military_power" in traits and not isinstance(traits["military_power"], bool):
        out.append("military_power is true (a military power: its level-2 forces are filled in from 1,000 strong) or false")
    if "ethnicity" in traits and traits["ethnicity"] not in econ.get("ethnicity", {}).get("profiles", {}):
        out.append(f"ethnicity {traits['ethnicity']} not in world/economy.yaml")
    return out


def _bloc_errors(world) -> list[str]:
    out = []
    for bid, b in world.blocs.items():
        if len(b.get("notes", {}).get("zh", "")) < 500 or not b.get("notes", {}).get("en"):
            out.append(f"{bid}: a bloc's card (notes) needs zh of at least 500 characters, and en")
        if not HEX.match(str(b.get("color", ""))):
            out.append(f"{bid}: color must be #RRGGBB")
        members = [did for did, d in world.divisions.items() if d.get("nation", {}).get("bloc") == bid]
        if b.get("leader_nation") not in members:
            out.append(f"{bid}: leader_nation must be one of its member nations")
        if not all(isinstance(b.get(k), dict) and all(b[k].get(lang) for lang in REQUIRED_LANGS) for k in ("short_names", "motto", "doctrine")):
            out.append(f"{bid}: short_names, motto and doctrine need zh and en")
        # M278: a union as close as a state gives a state's card block (nation:) and its capital, and is shown as one
        if "nation" in b:
            out += [f"{bid}: {e}" for e in _nation_errors(world, b)]
            if world.divisions.get(b.get("capital"), {}).get("subtype") != "locality":
                out.append(f"{bid}: a union's capital is a city on the map")
            for key, keys in (("institutions", {"names", "seat", "notes"}), ("treaties", {"names", "year", "notes"}), ("opt_outs", {"state", "names", "notes"})):
                for x in b.get(key, []):
                    if set(x) - keys or not both(x.get("names")) or not both(x.get("notes", x.get("names"))):
                        out.append(f"{bid}: each of its {key} gives names and may give notes (zh, en), and {', '.join(sorted(keys - {'names', 'notes'}))}")
                    if key != "institutions" and not all(x.get(k) for k in keys - {"names", "notes"}):
                        out.append(f"{bid}: each of its {key} gives {', '.join(sorted(keys - {'names', 'notes'}))}")
                    for ref in (x[k] for k in ("seat", "state") if k in x):
                        if ref not in world.entities:
                            out.append(f"{bid}: {key}: {ref} does not exist")
        # an alliance flies a flag of its own, drawn in src/lib/nationFlags.tsx
        if b.get("flag") not in NATION_FLAGS:
            out.append(f"{bid}: a bloc's flag is one of the drawings in src/lib/nationFlags.tsx")
        if not all((b.get("flag_notes") or {}).get(lang) for lang in REQUIRED_LANGS):
            out.append(f"{bid}: a flag needs flag_notes (zh, en): what its colours and charges stand for")
    return out


def _international_errors(world) -> list[str]:
    """world/registry/internationals.yaml (M196): each international's card, colour, seat and members; a party or
    organisation belongs to at most one, and the parties of China's territories and of California only observe."""
    out, seen = [], {}
    parties = {p["id"]: p for p in world.politics.get("parties", [])}
    orgs = {o["id"] for o in world.politics.get("organizations", []) or []}
    for iid, i in world.internationals.items():
        if len((i.get("notes") or {}).get("zh", "")) < 500 or not (i.get("notes") or {}).get("en"):
            out.append(f"{iid}: an international's card (notes) needs zh of at least 500 characters, and en")
        if not HEX.match(str(i.get("color", ""))):
            out.append(f"{iid}: color must be #RRGGBB")
        if i.get("hq_in") not in world.divisions:
            out.append(f"{iid}: hq_in is the division (a city) its secretariat sits in")
        if not all(isinstance(i.get(k), dict) and all(i[k].get(lang) for lang in REQUIRED_LANGS) for k in ("short_names", "motto", "doctrine")):
            out.append(f"{iid}: short_names, motto and doctrine need zh and en")
        if i.get("flag") not in NATION_FLAGS or not all((i.get("flag_notes") or {}).get(lang) for lang in REQUIRED_LANGS):
            out.append(f"{iid}: a flag (one of the drawings in src/lib/nationFlags.tsx) and flag_notes (zh, en)")
        if not isinstance(i.get("founded"), int):
            out.append(f"{iid}: founded is a year")
        for m in i.get("membership", []):
            mid = m.get("id")
            if mid not in parties and mid not in orgs:
                out.append(f"{iid}: member {mid} is not a party or organisation")
            if m.get("status") not in ("member", "observer", "associate", "former", "expelled"):
                out.append(f"{iid}: {mid}: status is member | observer | associate | former | expelled")
            if mid in seen:
                out.append(f"{iid}: {mid} already belongs to {seen[mid]}")
            seen[mid] = iid
            p = parties.get(mid)
            if p and m.get("status") == "member" and not p.get("state"):
                home = max(p.get("targets", {"": 1}), key=p.get("targets", {"": 1}).get)
                if world.off_map(sov := world.divisions.get(home, {}).get("parent")):
                    out.append(f"{iid}: {mid} is a party of a territory of {world.states[sov]['names']['en']}, a state that is not on the map; it may only observe")
        if not any(m.get("status") == "member" for m in i.get("membership", [])):
            out.append(f"{iid}: needs full members")
    return out


def _source_key_errors(world) -> list[str]:
    """M313: every source record is as its kind's definition says, to its full depth (schema/kinds/<kind>.json:
    the card's fields as a record writes them and the kind's inputs, or the record's own shape `source`), and a
    state's plate styles are as their shape says. One line per kind, path and fault, with how many records and
    the first of them. No text of a record is printed."""
    import yaml as _yaml  # noqa: PLC0415
    groups = world.records_by_kind()
    found: dict[str, list[str]] = {}
    for kind, records in groups:
        for rid, r in records.items():
            for e in schema.source_errors(kind, r, "\0"):
                found.setdefault(f"{kind} record{e[1:]}", []).append(rid)
    plates = (_yaml.safe_load((world.root / "registry" / "plates.yaml").read_text(encoding="utf-8")) or {}).get("states") or {}
    for sid, st in (plates.items() if isinstance(plates, dict) else []):
        for what, style, shape in ((["style"], (st or {}).get("style"), "PlateStyle"),
                                   *((["styles", k], v, "PlateStylePart") for k, v in ((st or {}).get("styles") or {}).items()),
                                   *((["series", str(i)], x.get("style"), "PlateStylePart") for i, x in enumerate((st or {}).get("series") or []))):
            if style is not None:
                for e in schema.value_errors(style, shape, "\0"):
                    found.setdefault(f"plates.yaml {what[0]}{e[1:]}", []).append(sid)
    return [f"{msg}: {len(ids)} record{'s' if len(ids) > 1 else ''} (first: {ids[0]})" for msg, ids in sorted(found.items())]


def _state_and_entity_errors(world) -> list[str]:
    """Every state's card and ISO code; every entity's id, names, status and wonder."""
    errors: list[str] = []
    for sid, s in world.states.items():
        errors += [f"{sid}: {e}" for e in _state_errors(world, s)]
    for eid, e in world.entities.items():
        if not ID_PATTERN.match(eid):
            errors.append(f"{eid}: malformed id")
        for lang in REQUIRED_LANGS:
            if not e.get("names", {}).get(lang):
                errors.append(f"{eid}: missing name in '{lang}'")
        if e.get("status") not in ("canon", "draft", "generated"):
            errors.append(f"{eid}: status must be canon | draft | generated")
        if (w := e.get("wonder")) is not None:
            if not (isinstance(w, dict) and all(w.get(lang) for lang in REQUIRED_LANGS)):
                errors.append(f"{eid}: wonder needs zh and en: what makes it the territory's wonder")
            elif "structure" in w and (w["structure"] not in WONDER_STRUCTURES or eid not in {**world.routes, **world.railways}):
                errors.append(f"{eid}: wonder.structure is one of {', '.join(WONDER_STRUCTURES)} and only on a line")
    return errors


def _division_code_errors(world, d: dict, parent: dict, seen: dict[str, str]) -> list[str]:
    """A division's codes (docs/codes.md): a state or territory its own (checked with the state), every
    division below one its parent's code and a two-digit serial, a city also a city code; codes unique."""
    did, codes = d["id"], d.get("codes", {})
    out = []
    if d["subtype"] == "dependency" and "alpha3" in codes:  # a territory: the same codes as a state
        out += _code_errors(world, d)
        own = [codes.get("alpha3"), codes.get("numeric")]
    elif d["subtype"] == "country":
        own = [codes.get("alpha3"), codes.get("numeric")]
    else:
        admin = str(codes.get("admin", ""))
        pc = parent.get("codes", {})
        base = pc.get("admin") or pc.get("alpha3")
        if not base or not re.fullmatch(re.escape(base) + r"-\d\d", admin) or admin.endswith("-00"):
            out.append(f"admin code {admin or '(none)'} is the parent's code {base} and a two-digit serial from 01 (codes.admin)")
        want = {"admin", "city"} if d["subtype"] == "locality" else {"admin"}
        if set(codes) != want:
            out.append("a city's codes are admin and city; a district's or unit's, admin")
        if d["subtype"] == "locality":
            top = d
            while top.get("parent") in world.divisions and "alpha3" not in top.get("codes", {}):
                top = world.divisions[top["parent"]]
            a3 = top.get("codes", {}).get("alpha3", "")
            if not (CITY_CODE.fullmatch(str(codes.get("city", ""))) and str(codes.get("city", "")).startswith(a3 + " ")):
                out.append(f"city code {codes.get('city')} is the state's code {a3} and three letters")
        own = [admin, codes.get("city")]
    for c in own:
        if c and c in seen:
            out.append(f"code {c} already used by {seen[c]}")
        elif c:
            seen[c] = did
    return out


def _division_errors(world) -> list[str]:
    """Every division's level and parent, admin code, flag, colour, children's totals and traits."""
    errors: list[str] = []
    codes: dict[str, str] = {}
    for did, d in world.divisions.items():
        if d["subtype"] not in DIVISION_SUBTYPES:
            errors.append(f"{did}: unknown subtype {d['subtype']}")
            continue
        if d["subtype"] != "country" and {"symbols", "facts", "religion"} & set(d):
            errors += [f"{did}: {e}" for e in _local_errors(world, d)]
        if d["subtype"] == "country":
            parent = {"codes": {}}
        else:
            parent = world.entities.get(d.get("parent", ""))
            want = PARENT_SUBTYPES[d["subtype"]]
            if parent is None or parent.get("subtype") not in want:
                errors.append(f"{did}: parent {d.get('parent')} is not a {' or '.join(want)}")
                continue
        errors += [f"{did}: {e}" for e in _division_code_errors(world, d, parent, codes)]
        if d.get("route_shield", "crest") not in ROUTE_SHIELDS:
            errors.append(f"{did}: route_shield must be one of {', '.join(ROUTE_SHIELDS)}")
        if d["subtype"] == "dependency" and did in world._state_units:  # a province laid out as a unit, like a city
            if not HEX.match(str(d.get("color", ""))):
                errors.append(f"{did}: a province drawn as a unit needs a colour (#RRGGBB)")
            errors += [f"{did}: flag {e}" for e in (flag_errors(d) if isinstance(d.get("flag"), dict) else
                                                     [] if d.get("flag") in FLAGS else ["a province's flag is a city-style flag or one of " + ", ".join(FLAGS)])]
            if world.divisions.get(d.get("capital", ""), {}).get("parent") != did:
                errors.append(f"{did}: a province drawn as a unit names its capital, one of its cities")
        elif d["subtype"] == "dependency" and d.get("flag") not in FLAGS:
            errors.append(f"{did}: a territory needs a flag, one of {', '.join(FLAGS)}")
        if d["subtype"] == "dependency":
            if "stance" in d and d["stance"] not in STANCES:
                errors.append(f"{did}: stance is one of {', '.join(STANCES)}")
            if "citizenship" in d and d["citizenship"] not in CITIZENSHIP:
                errors.append(f"{did}: citizenship is one of {', '.join(CITIZENSHIP)}")
        if d["subtype"] == "locality":
            if not HEX.match(str(d.get("color", ""))):
                errors.append(f"{did}: a city needs a colour (#RRGGBB) for its map tint and card accents")
            errors += [f"{did}: flag {e}" for e in flag_errors(d)]
        if d["subtype"] in ("dependency", "locality") and not all(d.get("flag_notes", {}).get(lang) for lang in REQUIRED_LANGS):
            errors.append(f"{did}: a flag needs flag_notes (zh, en): what its colours and charges stand for")
        kids = world.children(did)
        if kids and d.get("area_km2"):
            total = sum(k.get("area_km2", 0) for k in kids)
            if abs(total - d["area_km2"]) > 0.5:
                errors.append(f"{did}: children area {total} != {d['area_km2']}")
        if kids and d.get("population"):
            total = sum(k.get("population", 0) for k in kids)
            if abs(total - d["population"]) > 100:
                errors.append(f"{did}: children population {total} != {d['population']}")
        if d["subtype"] != "country":
            errors += [f"{did}: {e}" for e in _trait_errors(world, d.get("traits", {}))]
        if d["subtype"] in ("locality", "borough"):
            merged = {**parent.get("traits", {}), **d.get("traits", {})} if d["subtype"] == "borough" else d.get("traits", {})
            if missing := [k for k in ("industries", "heritage", "age") if k not in merged]:
                errors.append(f"{did}: traits need {', '.join(missing)} (here or in the city)")
    return errors


def _structure_name_errors(rid: str, r: dict) -> list[str]:
    return [f"{rid}: structure_names gives the longest bridge or tunnel its names (zh, en)"
            for kind, names in r.get("structure_names", {}).items()
            if kind not in STRUCTURE_KINDS or not all(names.get(lang) for lang in REQUIRED_LANGS)]


def _route_errors(world) -> list[str]:
    """Every road's stops, number, options, given line, network and class."""
    errors: list[str] = []
    refs: dict[str, str] = {}
    for rid, r in world.routes.items():
        for v in r.get("via", []):
            if v not in world.divisions and not world.places.get(v, {}).get("site"):
                errors.append(f"{rid}: via {v} is not a division or a place with a site")
        if r["ref"] in refs:
            errors.append(f"{rid}: route number {r['ref']} already used by {refs[r['ref']]}")
        refs[r["ref"]] = rid
        if "build_order" in r and not (isinstance(r["build_order"], int) and r["build_order"] > 0):
            errors.append(f"{rid}: build_order must be a positive whole number")
        if "unlimited" in r and r["unlimited"] is not True:
            errors.append(f"{rid}: unlimited takes only true (no speed limit anywhere, towns and mountains included)")
        if r.get("ring") and len(r.get("via", [])) < 3:
            errors.append(f"{rid}: a ring needs at least three via divisions")
        for v in r.get("legs", {}):
            if v not in r.get("via", []):
                errors.append(f"{rid}: legs entry {v} is not one of the via divisions")
        if line := r.get("line"):
            if not _polyline(line.get("points")):
                errors.append(f"{rid}: line.points is a polyline [[x, y], …] in design km")
            via = r.get("via", [])
            ends = [via.index(line[k]) if line.get(k) in via else None for k in ("from", "to") if k in line]
            if None in ends or ends != sorted(set(ends)):
                errors.append(f"{rid}: line.from and line.to name via stops, from before to")
        errors += _structure_name_errors(rid, r)
        if r.get("network") not in world.engineering.get("standards", {}):
            errors.append(f"{rid}: no engineering standard for network {r.get('network')} (world/transport/engineering.yaml)")
        if r.get("network") in NETWORK_CLASS and r.get("class") != NETWORK_CLASS[r["network"]]:
            errors.append(f"{rid}: a {r['network']} road has class {NETWORK_CLASS[r['network']]}")
        if str(r.get("network", "")).startswith("territorial_") and not r.get("shield"):
            errors.append(f"{rid}: a territorial route needs a shield symbol (shield: <glyph>, see src/lib/shields.ts)")
        if r.get("shield") is not None and r["shield"] not in schema.values("glyph"):
            errors.append(f"{rid}: shield {r['shield']!r} is not a symbol the site draws (schema/enums.json glyph, src/lib/glyphs.ts)")
    return errors


def _line_errors(world) -> list[str]:
    """What roads and railways share: undersea crossings and construction backgrounds."""
    errors: list[str] = []
    for rid, r in [*world.routes.items(), *world.railways.items()]:
        straight = r.get("line") or r.get("straight") or any(leg.get("straight") for leg in r.get("legs", {}).values())
        if "undersea" in r and (r["undersea"] is not True or not straight):
            errors.append(f"{rid}: undersea takes only true, on a line drawn as given or a straight leg: its water crossings are tunnels under the seabed")
        if r.get("network") in BACKGROUND_NETWORKS and not all(r.get("background", {}).get(lang) for lang in REQUIRED_LANGS):
            errors.append(f"{rid}: an expressway, territorial highway or railway needs a background (zh, en): why and how it was built")
    return errors


def _feature_errors(world) -> list[str]:
    """Every natural feature's subtype, an archipelago's islands and a detected landform's kind and spot."""
    errors: list[str] = []
    for fid, f in world.features.items():
        if f["subtype"] not in FEATURE_SUBTYPES:
            errors.append(f"{fid}: subtype must be one of {', '.join(FEATURE_SUBTYPES)}")
        if f["subtype"] == "archipelago" and not all(world.features.get(i, {}).get("subtype") == "island"
                                                     for i in f.get("islands") or [None]):
            errors.append(f"{fid}: an archipelago lists its islands (ids of island features) in 'islands'")
        det = f.get("detect")
        if det is None:
            continue
        if det.get("kind") not in DETECT_KINDS:
            errors.append(f"{fid}: detect.kind must be one of {', '.join(DETECT_KINDS)}")
        at = det.get("at_km")
        if not (isinstance(at, list) and len(at) == 2 and all(isinstance(v, (int, float)) for v in at)):
            errors.append(f"{fid}: detect.at_km must be [x, y] in design km")
    return errors


def _place_errors(world) -> list[str]:
    """Every building type; every place's district, position, labels, military facts and site."""
    errors: list[str] = []
    for name, t in world.building_types.items():
        size = t.get("size_m") if isinstance(t, dict) else None
        if not isinstance(t, dict) or set(t) - {"subtype", *placeforms.TYPE_SITE_KEYS} or not t.get("subtype") \
                or t.get("layout") not in SITE_LAYOUTS or t.get("rural", True) is not True \
                or not (isinstance(size, list) and len(size) == 2 and all(isinstance(v, (int, float)) and v > 0 for v in size)) \
                or "variant" in t and t["variant"] not in SITE_VARIANTS.get(t.get("layout"), ()):
            errors.append(f"building type {name}: gives subtype, layout, size_m [along, across] and, where they apply, variant and rural: true")
        elif name != placeforms.type_name(t):
            errors.append(f"building type {name}: its name follows its parameters ({placeforms.type_name(t)}); a new size is a new type")
    group_file: dict[str, str] = {}
    for pid, p in world.places.items():
        if "group" in p and group_file.setdefault(p["group"], p["_source"]) != p["_source"]:
            errors.append(f"{pid}: group {p['group']} is also in {group_file[p['group']]}")
    for pid, p in world.places.items():
        if p.get("in") not in world.divisions:
            errors.append(f"{pid}: 'in' must name a division")
        if "at" in p:
            errors.append(f"{pid}: a place's fixed spot is written at_km: [x, y]; `at` names a card (M313)")
        if "at_km" in p and ("offset_km" in p or not (isinstance(p["at_km"], list) and len(p["at_km"]) == 2
                                                      and all(isinstance(v, (int, float)) for v in p["at_km"]))):
            errors.append(f"{pid}: at_km is a fixed spot [x, y] (design km) and replaces offset_km")
        if "short_names" in p and not (isinstance(p["short_names"], dict) and p["short_names"].get("zh") and p["short_names"].get("en")):
            errors.append(f"{pid}: short_names (the map label; the card shows the full names) needs zh and en")
        if p.get("subtype") == "government" and "short_names" in p and len(p.get("notes", {}).get("zh", "")) < 100:
            errors.append(f"{pid}: a government institution's card (notes.zh) needs at least 100 characters")
        if "access_road" in p and not (p["access_road"] is False and p.get("site")):
            errors.append(f"{pid}: access_road takes only false, on a sited facility with no road by design "
                          "(any other sited facility off the network gets one)")
        if mil := p.get("military"):
            for k in ("unit", "branch", "equipment", "access"):
                if not (isinstance(mil.get(k), dict) and mil[k].get("zh") and mil[k].get("en")):
                    errors.append(f"{pid}: military.{k} needs zh and en")
            if not (isinstance(mil.get("personnel"), int) and mil["personnel"] > 0):
                errors.append(f"{pid}: military.personnel must be a whole number of people")
        if site := p.get("site"):
            if site.get("layout") not in SITE_LAYOUTS:
                errors.append(f"{pid}: site layout must be one of {', '.join(SITE_LAYOUTS)}")
            size = site.get("size_m")
            if not (isinstance(size, list) and len(size) == 2 and all(isinstance(v, (int, float)) and v > 0 for v in size)):
                errors.append(f"{pid}: site size_m must be [along, across] in metres, both positive")
            if "variant" in site and site["variant"] not in SITE_VARIANTS.get(site.get("layout"), ()):
                errors.append(f"{pid}: site variant must be one of {', '.join(SITE_VARIANTS.get(site.get('layout'), ())) or 'none for this layout'}")
            if "angle_deg" in site and not isinstance(site["angle_deg"], (int, float)):
                errors.append(f"{pid}: site angle_deg must be a number (degrees, east = 0, counter-clockwise)")
            if site.get("rural", True) is not True:
                errors.append(f"{pid}: site rural is either true (deliberately out of town) or left out")
            if not world.is_leaf(p.get("in", "")):
                errors.append(f"{pid}: a place with a site must be 'in' a district, or a city with no districts")
            if site.get("layout") == "harbour":
                terms = site.get("terminals")
                if not (isinstance(terms, list) and len(terms) >= 2 and all(t in HARBOUR_TERMINALS for t in terms)):
                    errors.append(f"{pid}: harbour terminals must list 2 or more of {', '.join(HARBOUR_TERMINALS)} (one per mole, along the quay)")
            if site.get("layout") == "offshore_port" and "bridge_to" in site:
                to = world.places.get(site["bridge_to"], {})
                if to.get("in") != p.get("in") or to.get("site", {}).get("layout") not in COASTAL_LAYOUTS:
                    errors.append(f"{pid}: bridge_to must name a port or harbour in the same district")
    return errors


def _railway_errors(world) -> list[str]:
    """Every railway's network, stops, given line, colour, options, speed and name, by its tier."""
    errors: list[str] = []
    for rid, r in world.railways.items():
        if r.get("network") not in RAIL_NETWORKS:
            errors.append(f"{rid}: railway network must be one of {', '.join(RAIL_NETWORKS)}")
        via = r.get("via", [])
        if len(via) < 2:
            errors.append(f"{rid}: a railway needs at least two stops in via")
        for v in via:
            if world.divisions.get(v, {}).get("subtype") not in ("locality", "borough") and not world.places.get(v, {}).get("site"):
                errors.append(f"{rid}: via {v} is not a city, district or a place with a site")
        if line := r.get("line"):
            if not (r.get("maglev") or r.get("closed")) or not _polyline(line.get("points")):
                errors.append(f"{rid}: line.points ([[x, y], …] in design km) is for a maglev on its own guideway or a closed private line")
        for v, leg in r.get("legs", {}).items():
            if v not in via or set(leg) - {"straight"}:
                errors.append(f"{rid}: legs entry {v} must be one of the stops, with only straight: true")
        for v in r.get("station_names", {}):
            if v not in via:
                errors.append(f"{rid}: station_names entry {v} is not one of the stops")
        if r.get("color") and not HEX.match(str(r["color"])):
            errors.append(f"{rid}: color must be #RRGGBB")
        if "closed" in r and r["closed"] is not True:
            errors.append(f"{rid}: closed takes only true (a private line closed to the public)")
        errors += _structure_name_errors(rid, r)
        if "maglev" in r and (r["maglev"] not in (True, "open") or r.get("network") != "intercity_rail"):
            errors.append(f"{rid}: maglev: true (vacuum) or open (open-air) is for intercity railways only")
        speed = r.get("tech", {}).get("operating_speed_kmh")
        if speed is not None and not (isinstance(speed, int) and speed > 0):
            errors.append(f"{rid}: tech.operating_speed_kmh must be a positive whole number of km/h")
        # the rail tiers (M112, the owner's rule): 铁路 (conventional, under 400 km/h) – 高速铁路 (400) –
        # 磁悬浮 (open-air maglev, 500) – 真空磁悬浮 (600, no upper limit); heavy-haul lines follow the same
        # tiers with 重载 in the name, a little slower; a maglev's name says 磁悬浮, a vacuum one's 真空磁悬浮
        if r.get("conventional") and r.get("maglev"):
            errors.append(f"{rid}: conventional: true is for wheeled lines, not a maglev")
        zh = r.get("names", {}).get("zh", "")
        tier = "conventional" if r.get("conventional") else "vacuum" if r.get("maglev") is True or r.get("network") == "freight_rail" \
            else "maglev" if r.get("maglev") == "open" else "high_speed"
        floor, ceiling = RAIL_TIER_SPEEDS[tier]
        if r.get("network") == "intercity_rail" and speed is not None and not (floor <= speed < ceiling):
            errors.append(f"{rid}: a {tier.replace('_', '-')} line runs at {floor}" + (f" to {ceiling - 1}" if ceiling < 10**6 else " km/h or more"))
        passenger = r.get("network") == "intercity_rail"
        if tier == "vacuum" and "真空磁悬浮" not in zh or tier == "maglev" and ("磁悬浮" not in zh or "真空" in zh) \
                or tier == "high_speed" and "高速铁路" not in zh or tier == "conventional" and ("磁悬浮" in zh or "高速" in zh):
            errors.append(f"{rid}: the name {zh} does not match its tier ({tier}): 铁路 / 高速铁路 / 磁悬浮 / 真空磁悬浮")
        if not passenger and speed is not None and tier == "conventional" and not 40 <= speed < 200:
            errors.append(f"{rid}: a conventional heavy-haul line runs at 40 to 199 km/h")
        if r.get("network") == "freight_rail" and "重载" not in zh:
            errors.append(f"{rid}: a heavy-haul line has 重载 in its name")
    return errors


def _crossing_errors(world) -> list[str]:
    """Lines between two generated territories: their tunnel portals, names, operator and stops."""
    errors: list[str] = []
    territories = {g["territory"] for g in world.generators}
    for rid, r in [*world.routes.items(), *world.railways.items()]:
        if "crossing" not in r:
            continue
        portals = r["crossing"]
        if not (isinstance(portals, dict) and len(portals) == 2 and set(portals) <= territories
                and all(isinstance(p, list) and len(p) == 2 for p in portals.values())):
            errors.append(f"{rid}: crossing must give a portal [x, y] (design km) in each of two generated territories")
            continue
        for key in ("tunnel_names", "operator"):
            if not all(r.get(key, {}).get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"{rid}: a crossing line needs {key} (zh, en)")
        home = [next((t for t in portals if t == v or t in world.ancestors(world.places.get(v, {}).get("in", v))), None) for v in r["via"]]
        if None in home or sum(a != b for a, b in zip(home, home[1:])) != 1:
            errors.append(f"{rid}: via must run through one crossing territory, then the other")
    return errors


def _generator_errors(world) -> list[str]:
    """Every generator: its territory's operators, its layout, rivers, metro and streets."""
    errors: list[str] = []
    for gen in world.generators:
        ops = world.divisions.get(gen.get("territory", ""), {}).get("operators", {})
        if gen.get("territory") in world.features:  # an island no one state holds: each state runs its own lines
            if world.features[gen["territory"]].get("subtype") != "island":
                errors.append(f"generator: territory {gen['territory']} is a feature but not an island")
            ops = {k: {lang: "-" for lang in REQUIRED_LANGS} for k in OPERATOR_KINDS}
        for k in OPERATOR_KINDS:
            if not all(ops.get(k, {}).get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"{gen.get('territory')}: operators.{k} needs a name (zh, en): who runs the territory's {k} lines")
        layout = gen.get("layout", {})
        wards = {w for w in world.divisions if world.is_ward(w) and gen is world.region_of(w)}
        seeds = layout.get("wards", {})
        if lost := sorted(wards ^ set(seeds)):
            errors.append(f"generator {gen['_region']}: layout.wards and the region's wards differ: {', '.join(lost[:5])}")
        number = lambda v: isinstance(v, (int, float))  # noqa: E731
        if odd := [w for w, p in seeds.items() if not (isinstance(p, list) and p and (len(p) == 2 and all(map(number, p)) or all(
                isinstance(q, list) and len(q) == 2 and all(map(number, q)) for q in p)))]:
            errors.append(f"generator {gen['_region']}: a ward's seed is [x, y], or a list of such points: {', '.join(odd[:5])}")
        for sec, key in (("landcover", "treeline_bands"), ("relief", "snowline_bands")):
            bands = gen.get(sec, {}).get(key)
            if bands and [b[0] for b in bands] != sorted({b[0] for b in bands}):
                errors.append(f"generator {gen['_region']}: {sec}.{key} rises from south to north")
        if bad := [s for s in gen.get("states", []) if world.divisions.get(s, {}).get("subtype") not in STATE_UNITS]:
            errors.append(f"generator: states {', '.join(bad)} are not states or provinces drawn on the map")
        for c in world.region_units(gen):
            if c["id"] not in layout.get("cities", {}):
                errors.append(f"generator: {c['id']} has no anchor in layout.cities")
        for key in list(layout.get("cities", {})) + list(layout.get("districts", {})):
            if key not in world.divisions:
                errors.append(f"generator: unknown division {key}")
        for did in layout.get("islands", {}):
            if not world.is_leaf(did):
                errors.append(f"generator: islands of {did}: not a district or a state's city")
        for did, z in layout.get("zones", {}).items():
            if did not in world.divisions or not layout.get("anchored"):
                errors.append(f"generator: zone of {did}: not a division, or the layout is not anchored")
            elif isinstance(z, dict):
                if not _ring(z.get("path")) or set(z) - {"path", "exact", "whole"}:
                    errors.append(f"generator: zone of {did} must be {{path, exact, whole}} with a polygon [[x, y], …]")
            elif not _ring(z):
                errors.append(f"generator: zone of {did} must be a polygon [[x, y], …] (design km)")
        for did in layout.get("added_districts", []):
            if world.divisions.get(did, {}).get("subtype") != "borough":
                errors.append(f"generator: added district {did} is not a district")
        for did, at in layout.get("centres", {}).items():
            if not world.is_leaf(did):
                errors.append(f"generator: centre of {did}: not a district or a state's city")
            elif not (isinstance(at, list) and len(at) == 2 and all(isinstance(v, (int, float)) for v in at)):
                errors.append(f"generator: centre of {did} must be [x, y] (design km)")
        for did, toward in layout.get("coastal", {}).items():
            if not world.is_leaf(did):
                errors.append(f"generator: coastal {did} is not a district or a state's city")
            rivers = {nr["feature"] for nr in gen.get("hydrology", {}).get("named_rivers", [])}
            if toward is not None and toward not in rivers and not world.features.get(toward, {}).get("detect"):
                errors.append(f"generator: coastal {did}: {toward} is neither a named river nor a detected landform")
        if (sheds := gen.get("snow_sheds")) is not None and not isinstance((sheds or {}).get("above_m"), (int, float)):
            errors.append("generator: snow_sheds needs above_m (m): the ground height above which roads run under sheds")
        for r in gen.get("terrain", {}).get("ridges", []) + gen.get("terrain", {}).get("valleys", []):
            if r["feature"] not in world.features:
                errors.append(f"generator: unknown feature {r['feature']}")
        for nr in gen.get("hydrology", {}).get("named_rivers", []):
            if nr["through"] not in world.divisions:
                errors.append(f"generator: named river through unknown division {nr['through']}")
        errors += _metro_errors(world, gen) + _street_errors(world, gen)
    return errors


def _metro_errors(world, gen: dict) -> list[str]:
    errors: list[str] = []
    for system in gen.get("metro", {}).get("cities", []):
        city = system.get("city")
        if world.divisions.get(city, {}).get("subtype") != "locality":
            errors.append(f"generator: metro city {city} is not a city")
        for k, ln in enumerate(system.get("lines", []), 1):
            if world.divisions.get(ln.get("district"), {}).get("parent") != city:
                errors.append(f"generator: metro line {k} of {city}: district {ln.get('district')} is not in that city")
            if ln.get("axis") not in (0, 1):
                errors.append(f"generator: metro line {k} of {city}: axis must be 0 or 1")
            if "notes" in ln and not all(isinstance(ln["notes"], dict) and ln["notes"].get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"generator: metro line {k} of {city}: notes gives zh and en")
            # its text is its card's (generated_text): the text keys a line's card may carry
            if other := sorted(key for key in ln if key in TEXT_KEYS and key not in METRO_LINE_TEXT):
                errors.append(f"generator: metro line {k} of {city}: {', '.join(other)}: a metro line's record writes {', '.join(METRO_LINE_TEXT)} of its card's text")
            for end in ("from", "to"):
                if end in ln and ln[end] not in world.places:
                    errors.append(f"generator: metro line {k} of {city}: {end} {ln[end]} is not a place")
    return errors


def _street_errors(world, gen: dict) -> list[str]:
    errors: list[str] = []
    sp = gen.get("streets", {})
    if sp and not isinstance(sp.get("core_people_per_km2"), (int, float)):
        errors.append("generator: streets needs core_people_per_km2: residents per km² of a district's "
                      "core zone with local streets and buildings")
    for did, cfg in sp.get("districts", {}).items():
        if not world.is_leaf(did):
            errors.append(f"generator: streets district {did} is not a district or a state's city")
        want = cfg.get("detail_km2", 0)
        if want != "full" and (not isinstance(want, (int, float)) or want < 0):
            errors.append(f"generator: streets district {did}: detail_km2 must be km² >= 0 or full")
        if cfg.get("style", "mixed") not in STREET_STYLES:
            errors.append(f"generator: streets district {did}: style must be one of {', '.join(STREET_STYLES)}")
        for k, f in (cfg.get("mix") or {}).items():
            if k not in BUILDING_MIX_KEYS or not isinstance(f, (int, float)) or f < 0:
                errors.append(f"generator: streets district {did}: mix {k} must be one of "
                              f"{', '.join(BUILDING_MIX_KEYS)} with a factor >= 0")
    for nm in sp.get("named", []):
        if not world.is_leaf(nm.get("district", "")):
            errors.append(f"generator: named street {nm.get('names', {}).get('zh')}: {nm.get('district')} is not a district or a state's city")
    return errors


def _organization_errors(world) -> list[str]:
    """politics.yaml organizations: unions, business groups, religious bodies, media, NGOs and armed groups, each
    with its kind, the state or division it is based in, a card's worth of text and, where given, a flag, a leader, an hq
    building and the parties it stands with."""
    pol, errors, seen = world.politics, [], set()
    parties = {p["id"] for p in pol.get("parties", [])}
    for o in pol.get("organizations", []) or []:
        oid = o.get("id", "")
        if not re.fullmatch(r"org_[0-9a-hjkmnp-tv-z]{6}", oid) or oid in seen or oid in world.entities:
            errors.append(f"politics: organization {oid or '?'}: needs its own id (org_…)")
        seen.add(oid)
        if not all(o.get("names", {}).get(lang) for lang in REQUIRED_LANGS):
            errors.append(f"politics: {oid}: names need zh and en")
        if o.get("org_type") not in ORG_TYPES:
            errors.append(f"politics: {oid}: org_type is one of {', '.join(ORG_TYPES)}")
        if o.get("based") not in world.divisions:
            errors.append(f"politics: {oid}: based names the division it works in")
        if len((o.get("notes") or {}).get("zh", "")) < 200 or not (o.get("notes") or {}).get("en"):
            errors.append(f"politics: {oid}: notes need zh (at least 200 characters) and en")
        if (lead := o.get("head")) is not None and not (isinstance(lead, dict) and set(lead) <= {"title", "name"} and all(lead.get("title", {}).get(lang) for lang in REQUIRED_LANGS)
                                                        and (lead.get("name") is None or all(lead["name"].get(lang) for lang in REQUIRED_LANGS))):
            errors.append(f"politics: {oid}: head is a seat: a title (zh, en) and optionally a name (zh, en; drawn where none is written)")
        if "hq" in o and o["hq"] not in world.places:
            errors.append(f"politics: {oid}: hq is a place (its building)")
        if bad := [p for p in o.get("parties", []) if p not in parties]:
            errors.append(f"politics: {oid}: unknown parties {', '.join(bad)}")
        if "color" in o and not HEX.match(str(o["color"])):
            errors.append(f"politics: {oid}: color is #RRGGBB")
        if "flag" in o:  # M153: an organisation may fly a flag of its own, drawn as a city flag
            errors += [f"politics: {oid}: flag {e}" for e in flag_errors(o, drawn_ok=True)]
            if not all((o.get("flag_notes") or {}).get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"politics: {oid}: a flag needs flag_notes in zh and en")
    from . import companies
    return errors + companies.errors(world, pol.get("organizations", []) or [])


def _politics_errors(world) -> list[str]:
    """world/politics.yaml: every legislature in a territory with a known system, every party with a flag,
    a place on the spectrum, targets only where there is a legislature and a card's worth of text."""
    pol = world.politics
    errors: list[str] = []
    legs = pol.get("legislatures", {})
    for tid, leg in legs.items():
        if world.divisions.get(tid, {}).get("subtype") not in ("dependency", "country") or tid not in world._parents:
            errors.append(f"politics: legislature {tid} is not a territory or a state with cities on the map")
        if leg.get("system") not in POLITICS_SYSTEMS:
            errors.append(f"politics: {tid}: system must be one of {', '.join(POLITICS_SYSTEMS)}")
        court = leg.get("court", {})
        elected = leg.get("executive") == "elected"
        upper = leg.get("upper")
        offices = (("governor", leg.get("governor")), ("minority", leg.get("minority"))) if elected else \
            (*((("governor", leg.get("governor")), ("governor_name", leg.get("governor_name"))) if "governor" in leg or "governor_name" in leg else ()),
             ("premier", leg.get("premier")))
        for k, v in (("names", leg.get("names")), *offices, ("speaker", leg.get("speaker")), ("mayor", leg.get("mayor")),
                     ("court names", court.get("names")), ("court title", court.get("title")),
                     *((("notes", leg["notes"]),) if "notes" in leg else ()),
                     *((("upper names", upper.get("names")), ("upper speaker", upper.get("speaker"))) if upper else ())):
            if not all((v or {}).get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"politics: {tid}: {k} needs zh and en")
        if leg.get("executive", "appointed") not in ("appointed", "elected"):
            errors.append(f"politics: {tid}: executive is appointed (a premier from the parliament) or elected (a governor by the voters)")
        if not all(isinstance(leg.get(k), list) and len(leg[k]) == 2 and all(isinstance(x, (int, float)) for x in leg[k])
                   for k in ("council_seats", "council_range")):
            errors.append(f"politics: {tid}: its city councils need council_seats [a, b] and council_range [least, most]")
        errors += [f"politics: {tid}: {e}" for e in chamber_errors(leg)]
        if upper and not (isinstance(upper.get("seats"), int) and upper["seats"] > 0 and elected):
            errors.append(f"politics: {tid}: an upper chamber has a number of seats, under an elected executive")
        known = {m.get("id") for m in pol.get("ministries", [])}
        for mid, names in leg.get("ministries", {}).items():
            if mid not in known or not all(names.get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"politics: {tid}: ministry {mid} renames a known ministry, in zh and en")
        for k, v in [*((k, leg[k]) for k in ("deputy", "deputy_mayor") if k in leg), *(("deputy_speakers", v) for v in leg.get("deputy_speakers", []))]:
            if not all(v.get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"politics: {tid}: {k} needs zh and en")
        if not all((a.get(k) or {}).get(lang) for a in leg.get("agencies", []) for k in ("names", "title") for lang in REQUIRED_LANGS):
            errors.append(f"politics: {tid}: each agency has names and its head's title, in zh and en")
        if "law" in court and not all(court["law"].get(lang) for lang in REQUIRED_LANGS):
            errors.append(f"politics: {tid}: court law needs zh and en")
        if not (isinstance(court.get("judges"), int) and 6 <= court["judges"] <= 12):
            errors.append(f"politics: {tid}: the court has 6 to 12 judges, the chief justice among them")
        if sum(court.get("tongues", {}).values()) >= court.get("judges", 0):
            errors.append(f"politics: {tid}: court tongues name fewer judges than the court has, besides the chief justice")
        for cid, c in leg.get("councils", {}).items():
            if world.divisions.get(cid, {}).get("parent") != tid:
                errors.append(f"politics: {tid}: council {cid} is not a city of the territory")
            if "lead" in c and c["lead"] not in {p.get("id") for p in pol.get("parties", [])}:
                errors.append(f"politics: {cid}: lead {c['lead']} is not a party")
            if c.get("type", "council") not in pol.get("council_types", {}):
                errors.append(f"politics: {cid}: council type {c.get('type')} is not in council_types")
            for k in ("names", "mayor", "deputy_mayor", "speaker", "notes"):
                if k in c and not all(c[k].get(lang) for lang in REQUIRED_LANGS):
                    errors.append(f"politics: {cid}: {k} needs zh and en")
            if "constituencies" in c:
                inside = sorted(d for ds in c["constituencies"].values() for d in ds)
                if leg.get("system") != "pr_regional" or inside != sorted(d for d, v in world.divisions.items() if v.get("parent") == cid):
                    errors.append(f"politics: {cid}: constituencies are for pr_regional and take in each of the city's districts once")
    for nid, ac in pol.get("appointed_councils", {}).items():
        if nid not in world.states or nid in legs or nid not in world._parents:
            errors.append(f"politics: appointed_councils {nid}: a state with cities on the map and no elected parliament")
        for k in ("names", "mayor", *(("notes",) if "notes" in ac else ())):
            if not all((ac.get(k) or {}).get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"politics: appointed_councils {nid}: {k} needs zh and en")
        if set(ac) - {"names", "mayor", "notes"}:
            errors.append(f"politics: appointed_councils {nid}: names, mayor (the title) and notes only")
    party_ids = {p["id"] for p in pol.get("parties", [])}
    for key, c in pol.get("councils", {}).items():
        if key not in world.divisions or key in legs or any(a in legs for a in world.ancestors(key)):
            errors.append(f"politics: councils {key}: a state or province without a modelled election")
        text = ("names", "mayor", "notes", "basis") if c.get("appointed") else ("names", "mayor", "speaker", "notes")
        for k in text:
            if k in c or k != "basis":
                if not all((c.get(k) or {}).get(lang) for lang in REQUIRED_LANGS):
                    errors.append(f"politics: councils {key}: {k} needs zh and en")
        if c.get("appointed"):
            if set(c) - {"appointed", "names", "mayor", "basis", "notes"}:
                errors.append(f"politics: councils {key}: an appointed body has names, mayor, basis and notes only")
            continue
        for where, sh in [(key, c.get("shares")), *((d, v.get("shares")) for d, v in (c.get("local") or {}).items())]:
            if not sh or set(sh) - party_ids or any(not isinstance(v, (int, float)) or v <= 0 for v in sh.values()):
                errors.append(f"politics: councils {key}: shares at {where} name known parties with positive numbers")
        for d, v in (c.get("local") or {}).items():
            if key not in world.ancestors(d):
                errors.append(f"politics: councils {key}: local {d} is not inside it")
            if set(v.get("government", [])) - set(v.get("shares") or {}):
                errors.append(f"politics: councils {key}: local {d} government outside its shares")
        if set(c.get("government", [])) - set(c.get("shares") or {}):
            errors.append(f"politics: councils {key}: government outside its shares")
        if "seats" in c and not (len(c["seats"]) == 4 and c["seats"][2] <= c["seats"][3]):
            errors.append(f"politics: councils {key}: seats is [at 100,000, per doubling, least, most]")
    mins = pol.get("ministries", [])
    if not mins or len({m.get("id") for m in mins}) != len(mins):
        errors.append("politics: ministries lists each ministry once, with an id")
    for m in mins:
        if not all(m.get("names", {}).get(lang) for lang in REQUIRED_LANGS):
            errors.append(f"politics: ministry {m.get('id')}: names need zh and en")
        if set(m.get("lean", {})) - set(PARTY_AXES) or not 0 <= m.get("nonpartisan", 0) < 1:
            errors.append(f"politics: ministry {m.get('id')}: lean is on {', '.join(PARTY_AXES)}; nonpartisan odds below 1")
    for k, ct in pol.get("council_types", {}).items():
        if not all(ct.get(f, {}).get(lang) for f in ("names", "speaker") for lang in REQUIRED_LANGS):
            errors.append(f"politics: council type {k}: names and speaker need zh and en")
    ids = set()
    for p in pol.get("parties", []):
        pid = p.get("id", "?")
        if not ID_PATTERN.match(pid) or not pid.startswith("pty_") or pid in world.entities or pid in ids:
            errors.append(f"politics: {pid}: a party id is pty_ and unique among all ids")
        ids.add(pid)
        for k in ("names", "short_names", "family", "youth_wing", "slogan", "notes", "history", "flag_notes"):
            if not all(p.get(k, {}).get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"politics: {pid}: {k} needs zh and en")
        lead = p.get("leader")
        if not (isinstance(lead, dict) and set(lead) <= {"name", "title"} and both(lead.get("name")) and ("title" not in lead or both(lead["title"]))):
            errors.append(f"politics: {pid}: leader is a seat: name (zh, en) and, where the party has its own word for it, title (zh, en)")
        if not HEX.match(str(p.get("color", ""))):
            errors.append(f"politics: {pid}: color must be #RRGGBB")
        errors += [f"politics: {pid}: flag {e}" for e in flag_errors(p, drawn_ok=True)]
        if not (isinstance(p.get("spectrum"), (int, float)) and -3 <= p["spectrum"] <= 3):
            errors.append(f"politics: {pid}: spectrum is a number from -3 (left) to 3 (right)")
        if not (isinstance(p.get("members"), int) and p["members"] > 0):
            errors.append(f"politics: {pid}: members must be a whole number")
        if p.get("party_type") not in PARTY_TYPES:
            errors.append(f"politics: {pid}: party_type is one of {', '.join(PARTY_TYPES)}")
        if "office_titles" in p and not (p["office_titles"] and all(both(t) for t in p["office_titles"])):
            errors.append(f"politics: {pid}: office_titles lists the leadership's titles, each in zh and en")
        if "second_office" in p and not both(p["second_office"]):
            errors.append(f"politics: {pid}: second_office is the title of the party's second office, in zh and en")
        if old := [k for k in ("seated", "based", "home") if k in p]:
            errors.append(f"politics: {pid}: {old[0]} is no longer written: a party that stands in no election names its state as `state` (M313)")
        if (based := p.get("state")) is not None:
            # a party that stands in no election names its state; it is seated if a group of that state's fixed
            # chamber names it (party_seated), and that decides which standings it may have
            if "targets" in p or based not in world.states:
                errors.append(f"politics: {pid}: state names the state of a party that stands in no election (one with targets has none: its home follows from them)")
            elif world.party_seated(p):
                if p.get("standing", "lead") not in PARTY_STANDINGS:
                    errors.append(f"politics: {pid}: standing is one of {', '.join(PARTY_STANDINGS)}")
            elif p.get("standing") not in UNSEATED_STANDINGS:
                errors.append(f"politics: {pid}: a party with no seat (no group of its state's chamber names it) has a standing of {', '.join(UNSEATED_STANDINGS)}")
            if not world.party_seated(p) and p.get("standing") == "illegal" and ("hq_in" not in p or based in [p["hq_in"], *world.ancestors(p["hq_in"])]):
                errors.append(f"politics: {pid}: an illegal party works from exile, so its hq_in is a city outside {based}")
        elif "standing" in p or not p.get("targets") or set(p["targets"]) - set(legs):
            errors.append(f"politics: {pid}: targets name only territories with a legislature; its standing follows from the result")
        for k in ("legal_status", "reunification", "secession"):
            if k in p and not all(p[k].get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"politics: {pid}: {k} needs zh and en")
        if bad := [x for x in p.get("backers", []) if x not in world.entities]:
            errors.append(f"politics: {pid}: unknown backers {', '.join(bad)}")
        if "hq_in" in p and world.divisions.get(p["hq_in"], {}).get("subtype") not in ("locality", "borough"):
            errors.append(f"politics: {pid}: hq_in is a city or district (the city its head office is in)")
        if len(p.get("policies", [])) < 3 or not all(all(x.get(lang) for lang in REQUIRED_LANGS) for x in p.get("policies", [])):
            errors.append(f"politics: {pid}: at least three policies, each in zh and en")
        # M116: every party's card at least 800 characters (the fixed-chamber states' parties once had 450)
        least = 800
        if len(p.get("notes", {}).get("zh", "")) < least:
            errors.append(f"politics: {pid}: notes.zh needs at least {least} characters: its lines, record, symbols, voters and culture")
        tags = p.get("ideology", [])
        if not (len(tags) >= 2 and all(all(x.get(lang) for lang in REQUIRED_LANGS) for x in tags)):
            errors.append(f"politics: {pid}: ideology is two or more tags, each in zh and en")
        axes = p.get("axes", {})
        if set(axes) != set(PARTY_AXES) or not all(isinstance(v, (int, float)) and 0 <= v <= 10 for v in axes.values()):
            errors.append(f"politics: {pid}: axes gives {', '.join(PARTY_AXES)}, each from 0 to 10")
        factions = p.get("factions", [])
        if not (len(factions) >= 2 and all(all(f.get(k, {}).get(lang) for k in ("names", "notes") for lang in REQUIRED_LANGS) for f in factions)):
            errors.append(f"politics: {pid}: two or more factions, each with names and notes in zh and en")
        if len(p.get("organisation", {})) < 3:
            errors.append(f"politics: {pid}: organisation names at least three of {', '.join(PARTY_ORGANISATION)}")
        for k, v in p.get("organisation", {}).items():
            if k not in PARTY_ORGANISATION or not all(v.get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"politics: {pid}: organisation {k} is one of {', '.join(PARTY_ORGANISATION)}, in zh and en")
    for p in pol.get("parties", []):
        if bad := [a for a in p.get("allies", []) if a not in ids]:
            errors.append(f"politics: {p.get('id')}: unknown allies {', '.join(bad)}")
    seated = {p.get("id"): p.get("state") for p in pol.get("parties", [])}
    for did, d in world.divisions.items():
        fl = d.get("nation", {}).get("legislature", {})
        for g in [*fl.get("groups", []), *(g for c in fl.get("chambers", []) for g in c.get("groups", []))]:
            if "party" in g and seated.get(g["party"]) != did:
                errors.append(f"politics: {did}: legislature group {g['names'].get('en')} names {g['party']}, which is not a party of that state (its `state`)")
    return errors
