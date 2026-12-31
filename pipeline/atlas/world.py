"""Loading and validating the world source files under world/."""
from __future__ import annotations

import copy
import hashlib
import re
from pathlib import Path

import numpy as np
import yaml

from . import figures, filing, languages, placeforms, schema

ROOT = Path(__file__).resolve().parents[2]
WORLD_DIR = ROOT / "world"

ID_PATTERN = re.compile(schema.ids()["source"])  # the grammar of an id: schema/card.json `ids`
B32 = "0123456789abcdefghjkmnpqrstvwxyz"  # the alphabet of an id's six characters
# The lists of allowed values below that a card carries come from the cards' definition (schema/enums.json, M313):
# one list, which the site's types and tables of names are generated from too.
# Name languages: Chinese and English are required, the conlangs optional.
NAME_LANGS = schema.values("name_lang")
REQUIRED_LANGS, CONLANGS = NAME_LANGS[:2], NAME_LANGS[2:]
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


def zone_of(lon: float, lat: float) -> str:
    """The 10° zone a point lies in: row letter from the south, column from 180°W."""
    return f"{chr(65 + int((lat + 90) // 10))}{int((lon + 180) // 10) + 1:02d}"


def zone_digits(zone: str) -> str:
    """A zone's four-digit form: K04 → 1104."""
    return f"{ord(zone[0]) - 64:02d}{zone[1:]}"
# Units a region can lay out as its top level with their cities as its last (states:): a state of its own, or a
# first-level unit of a state (a province, an autonomous region, a colony: subtype dependency, its kind in title).
STATE_UNITS = ("country", "dependency")
# How a first-level unit stands towards its state's government, and its residents' citizenship (M149).
STANCES = schema.values("stance")
# Organisations other than parties (politics.yaml organizations:, M149): what kind each is.
ORG_TYPES = schema.values("org_type")  # company: M300, world/companies/
CITIZENSHIP = schema.values("citizenship")
# What a state may mark not applicable (na:), giving the reason: a government in exile has no people of its own.
NA_FIELDS = schema.values("na_field")
# What a state may claim without controlling it (uncontrolled:); its card marks them so.
UNCONTROLLED_FIELDS = schema.values("uncontrolled")



# Landmark footprint templates (see pipeline/atlas/buildings.py): city buildings, then facilities (transport,
# mines, the variant layouts, detention, checkpoints, racetracks and clinics).
MILITARY_VARIANTS = {  # military and space facility layouts and the kinds each draws (first is the default)
    "airbase": ("fighter", "heavy", "uav", "school"), "radar": ("dome", "array", "domes"), "antenna": ("small", "large"),
    "sam": (), "range": ("air", "armor", "cold"), "plant": ("depot", "assembly", "propellant", "tunnel", "hangar", "engine"),
    "test_stand": (), "silo": (), "bunker": (), "launch_track": (), "camp": ("barracks", "hq", "hospital", "training"), "heliport": (),
}
SITE_VARIANTS = {**MILITARY_VARIANTS, "estate": ("villa", "compound", "bunker"), "vineyard": ("red", "white"),
                 "fab": ("logic", "memory", "packaging", "mask"), "works": ("plates", "winery", "recycling", "tissue", "brewery", "garage"),
                 "zoo": ("primates", "felids", "ungulates", "marine_mammals", "polar", "birds", "reptiles", "amphibians",
                         "freshwater", "marine", "insects", "arachnids", "cephalopods", "coral"),
                 "triangle": ("hollow", "mountain"), "retail": ("supermarket", "mall", "fuel"), "apartments": (),
                 "lido": (), "breeze": (), "square": ("round", "square"), "fashion": ("studio", "fitting", "show"), "chip": (),
                 "brewhouse": ("pilsner", "wheat", "ipa", "stout", "abbey", "sour"), "orchard": ("durian",), "spine": (), "camera": (),
                 "armoury": (), "shooting": (), "chair": (), "dronetower": (), "refugee": ()}
FACILITY_LAYOUTS = ("airport", "port", "harbour", "offshore_port", "spaceport", "mine", *SITE_VARIANTS, "detention", "checkpoint", "racetrack", "clinic")
SITE_LAYOUTS = ("complex", "hall", "courtyard", "slab", "lshape", "block", "campus", "ring", "stadium", "tower", "dome", "park", "plaza", "market",
                *FACILITY_LAYOUTS)
RUNWAY_LAYOUTS = ("airport", "spaceport", "airbase", "launch_track", "racetrack")  # roads and railways go round these
COASTAL_LAYOUTS = ("port", "harbour")  # sites centred on the shore
HARBOUR_TERMINALS = ("container", "bulk", "oil", "roro")
RAIL_NETWORKS = ("intercity_rail", "freight_rail")
# operating speed of each rail tier, km/h: [floor, ceiling)
RAIL_TIER_SPEEDS = {"conventional": (80, 400), "high_speed": (400, 500), "maglev": (500, 10**6), "vacuum": (600, 10**6)}
# Road networks and the class of road each builds (generated feeders and access roads are municipal roads).
NETWORK_CLASS = {k: row["class"] for k, row in schema.names("network").items() if k.endswith(("_expressway", "_highway", "_road"))}
# Road networks whose cards list the districts they pass through (segments) and need a 400-character intro.
SEGMENTED_NETWORKS = ("national_expressway", "territorial_expressway", "territorial_highway")
# Lines whose cards carry a construction background, and who runs them (operators in the territory record).
BACKGROUND_NETWORKS = (*SEGMENTED_NETWORKS, *RAIL_NETWORKS)
OPERATOR_KIND = dict(zip(BACKGROUND_NETWORKS, ("expressway", "expressway", "highway", "rail", "rail")))
OPERATOR_KINDS = tuple(dict.fromkeys(OPERATOR_KIND.values()))
# Card text, traits and flags: no region build reads them, so they stay out of a region's cache key and
# build.py takes them from the sources after the regions are merged.
TEXT_KEYS = ("notes", "background", "motto", "military", "traits", "wonder", "records", "flag", "flag_notes", "climate_notes", "nation", "bloc",
             "symbols", "unit_type", "road_system", "serves", "facts", "religion")
# A territory's or city's emblems (symbols:), and a territory's basic facts (facts:).
LOCAL_SYMBOLS = schema.values("local_symbol")
LOCAL_FACTS = ("calling_code", "time_zone", "driving")
# A wonder on a line is one of its built structures (named in the build); elsewhere it is the entity itself.
WONDER_STRUCTURES = schema.values("structure_kind")
# A nation's armed and security forces are proper names (CIA: military and security forces); each lists its
# service branches from these generic types, which the card localises (src/components/Nation.tsx).
FORCE_BRANCHES = schema.values("force_branch")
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
NATION_KEYS = ("ideology", "government", "head", "power", "bloc", "bloc_role", "recognition", "executive", "legislature", "judiciary", "military", "wars",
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


# libyaml's loader reads the sources about nine times faster than the Python one and gives the same result
FastLoader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def load_yaml(text):
    """A YAML text or open file, read as yaml.safe_load would."""
    return yaml.load(text, Loader=FastLoader)  # noqa: S506 (a safe loader)


def _load(path: Path):
    with open(path, encoding="utf-8") as f:
        return load_yaml(f) or {}


def both(v) -> bool:
    """A text given in both required languages (zh and en)."""
    return isinstance(v, dict) and all(v.get(lang) for lang in REQUIRED_LANGS)


def _polyline(pts) -> bool:
    return isinstance(pts, list) and len(pts) >= 2 and all(isinstance(p, list) and len(p) == 2 for p in pts)


def _ring(path) -> bool:
    return isinstance(path, list) and len(path) >= 3 and all(isinstance(p, list) and len(p) == 2 for p in path)


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


# Names of real places a street of the fictional world must not carry (a national animal written "马达加斯加狐猴").
REAL_PLACE_WORDS = re.compile(r"马达加斯加|Madagascar|非洲|Africa|印度|India|阿拉伯|Arab")


class ValidationError(Exception):
    pass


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


class _TextDates(FastLoader):
    """A person card's 1968-03-14 stays the text it was written as (the card check reads it), even when no such day is."""


_TextDates.yaml_implicit_resolvers = {k: [(tag, rx) for tag, rx in v if tag != "tag:yaml.org,2002:timestamp"]
                                      for k, v in FastLoader.yaml_implicit_resolvers.items()}


# The tables of World, besides the cards' records, that a region's build may read: each whole in the region's key
# (region_sources). The people's name pools, the economy, politics and climate are not among them: they come after.
REGION_TABLES = ("engineering", "street_names", "languages")
METRO_LINE_TEXT = ("notes", "records")  # what a generated metro line's record in its generator may say of its card
# the tables of World that hold the cards' source records by id (all of them also in World.entities)
ENTITY_TABLES = ("countries", "blocs", "internationals", "divisions", "features", "routes", "railways", "places", "states")


def _without_line_text(gen: dict) -> dict:
    """A generator without the text of its metro lines (World.without_text)."""
    if not (gen.get("metro") or {}).get("cities"):
        return gen
    cities = [{**c, "lines": [{k: v for k, v in ln.items() if k not in TEXT_KEYS} for ln in c.get("lines") or []]} for c in gen["metro"]["cities"]]
    return {**gen, "metro": {**gen["metro"], "cities": cities}}


class World:
    def __init__(self, root: Path = WORLD_DIR):
        self.root = root
        self._street_naming: dict | None = None  # set on the text-less view (without_text): each region's, worked out from the whole world
        self.planet = _load(root / "planet.yaml")["planet"]
        self.entities: dict[str, dict] = {}
        self.countries = self._collect(root / "registry", "countries")
        self.blocs = self._collect(root / "registry", "blocs")
        # party internationals (M196): alliances of parties across states, listed with the blocs
        self.internationals = self._collect(root / "registry", "internationals")
        self.divisions = self._collect(root / "divisions", "divisions")
        self.features = self._collect(root / "features", "features")
        self.routes = self._collect(root / "transport", "routes")
        self.railways = self._collect(root / "transport", "railways")
        # Building types (name: subtype and site); a place takes one with `type:`, and a file's `groups:` lay members out on slots.
        self.building_types: dict = _load(root / "registry" / "building_types.yaml").get("building_types") or {}
        # the buildings each state and each of its first-level units must have (verify.py, M149)
        fac = root / "registry" / "facilities.yaml"
        self.facilities: dict = (_load(fac).get("facilities") or {}) if fac.exists() else {}
        self.places = self._collect(root / "places", "places", lambda doc: placeforms.expand_file(doc, self.building_types))
        # A region's features live in world/features/<generator file name>-*.yaml.
        # Each generator is merged over the settings every territory shares (world/generator/_defaults.yaml).
        defaults = _load(root / "generator" / "_defaults.yaml")
        self.generators = [{**_merge(defaults, _load(p)), "_region": p.stem}
                           for p in sorted((root / "generator").glob("*.yaml")) if not p.stem.startswith("_")]
        self.engineering: dict = _load(root / "transport" / "engineering.yaml")
        # the two name tables the map is made with (M316: loaded here, so that they are tables of the world like any
        # other: in a region's key because it is given them, and seen by the recorder of what the map stage reads):
        # the stems and suffixes of street names, and what each language calls a station, a line, a street
        self.street_names: dict = _load(root / "names" / "streets.yaml")
        self.languages: dict = languages.table()
        self.economy: dict = _load(root / "economy.yaml")
        self.climate: dict = _load(root / "climate.yaml")
        self.politics: dict = _load(root / "politics.yaml")
        # every person's permanent id and name (M203): the drawn officeholders by their draw keys, the written ones by name
        reg = root / "people" / "registry.yaml"
        self.people: list[dict] = (_load(reg).get("people") or []) if reg.exists() else []
        # person cards (M204) and armed forces (M229: services, commands, districts, fleets …), in numbered files by
        # state (M316: atlas/filing.py) and read in the order of their ids: no file name decides an order
        self.file_stems: dict[str, str] = filing.read_stems(root)
        self.filed: dict[str, dict[Path, dict]] = filing.read(root, _TextDates)
        self.person_cards: list[dict] = filing.records("person", self.filed["person"])
        self.forces: list[dict] = filing.records("force", self.filed["force"])
        # each state's rules for titles and honours
        hon = root / "people" / "honours.yaml"
        self.honours: dict = (_load(hon).get("states") or {}) if hon.exists() else {}
        # each state's orders and decorations (M221), one file per state
        self.orders: list[dict] = [o for p in sorted((root / "people" / "orders").glob("*.yaml"))
                                   for o in (_load(p) or {}).get("orders") or []]
        self.structure_errors = self._merge_companies(root / "companies") + self._merge_structure(root / "party-structure")
        self.flag_record_errors = self._merge_flag_records(root / "registry" / "flags")
        # every state: the countries of the registry and the states drawn on the map (subtype country)
        self.states = {i: e for i, e in self.entities.items() if e.get("subtype") == "country"}
        # the states and provinces regions lay out with their cities as the last level (whose cities have no districts)
        self._state_units = set(self.states) | {s for g in self.generators for s in g.get("states", [])}
        self._parents = {d.get("parent") for d in self.divisions.values()}
        # M238: a state's city split into districts (wards) is still the last level the layout draws: places, streets,
        # elections and climate stay the city's; its wards are drawn on top, after the city
        self._ward_cities = {d["parent"] for d in self.divisions.values()
                             if d["subtype"] == "borough" and self.divisions.get(d.get("parent", ""), {}).get("parent") in self._state_units}
        self._region_of = {did: gen for gen in self.generators for did in self.region_members(gen)}

    def without_text(self) -> "World":
        """This world as the map stage may read it (M316, atlas/mapstage.py): no card carries a text key, and no
        generated line its text. The map is built from this view, in the regions' processes and after them, so it
        cannot read what is not in its key; text reaches the cards in the cards stage, from the whole world. The one
        thing the regions take from card text, how each nation names its streets, is worked out here first (it is
        an input of the region's key: region_sources)."""
        w = copy.copy(self)
        w._street_naming = {g["_region"]: self.street_naming(g) for g in self.generators}
        w.entities = {i: {k: v for k, v in e.items() if k not in TEXT_KEYS} for i, e in self.entities.items()}
        for attr in ENTITY_TABLES:
            setattr(w, attr, {i: w.entities[i] for i in getattr(self, attr)})
        w.generators = [_without_line_text(g) for g in self.generators]
        w._region_of = {did: gen for gen in w.generators for did in w.region_members(gen)}
        return w

    def generated_text(self) -> dict[str, dict]:
        """The text of the cards a region generates from a record of its generator: a metro line's (M316). The line
        is drawn from world/generator/<region>.yaml `metro.cities[].lines[]`, which is its source record: the text
        keys written there are its card's (id: common.metro_line_id), copied in the cards stage like any card's, so a
        refresh carries them and they take tokens and `records`. {line id: {text key: value}}."""
        from .common import metro_line_id  # noqa: PLC0415
        return {metro_line_id(system["city"], k): {key: ln[key] for key in METRO_LINE_TEXT if key in ln}
                for gen in self.generators for system in (gen.get("metro") or {}).get("cities") or []
                for k, ln in enumerate(system.get("lines") or [], 1)}

    def _collect(self, folder: Path, key: str, expand=None) -> dict[str, dict]:
        """Every entity under `key` in the folder's files; `expand` turns a file into its entities instead."""
        out: dict[str, dict] = {}
        for path in sorted(folder.glob("*.yaml")):
            try:
                items = expand(_load(path)) if expand else _load(path).get(key, [])
            except ValueError as e:
                raise ValidationError(f"{path.name}: {e}") from None
            for item in items:
                if item["id"] in self.entities:
                    raise ValidationError(f"duplicate id {item['id']} in {path.name}")
                item["_source"] = str(path.relative_to(self.root.parent)).replace("\\", "/")
                out[item["id"]] = item
                self.entities[item["id"]] = item
        return out

    def region_features(self, spec: dict) -> list[dict]:
        return [f for f in self.features.values() if Path(f["_source"]).stem.startswith(spec["_region"] + "-")]

    def children(self, parent_id: str) -> list[dict]:
        return [d for d in self.divisions.values() if d.get("parent") == parent_id]

    def ancestors(self, entity_id: str) -> list[str]:
        chain, cur = [], self.entities[entity_id].get("parent")
        while cur:
            chain.append(cur)
            cur = self.entities[cur].get("parent")
        return chain

    def is_leaf(self, did: str) -> bool:
        """A city or district with nothing under it: a territory's district, or a state's city."""
        if did in self._ward_cities:
            return True
        if self.is_ward(did):
            return False
        return self.divisions.get(did, {}).get("subtype") in ("locality", "borough") and did not in self._parents

    def is_ward(self, did: str) -> bool:
        """A district of a state's city (M238): drawn over its city's land, the last level of no layout."""
        d = self.divisions.get(did, {})
        return d.get("subtype") == "borough" and d.get("parent") in self._ward_cities

    def region_units(self, spec: dict) -> list[dict]:
        """A region's top divisions as its generator lays them out: the states drawn in it (states:), in that
        order, or else its territory's cities in code order."""
        if "states" in spec:  # states, or first-level units of states (provinces), or both
            return [self.divisions[s] for s in spec["states"] if s in self.divisions]
        return sorted(self.children(spec["territory"]), key=lambda d: d["codes"]["admin"])

    def region_root(self, spec: dict) -> dict:
        """What a region is laid out as: its territory (a division), or for a land no one state holds, the
        island itself (a natural feature named in territory:, M149)."""
        return self.entities[spec["territory"]]

    def island_rooted(self, spec: dict) -> bool:
        return spec["territory"] in self.features

    def off_map_states(self) -> dict[str, dict]:
        """The states that are not drawn on the map: those written in world/registry/countries.yaml, the registry of
        them (M315: that file is the one home of the fact; the build writes `off_map: true` on their cards for the
        site, and nothing else decides it, by id or otherwise). Only their territories are on the map, and each
        territory is a state-level body of its own."""
        return self.countries

    def off_map(self, sid: str | None) -> bool:
        """Whether a state is one of them."""
        return sid in self.countries

    def region_members(self, spec: dict) -> set[str]:
        """A region's territory, its top divisions and everything under them, and the states whose provinces
        (first-level units) are among its top divisions."""
        units = self.region_units(spec)
        states = [u["parent"] for u in units if u["subtype"] == "dependency" and self.divisions.get(u.get("parent", ""), {}).get("subtype") == "country"
                  and u["parent"] != spec["territory"] and "states" in spec]
        inside, todo = set(states), [spec["territory"], *(d["id"] for d in units)]
        while todo:
            if (cur := todo.pop()) not in inside:
                inside.add(cur)
                todo += [d["id"] for d in self.children(cur)]
        return inside

    def region_of(self, did: str) -> dict | None:
        """The generator of the region a division is drawn in."""
        return self._region_of.get(did)

    def region_sources(self, spec: dict) -> dict:
        """Every source a region's build reads: its generator, the divisions, places, features and lines
        in or reaching its territory, engineering standards and name lists. Unchanged sources, unchanged region."""
        tid = spec["territory"]
        inside = self.region_members(spec)
        places = {pid for pid, p in self.places.items() if p["in"] in inside}
        lines = {r["id"] for r in [*self.routes.values(), *self.railways.values()]
                 if tid in r.get("crossing", {}) or any(v in inside or v in places for v in r["via"])}
        named = str(spec)
        features = {f["id"] for f in self.region_features(spec)} | {fid for fid in self.features if fid in named}
        ids = inside | set(self.ancestors(tid)) | places | lines | features
        entities = {i: {k: v for k, v in self.entities[i].items() if k not in TEXT_KEYS} for i in sorted(ids)}
        # of the cards' records, those in or reaching the region; every other table a region may read, whole
        # (REGION_TABLES: a region's process is held to them and to the cards' tables, mapstage.region_worker)
        out = {"spec": spec, "entities": entities, **{t: getattr(self, t) for t in REGION_TABLES}}
        if naming := self.street_naming(spec):  # nation card data the street names are drawn from (not in `entities`)
            out["street_naming"] = naming
        return out

    def street_naming(self, spec: dict) -> dict:
        """How each nation of a region with several names its streets (streets.nation_naming in its generator):
        its class's theme weights, the people its streets may be named after (its past leaders, its head where the
        class honours the living, and figures with the class's titles drawn from its name pool), its national symbols,
        and the one ally an avenue of its capital may be named after: a mutual ally neither side counts as a rival."""
        if self._street_naming is not None:  # the text-less view: read from the whole world when the view was made
            return self._street_naming[spec["_region"]]
        nn = (spec.get("streets") or {}).get("nation_naming")
        if not nn:
            return {}
        pools, local = self.politics.get("names", {}), self.politics.get("local_names", {})
        bare = lambda s: re.sub(r"（[^）]*）|\([^)]*\)", "", s).strip()  # noqa: E731
        out = {}
        for nid in sorted(m for m in self.region_members(spec) if self.divisions.get(m, {}).get("subtype") == "country"):
            if nid not in nn["nations"]:
                continue
            n, cls = self.divisions[nid], nn["classes"][nn["nations"][nid]]
            nat = n.get("nation") or {}
            people = [{"zh": bare(p["name"]["zh"]), "en": bare(p["name"]["en"])} for p in nat.get("predecessors") or []]
            if cls.get("head") and nat.get("head", {}).get("name"):
                people.append({"zh": bare(nat["head"]["name"]["zh"]), "en": bare(nat["head"]["name"]["en"])})
            # whose names its streets bear and in which language its place-like stems are: the nation's own record
            # says (`street_names`, M315; traits.errors requires it of every nation named here)
            says = n["street_names"]
            lang = says["people"]
            pool = (local.get(nid) or {}).get(lang) or pools.get(lang)
            rng = np.random.default_rng(int(hashlib.sha1(f"streets:{nid}".encode()).hexdigest()[:8], 16))
            titles = cls.get("titles") or []
            for k in range(cls.get("figures", 0) if titles and pool else 0):
                zh_t, en_t = (x.strip() for x in titles[k % len(titles)].split("|"))
                for _ in range(50):
                    g, f = pool["given"][int(rng.integers(len(pool["given"])))], pool["family"][int(rng.integers(len(pool["family"])))]
                    gz, fz, ge, fe = (g[0], f[0], g[1], f[1]) if lang == "zh" else (g[1], f[1], g[0], f[0])
                    p = {"zh": zh_t.format(g=gz, f=fz), "en": en_t.format(g=ge, f=fe)}
                    if p["zh"] not in {q["zh"] for q in people}:
                        people.append(p)
                        break
            symbols = [{"zh": bare(s["zh"]), "en": " ".join(x[:1].upper() + x[1:] for x in bare(s["en"]).split())}
                       for k in ("flower", "tree", "bird", "animal") if isinstance(s := (nat.get("symbols") or {}).get(k), dict)
                       and 1 < len(bare(s["zh"])) <= 6 and not REAL_PLACE_WORDS.search(s["zh"] + " " + s["en"])]
            ally = None
            for a in nat.get("allies") or []:
                o = (self.divisions.get(a) or {}).get("nation") or {}
                if nid in (o.get("allies") or []) and nid not in (o.get("rivals") or []) and a not in (nat.get("rivals") or []) \
                        and a in nn["nations"] and self.divisions[a].get("short_names"):
                    ally = {k: self.divisions[a]["short_names"][k] for k in ("zh", "en")}
                    break
            # plain family names (拉科托街): the name pool's, without a given name, so no living person is meant
            surnames = [{"zh": f[0], "en": f[1]} if lang == "zh" else {"zh": f[1], "en": f[0]} for f in (pool or {}).get("family", [])
                        if not REAL_PLACE_WORDS.search(f[0] + f[1])] if cls["weights"].get("surnames") else []
            # place-like stems in the nation's language (world/names/streets.yaml: <language>_words)
            native = f"{says['words'].removeprefix('art-x-')}_words" if "words" in says else None
            out[nid] = {"weights": cls["weights"], "people": people, "symbols": symbols, "surnames": surnames, "ally": ally,
                        "capital": n.get("capital"), "native": native}
        return out

    @staticmethod
    def _flag_errors(d: dict, drawn_ok: bool = False) -> list[str]:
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

    def _local_errors(self, d: dict) -> list[str]:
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

    def _code_errors(self, d: dict) -> list[str]:
        """A state's or territory's codes (docs/codes.md): a state that is not on the map (`off_map`) its ISO 3166-1
        code, every other one a three-letter code, a numeric code from its zone and serial, and the calling code and
        domain that follow from them (or none, — or 无)."""
        codes = d.get("codes", {})
        if self.off_map(d["id"]):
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

    def _nation_errors(self, d: dict) -> list[str]:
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
        if n.get("bloc") is not None and n["bloc"] not in self.blocs:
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
            if not (both(f.get("names")) and f.get("branches") and set(f["branches"]) <= set(FORCE_BRANCHES)):
                out.append(f"nation: each military force has names (zh, en) and branches from {', '.join(FORCE_BRANCHES)}")
        for w in n.get("wars", []):
            if not (both(w.get("names")) and both(w.get("role")) and w.get("status") in ("active", "ceasefire", "frozen", "dispute", "ended")):
                out.append("nation: each war has names, the nation's role (zh, en) and a status: active, ceasefire, frozen, dispute or ended")
        for rel in ("allies", "rivals", "backers"):
            if bad := [x for x in n.get(rel, []) if x not in self.entities]:
                out.append(f"nation: unknown {rel} {', '.join(bad)}")
        none = lambda b: both(b.get("none")) and len(b) == 1
        out += [f"nation: {e}" for e in chamber_errors(n.get("legislature", {}))]
        elected = d["id"] in self.politics.get("legislatures", {})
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
        pools = self.politics.get("names", {}) | self.politics.get("local_names", {}).get(d["id"], {})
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

    def _state_errors(self, d: dict) -> list[str]:
        """What every state gives, the same for one off the map, one drawn on it and a government in exile: its
        card block, colour, flag, capital, codes (ISO 3166-1 for a state off the map, the World Geographic Code for
        the rest), people, land and traits,
        and its climate in words where the map draws none of its cities; what it marks not applicable (na:)
        it leaves out."""
        out = self._nation_errors(d)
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
        if ("capital" in d) == ("capital_name" in d) or ("capital_name" in d) != self.off_map(d["id"]):
            out.append("a state names its capital: capital (a city on the map) or, where the state is off the map (world/registry/countries.yaml), capital_name (zh, en)")
        elif "capital" in d and self.divisions.get(d["capital"] if isinstance(d["capital"], str) else "", {}).get("subtype") != "locality":
            out.append("capital is a city on the map (the names of a capital off the map go in capital_name)")
        elif "capital_name" in d and not both(d["capital_name"]):
            out.append("capital_name gives the names (zh, en) of a capital that is not on the map")
        out += self._code_errors(d)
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
            out += self._trait_errors(d.get("traits", {}))
            if missing := [k for k in ("industries", "heritage", "age") if k not in d.get("traits", {})]:
                out.append(f"traits need {', '.join(missing)}")
            if d["id"] not in self.economy.get("base_gdp_per_capita", {}):
                out.append("a state needs its base_gdp_per_capita in world/economy.yaml")
        mapped = d["id"] in self.divisions and d["id"] in self._parents
        if "climate" not in skip and not mapped and not both(d.get("climate_notes")):
            out.append("a state with no cities on the map describes its climate (climate_notes, zh and en)")
        if "elections" in skip and d["id"] in self.politics.get("legislatures", {}):
            out.append("elections are marked not applicable (na:), and world/politics.yaml holds them")
        return out

    def _trait_errors(self, traits: dict) -> list[str]:
        """A division's or country's traits name known industries, heritage, age and ethnicity."""
        econ, out = self.economy, []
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

    def _bloc_errors(self) -> list[str]:
        out = []
        for bid, b in self.blocs.items():
            if len(b.get("notes", {}).get("zh", "")) < 500 or not b.get("notes", {}).get("en"):
                out.append(f"{bid}: a bloc's card (notes) needs zh of at least 500 characters, and en")
            if not HEX.match(str(b.get("color", ""))):
                out.append(f"{bid}: color must be #RRGGBB")
            members = [did for did, d in self.divisions.items() if d.get("nation", {}).get("bloc") == bid]
            if b.get("leader_nation") not in members:
                out.append(f"{bid}: leader_nation must be one of its member nations")
            if not all(isinstance(b.get(k), dict) and all(b[k].get(lang) for lang in REQUIRED_LANGS) for k in ("short_names", "motto", "doctrine")):
                out.append(f"{bid}: short_names, motto and doctrine need zh and en")
            # M278: a union as close as a state gives a state's card block (nation:) and its capital, and is shown as one
            if "nation" in b:
                out += [f"{bid}: {e}" for e in self._nation_errors(b)]
                if self.divisions.get(b.get("capital"), {}).get("subtype") != "locality":
                    out.append(f"{bid}: a union's capital is a city on the map")
                for key, keys in (("institutions", {"names", "seat", "notes"}), ("treaties", {"names", "year", "notes"}), ("opt_outs", {"state", "names", "notes"})):
                    for x in b.get(key, []):
                        if set(x) - keys or not both(x.get("names")) or not both(x.get("notes", x.get("names"))):
                            out.append(f"{bid}: each of its {key} gives names and may give notes (zh, en), and {', '.join(sorted(keys - {'names', 'notes'}))}")
                        if key != "institutions" and not all(x.get(k) for k in keys - {"names", "notes"}):
                            out.append(f"{bid}: each of its {key} gives {', '.join(sorted(keys - {'names', 'notes'}))}")
                        for ref in (x[k] for k in ("seat", "state") if k in x):
                            if ref not in self.entities:
                                out.append(f"{bid}: {key}: {ref} does not exist")
            # an alliance flies a flag of its own, drawn in src/lib/nationFlags.tsx
            if b.get("flag") not in NATION_FLAGS:
                out.append(f"{bid}: a bloc's flag is one of the drawings in src/lib/nationFlags.tsx")
            if not all((b.get("flag_notes") or {}).get(lang) for lang in REQUIRED_LANGS):
                out.append(f"{bid}: a flag needs flag_notes (zh, en): what its colours and charges stand for")
        return out

    def _merge_companies(self, folder: Path) -> list[str]:
        """world/companies/*.yaml (M300): the companies, kept apart from politics.yaml and added to its organisations
        here as org_type company, so that all an organisation has applies to them (atlas/companies.py)."""
        out, seen = [], {o.get("id") for o in self.politics.get("organizations", []) or []}
        for path in sorted(folder.glob("*.yaml")) if folder.exists() else []:
            for c in (_load(path) or {}).get("companies", []) or []:
                if c.get("org_type", "company") != "company":
                    out.append(f"{path.name}: {c.get('id')}: a company's org_type is company (or left out)")
                if c.get("id") in seen:
                    out.append(f"{path.name}: {c.get('id')} is already an organisation")
                    continue
                seen.add(c.get("id"))
                self.politics.setdefault("organizations", []).append({**c, "org_type": "company"})
        return out

    PARTY_STRUCTURE_KEYS = ("organs", "departments")
    ORG_STRUCTURE_KEYS = ("organs", "officers", "units", "profile", "founded")

    def _merge_structure(self, folder: Path) -> list[str]:
        """world/party-structure/*.yaml (M198): each party's own organs and departments and each organisation's
        organs, officers, units and figures, kept apart from politics.yaml and merged into it here, by id."""
        out, seen = [], {}
        parties = {p["id"]: p for p in self.politics.get("parties", [])}
        orgs = {o["id"]: o for o in self.politics.get("organizations", []) or []}
        for path in sorted(folder.glob("*.yaml")) if folder.exists() else []:
            doc = _load(path) or {}
            for kind, table, keys in (("parties", parties, self.PARTY_STRUCTURE_KEYS), ("organizations", orgs, self.ORG_STRUCTURE_KEYS)):
                for item in doc.get(kind, []) or []:
                    iid = item.get("id")
                    if iid not in table:
                        out.append(f"{path.name}: {iid} is not one of the {kind} in politics.yaml")
                        continue
                    if iid in seen:
                        out.append(f"{path.name}: {iid} is also in {seen[iid]}")
                    seen[iid] = path.name
                    if bad := [k for k in item if k not in ("id", *keys)]:
                        out.append(f"{path.name}: {iid}: unknown keys {', '.join(bad)}")
                    table[iid].update({k: v for k, v in item.items() if k in keys})
        for pid, p in parties.items():
            for o in p.get("organs", []) or []:
                if not all(o.get("names", {}).get(lang) for lang in REQUIRED_LANGS) or o.get("key") is None or "size" not in o:
                    out.append(f"party-structure: {pid}: an organ needs key, names (zh, en) and size")
            for d in p.get("departments", []) or []:
                if not all(d.get("names", {}).get(lang) for lang in REQUIRED_LANGS) or not all(d.get("title", {}).get(lang) for lang in REQUIRED_LANGS):
                    out.append(f"party-structure: {pid}: a department needs names and its head's title (zh, en)")
        return out

    def _merge_flag_records(self, folder: Path) -> list[str]:
        """world/registry/flags/*.yaml (M201): each flag's design record carries the flag itself (flag:) and its notes
        (notes: -> flag_notes); they replace what the division's or party's own entry gives. The rest of the record
        (era, pattern, inherits, elements) is for pipeline/atlas/flagcheck.py."""
        out, seen = [], {}
        owners = dict(self.divisions)
        owners.update({p["id"]: p for p in self.politics.get("parties", [])})
        owners.update({o["id"]: o for o in self.politics.get("organizations", []) or []})
        for path in sorted(folder.glob("*.yaml")) if folder.exists() else []:
            for r in (_load(path) or {}).get("flags", []) or []:
                rid = r.get("id")
                if rid not in owners:
                    out.append(f"flags/{path.name}: {rid} is not a division, party or organisation")
                    continue
                if rid in seen:
                    out.append(f"flags/{path.name}: {rid} is also in {seen[rid]}")
                seen[rid] = path.name
                if "flag" in r:
                    owners[rid]["flag"] = r["flag"]
                if "notes" in r:
                    owners[rid]["flag_notes"] = r["notes"]
        return out

    def _international_errors(self) -> list[str]:
        """world/registry/internationals.yaml (M196): each international's card, colour, seat and members; a party or
        organisation belongs to at most one, and the parties of China's territories and of California only observe."""
        out, seen = [], {}
        parties = {p["id"]: p for p in self.politics.get("parties", [])}
        orgs = {o["id"] for o in self.politics.get("organizations", []) or []}
        for iid, i in self.internationals.items():
            if len((i.get("notes") or {}).get("zh", "")) < 500 or not (i.get("notes") or {}).get("en"):
                out.append(f"{iid}: an international's card (notes) needs zh of at least 500 characters, and en")
            if not HEX.match(str(i.get("color", ""))):
                out.append(f"{iid}: color must be #RRGGBB")
            if i.get("hq_in") not in self.divisions:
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
                    if self.off_map(sov := self.divisions.get(home, {}).get("parent")):
                        out.append(f"{iid}: {mid} is a party of a territory of {self.states[sov]['names']['en']}, a state that is not on the map; it may only observe")
            if not any(m.get("status") == "member" for m in i.get("membership", [])):
                out.append(f"{iid}: needs full members")
        return out

    def records_by_kind(self) -> tuple:
        """Every source record that becomes a card, by the kind of card: ((kind, {id: record}), …)."""
        import yaml as _yaml  # noqa: PLC0415
        conflicts = (_yaml.safe_load((self.root / "conflicts.yaml").read_text(encoding="utf-8")) or {}).get("conflicts") or []
        by_id = lambda records: {str(r.get("id", "?")): r for r in records if isinstance(r, dict)}  # noqa: E731
        return (("division", {**self.divisions, **self.countries}), ("natural", self.features), ("route", {**self.routes, **self.railways}),
                ("place", self.places), ("bloc", {**self.blocs, **self.internationals}),
                ("party", by_id(self.politics.get("parties", []) or [])), ("organization", by_id(self.politics.get("organizations", []) or [])),
                ("force", by_id(self.forces)), ("person", by_id(self.person_cards)), ("order", by_id(self.orders)), ("conflict", by_id(conflicts)))

    def _source_key_errors(self) -> list[str]:
        """M313: every source record is as its kind's definition says, to its full depth (schema/kinds/<kind>.json:
        the card's fields as a record writes them and the kind's inputs, or the record's own shape `source`), and a
        state's plate styles are as their shape says. One line per kind, path and fault, with how many records and
        the first of them. No text of a record is printed."""
        import yaml as _yaml  # noqa: PLC0415
        groups = self.records_by_kind()
        found: dict[str, list[str]] = {}
        for kind, records in groups:
            for rid, r in records.items():
                for e in schema.source_errors(kind, r, "\0"):
                    found.setdefault(f"{kind} record{e[1:]}", []).append(rid)
        plates = (_yaml.safe_load((self.root / "registry" / "plates.yaml").read_text(encoding="utf-8")) or {}).get("states") or {}
        for sid, st in (plates.items() if isinstance(plates, dict) else []):
            for what, style, shape in ((["style"], (st or {}).get("style"), "PlateStyle"),
                                       *((["styles", k], v, "PlateStylePart") for k, v in ((st or {}).get("styles") or {}).items()),
                                       *((["series", str(i)], x.get("style"), "PlateStylePart") for i, x in enumerate((st or {}).get("series") or []))):
                if style is not None:
                    for e in schema.value_errors(style, shape, "\0"):
                        found.setdefault(f"plates.yaml {what[0]}{e[1:]}", []).append(sid)
        return [f"{msg}: {len(ids)} record{'s' if len(ids) > 1 else ''} (first: {ids[0]})" for msg, ids in sorted(found.items())]

    def party_seated(self, p: dict) -> bool:
        """Whether a party that stands in no election (it names its `state`) holds a group of that state's fixed
        chamber: said once, by the chamber's groups naming it."""
        fl = ((self.divisions.get(p.get("state") or "") or {}).get("nation") or {}).get("legislature") or {}
        groups = [*fl.get("groups", []), *(g for c in fl.get("chambers", []) for g in c.get("groups", []))]
        return any(g.get("party") == p.get("id") for g in groups)

    def validate(self) -> list[str]:
        from . import codecheck, military, traits  # noqa: PLC0415  (they read the world; nothing here reads them back)
        return (schema.definition_errors() + traits.definition_errors() + codecheck.errors(self) + traits.errors(self) + self._source_key_errors() + filing.errors(self) + military.source_errors(self) + figures.source_errors(self) + self.structure_errors + self.flag_record_errors + self._international_errors() + self._bloc_errors() + self._state_and_entity_errors() + self._division_errors() + self._route_errors()
                + self._line_errors() + self._feature_errors() + self._place_errors() + self._railway_errors()
                + self._crossing_errors() + self._generator_errors() + self._politics_errors() + self._organization_errors())

    def _state_and_entity_errors(self) -> list[str]:
        """Every state's card and ISO code; every entity's id, names, status and wonder."""
        errors: list[str] = []
        for sid, s in self.states.items():
            errors += [f"{sid}: {e}" for e in self._state_errors(s)]
        for eid, e in self.entities.items():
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
                elif "structure" in w and (w["structure"] not in WONDER_STRUCTURES or eid not in {**self.routes, **self.railways}):
                    errors.append(f"{eid}: wonder.structure is one of {', '.join(WONDER_STRUCTURES)} and only on a line")
        return errors

    def _division_code_errors(self, d: dict, parent: dict, seen: dict[str, str]) -> list[str]:
        """A division's codes (docs/codes.md): a state or territory its own (checked with the state), every
        division below one its parent's code and a two-digit serial, a city also a city code; codes unique."""
        did, codes = d["id"], d.get("codes", {})
        out = []
        if d["subtype"] == "dependency" and "alpha3" in codes:  # a territory: the same codes as a state
            out += self._code_errors(d)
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
                while top.get("parent") in self.divisions and "alpha3" not in top.get("codes", {}):
                    top = self.divisions[top["parent"]]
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

    def _division_errors(self) -> list[str]:
        """Every division's level and parent, admin code, flag, colour, children's totals and traits."""
        errors: list[str] = []
        codes: dict[str, str] = {}
        for did, d in self.divisions.items():
            if d["subtype"] not in DIVISION_SUBTYPES:
                errors.append(f"{did}: unknown subtype {d['subtype']}")
                continue
            if d["subtype"] != "country" and {"symbols", "facts", "religion"} & set(d):
                errors += [f"{did}: {e}" for e in self._local_errors(d)]
            if d["subtype"] == "country":
                parent = {"codes": {}}
            else:
                parent = self.entities.get(d.get("parent", ""))
                want = PARENT_SUBTYPES[d["subtype"]]
                if parent is None or parent.get("subtype") not in want:
                    errors.append(f"{did}: parent {d.get('parent')} is not a {' or '.join(want)}")
                    continue
            errors += [f"{did}: {e}" for e in self._division_code_errors(d, parent, codes)]
            if d.get("route_shield", "crest") not in ROUTE_SHIELDS:
                errors.append(f"{did}: route_shield must be one of {', '.join(ROUTE_SHIELDS)}")
            if d["subtype"] == "dependency" and did in self._state_units:  # a province laid out as a unit, like a city
                if not HEX.match(str(d.get("color", ""))):
                    errors.append(f"{did}: a province drawn as a unit needs a colour (#RRGGBB)")
                errors += [f"{did}: flag {e}" for e in (self._flag_errors(d) if isinstance(d.get("flag"), dict) else
                                                         [] if d.get("flag") in FLAGS else ["a province's flag is a city-style flag or one of " + ", ".join(FLAGS)])]
                if self.divisions.get(d.get("capital", ""), {}).get("parent") != did:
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
                errors += [f"{did}: flag {e}" for e in self._flag_errors(d)]
            if d["subtype"] in ("dependency", "locality") and not all(d.get("flag_notes", {}).get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"{did}: a flag needs flag_notes (zh, en): what its colours and charges stand for")
            kids = self.children(did)
            if kids and d.get("area_km2"):
                total = sum(k.get("area_km2", 0) for k in kids)
                if abs(total - d["area_km2"]) > 0.5:
                    errors.append(f"{did}: children area {total} != {d['area_km2']}")
            if kids and d.get("population"):
                total = sum(k.get("population", 0) for k in kids)
                if abs(total - d["population"]) > 100:
                    errors.append(f"{did}: children population {total} != {d['population']}")
            if d["subtype"] != "country":
                errors += [f"{did}: {e}" for e in self._trait_errors(d.get("traits", {}))]
            if d["subtype"] in ("locality", "borough"):
                merged = {**parent.get("traits", {}), **d.get("traits", {})} if d["subtype"] == "borough" else d.get("traits", {})
                if missing := [k for k in ("industries", "heritage", "age") if k not in merged]:
                    errors.append(f"{did}: traits need {', '.join(missing)} (here or in the city)")
        return errors

    @staticmethod
    def _structure_name_errors(rid: str, r: dict) -> list[str]:
        return [f"{rid}: structure_names gives the longest bridge or tunnel its names (zh, en)"
                for kind, names in r.get("structure_names", {}).items()
                if kind not in STRUCTURE_KINDS or not all(names.get(lang) for lang in REQUIRED_LANGS)]

    def _route_errors(self) -> list[str]:
        """Every road's stops, number, options, given line, network and class."""
        errors: list[str] = []
        refs: dict[str, str] = {}
        for rid, r in self.routes.items():
            for v in r.get("via", []):
                if v not in self.divisions and not self.places.get(v, {}).get("site"):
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
            errors += self._structure_name_errors(rid, r)
            if r.get("network") not in self.engineering.get("standards", {}):
                errors.append(f"{rid}: no engineering standard for network {r.get('network')} (world/transport/engineering.yaml)")
            if r.get("network") in NETWORK_CLASS and r.get("class") != NETWORK_CLASS[r["network"]]:
                errors.append(f"{rid}: a {r['network']} road has class {NETWORK_CLASS[r['network']]}")
            if str(r.get("network", "")).startswith("territorial_") and not r.get("shield"):
                errors.append(f"{rid}: a territorial route needs a shield symbol (shield: <glyph>, see src/lib/shields.ts)")
            if r.get("shield") is not None and r["shield"] not in schema.values("glyph"):
                errors.append(f"{rid}: shield {r['shield']!r} is not a symbol the site draws (schema/enums.json glyph, src/lib/glyphs.ts)")
        return errors

    def _line_errors(self) -> list[str]:
        """What roads and railways share: undersea crossings and construction backgrounds."""
        errors: list[str] = []
        for rid, r in [*self.routes.items(), *self.railways.items()]:
            straight = r.get("line") or r.get("straight") or any(leg.get("straight") for leg in r.get("legs", {}).values())
            if "undersea" in r and (r["undersea"] is not True or not straight):
                errors.append(f"{rid}: undersea takes only true, on a line drawn as given or a straight leg: its water crossings are tunnels under the seabed")
            if r.get("network") in BACKGROUND_NETWORKS and not all(r.get("background", {}).get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"{rid}: an expressway, territorial highway or railway needs a background (zh, en): why and how it was built")
        return errors

    def _feature_errors(self) -> list[str]:
        """Every natural feature's subtype, an archipelago's islands and a detected landform's kind and spot."""
        errors: list[str] = []
        for fid, f in self.features.items():
            if f["subtype"] not in FEATURE_SUBTYPES:
                errors.append(f"{fid}: subtype must be one of {', '.join(FEATURE_SUBTYPES)}")
            if f["subtype"] == "archipelago" and not all(self.features.get(i, {}).get("subtype") == "island"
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

    def _place_errors(self) -> list[str]:
        """Every building type; every place's district, position, labels, military facts and site."""
        errors: list[str] = []
        for name, t in self.building_types.items():
            size = t.get("size_m") if isinstance(t, dict) else None
            if not isinstance(t, dict) or set(t) - {"subtype", *placeforms.TYPE_SITE_KEYS} or not t.get("subtype") \
                    or t.get("layout") not in SITE_LAYOUTS or t.get("rural", True) is not True \
                    or not (isinstance(size, list) and len(size) == 2 and all(isinstance(v, (int, float)) and v > 0 for v in size)) \
                    or "variant" in t and t["variant"] not in SITE_VARIANTS.get(t.get("layout"), ()):
                errors.append(f"building type {name}: gives subtype, layout, size_m [along, across] and, where they apply, variant and rural: true")
            elif name != placeforms.type_name(t):
                errors.append(f"building type {name}: its name follows its parameters ({placeforms.type_name(t)}); a new size is a new type")
        group_file: dict[str, str] = {}
        for pid, p in self.places.items():
            if "group" in p and group_file.setdefault(p["group"], p["_source"]) != p["_source"]:
                errors.append(f"{pid}: group {p['group']} is also in {group_file[p['group']]}")
        for pid, p in self.places.items():
            if p.get("in") not in self.divisions:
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
                if not self.is_leaf(p.get("in", "")):
                    errors.append(f"{pid}: a place with a site must be 'in' a district, or a city with no districts")
                if site.get("layout") == "harbour":
                    terms = site.get("terminals")
                    if not (isinstance(terms, list) and len(terms) >= 2 and all(t in HARBOUR_TERMINALS for t in terms)):
                        errors.append(f"{pid}: harbour terminals must list 2 or more of {', '.join(HARBOUR_TERMINALS)} (one per mole, along the quay)")
                if site.get("layout") == "offshore_port" and "bridge_to" in site:
                    to = self.places.get(site["bridge_to"], {})
                    if to.get("in") != p.get("in") or to.get("site", {}).get("layout") not in COASTAL_LAYOUTS:
                        errors.append(f"{pid}: bridge_to must name a port or harbour in the same district")
        return errors

    def _railway_errors(self) -> list[str]:
        """Every railway's network, stops, given line, colour, options, speed and name, by its tier."""
        errors: list[str] = []
        for rid, r in self.railways.items():
            if r.get("network") not in RAIL_NETWORKS:
                errors.append(f"{rid}: railway network must be one of {', '.join(RAIL_NETWORKS)}")
            via = r.get("via", [])
            if len(via) < 2:
                errors.append(f"{rid}: a railway needs at least two stops in via")
            for v in via:
                if self.divisions.get(v, {}).get("subtype") not in ("locality", "borough") and not self.places.get(v, {}).get("site"):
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
            errors += self._structure_name_errors(rid, r)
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

    def _crossing_errors(self) -> list[str]:
        """Lines between two generated territories: their tunnel portals, names, operator and stops."""
        errors: list[str] = []
        territories = {g["territory"] for g in self.generators}
        for rid, r in [*self.routes.items(), *self.railways.items()]:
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
            home = [next((t for t in portals if t == v or t in self.ancestors(self.places.get(v, {}).get("in", v))), None) for v in r["via"]]
            if None in home or sum(a != b for a, b in zip(home, home[1:])) != 1:
                errors.append(f"{rid}: via must run through one crossing territory, then the other")
        return errors

    def _generator_errors(self) -> list[str]:
        """Every generator: its territory's operators, its layout, rivers, metro and streets."""
        errors: list[str] = []
        for gen in self.generators:
            ops = self.divisions.get(gen.get("territory", ""), {}).get("operators", {})
            if gen.get("territory") in self.features:  # an island no one state holds: each state runs its own lines
                if self.features[gen["territory"]].get("subtype") != "island":
                    errors.append(f"generator: territory {gen['territory']} is a feature but not an island")
                ops = {k: {lang: "-" for lang in REQUIRED_LANGS} for k in OPERATOR_KINDS}
            for k in OPERATOR_KINDS:
                if not all(ops.get(k, {}).get(lang) for lang in REQUIRED_LANGS):
                    errors.append(f"{gen.get('territory')}: operators.{k} needs a name (zh, en): who runs the territory's {k} lines")
            layout = gen.get("layout", {})
            wards = {w for w in self.divisions if self.is_ward(w) and gen is self.region_of(w)}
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
            if bad := [s for s in gen.get("states", []) if self.divisions.get(s, {}).get("subtype") not in STATE_UNITS]:
                errors.append(f"generator: states {', '.join(bad)} are not states or provinces drawn on the map")
            for c in self.region_units(gen):
                if c["id"] not in layout.get("cities", {}):
                    errors.append(f"generator: {c['id']} has no anchor in layout.cities")
            for key in list(layout.get("cities", {})) + list(layout.get("districts", {})):
                if key not in self.divisions:
                    errors.append(f"generator: unknown division {key}")
            for did in layout.get("islands", {}):
                if not self.is_leaf(did):
                    errors.append(f"generator: islands of {did}: not a district or a state's city")
            for did, z in layout.get("zones", {}).items():
                if did not in self.divisions or not layout.get("anchored"):
                    errors.append(f"generator: zone of {did}: not a division, or the layout is not anchored")
                elif isinstance(z, dict):
                    if not _ring(z.get("path")) or set(z) - {"path", "exact", "whole"}:
                        errors.append(f"generator: zone of {did} must be {{path, exact, whole}} with a polygon [[x, y], …]")
                elif not _ring(z):
                    errors.append(f"generator: zone of {did} must be a polygon [[x, y], …] (design km)")
            for did in layout.get("added_districts", []):
                if self.divisions.get(did, {}).get("subtype") != "borough":
                    errors.append(f"generator: added district {did} is not a district")
            for did, at in layout.get("centres", {}).items():
                if not self.is_leaf(did):
                    errors.append(f"generator: centre of {did}: not a district or a state's city")
                elif not (isinstance(at, list) and len(at) == 2 and all(isinstance(v, (int, float)) for v in at)):
                    errors.append(f"generator: centre of {did} must be [x, y] (design km)")
            for did, toward in layout.get("coastal", {}).items():
                if not self.is_leaf(did):
                    errors.append(f"generator: coastal {did} is not a district or a state's city")
                rivers = {nr["feature"] for nr in gen.get("hydrology", {}).get("named_rivers", [])}
                if toward is not None and toward not in rivers and not self.features.get(toward, {}).get("detect"):
                    errors.append(f"generator: coastal {did}: {toward} is neither a named river nor a detected landform")
            if (sheds := gen.get("snow_sheds")) is not None and not isinstance((sheds or {}).get("above_m"), (int, float)):
                errors.append("generator: snow_sheds needs above_m (m): the ground height above which roads run under sheds")
            for r in gen.get("terrain", {}).get("ridges", []) + gen.get("terrain", {}).get("valleys", []):
                if r["feature"] not in self.features:
                    errors.append(f"generator: unknown feature {r['feature']}")
            for nr in gen.get("hydrology", {}).get("named_rivers", []):
                if nr["through"] not in self.divisions:
                    errors.append(f"generator: named river through unknown division {nr['through']}")
            errors += self._metro_errors(gen) + self._street_errors(gen)
        return errors

    def _metro_errors(self, gen: dict) -> list[str]:
        errors: list[str] = []
        for system in gen.get("metro", {}).get("cities", []):
            city = system.get("city")
            if self.divisions.get(city, {}).get("subtype") != "locality":
                errors.append(f"generator: metro city {city} is not a city")
            for k, ln in enumerate(system.get("lines", []), 1):
                if self.divisions.get(ln.get("district"), {}).get("parent") != city:
                    errors.append(f"generator: metro line {k} of {city}: district {ln.get('district')} is not in that city")
                if ln.get("axis") not in (0, 1):
                    errors.append(f"generator: metro line {k} of {city}: axis must be 0 or 1")
                if "notes" in ln and not all(isinstance(ln["notes"], dict) and ln["notes"].get(lang) for lang in REQUIRED_LANGS):
                    errors.append(f"generator: metro line {k} of {city}: notes gives zh and en")
                # its text is its card's (generated_text): the text keys a line's card may carry
                if other := sorted(key for key in ln if key in TEXT_KEYS and key not in METRO_LINE_TEXT):
                    errors.append(f"generator: metro line {k} of {city}: {', '.join(other)}: a metro line's record writes {', '.join(METRO_LINE_TEXT)} of its card's text")
                for end in ("from", "to"):
                    if end in ln and ln[end] not in self.places:
                        errors.append(f"generator: metro line {k} of {city}: {end} {ln[end]} is not a place")
        return errors

    def _street_errors(self, gen: dict) -> list[str]:
        errors: list[str] = []
        sp = gen.get("streets", {})
        if sp and not isinstance(sp.get("core_people_per_km2"), (int, float)):
            errors.append("generator: streets needs core_people_per_km2: residents per km² of a district's "
                          "core zone with local streets and buildings")
        for did, cfg in sp.get("districts", {}).items():
            if not self.is_leaf(did):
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
            if not self.is_leaf(nm.get("district", "")):
                errors.append(f"generator: named street {nm.get('names', {}).get('zh')}: {nm.get('district')} is not a district or a state's city")
        return errors

    def _organization_errors(self) -> list[str]:
        """politics.yaml organizations: unions, business groups, religious bodies, media, NGOs and armed groups, each
        with its kind, the state or division it is based in, a card's worth of text and, where given, a flag, a leader, an hq
        building and the parties it stands with."""
        pol, errors, seen = self.politics, [], set()
        parties = {p["id"] for p in pol.get("parties", [])}
        for o in pol.get("organizations", []) or []:
            oid = o.get("id", "")
            if not re.fullmatch(r"org_[0-9a-hjkmnp-tv-z]{6}", oid) or oid in seen or oid in self.entities:
                errors.append(f"politics: organization {oid or '?'}: needs its own id (org_…)")
            seen.add(oid)
            if not all(o.get("names", {}).get(lang) for lang in REQUIRED_LANGS):
                errors.append(f"politics: {oid}: names need zh and en")
            if o.get("org_type") not in ORG_TYPES:
                errors.append(f"politics: {oid}: org_type is one of {', '.join(ORG_TYPES)}")
            if o.get("based") not in self.divisions:
                errors.append(f"politics: {oid}: based names the division it works in")
            if len((o.get("notes") or {}).get("zh", "")) < 200 or not (o.get("notes") or {}).get("en"):
                errors.append(f"politics: {oid}: notes need zh (at least 200 characters) and en")
            if (lead := o.get("head")) is not None and not (isinstance(lead, dict) and set(lead) <= {"title", "name"} and all(lead.get("title", {}).get(lang) for lang in REQUIRED_LANGS)
                                                            and (lead.get("name") is None or all(lead["name"].get(lang) for lang in REQUIRED_LANGS))):
                errors.append(f"politics: {oid}: head is a seat: a title (zh, en) and optionally a name (zh, en; drawn where none is written)")
            if "hq" in o and o["hq"] not in self.places:
                errors.append(f"politics: {oid}: hq is a place (its building)")
            if bad := [p for p in o.get("parties", []) if p not in parties]:
                errors.append(f"politics: {oid}: unknown parties {', '.join(bad)}")
            if "color" in o and not HEX.match(str(o["color"])):
                errors.append(f"politics: {oid}: color is #RRGGBB")
            if "flag" in o:  # M153: an organisation may fly a flag of its own, drawn as a city flag
                errors += [f"politics: {oid}: flag {e}" for e in self._flag_errors(o, drawn_ok=True)]
                if not all((o.get("flag_notes") or {}).get(lang) for lang in REQUIRED_LANGS):
                    errors.append(f"politics: {oid}: a flag needs flag_notes in zh and en")
        from . import companies
        return errors + companies.errors(self, pol.get("organizations", []) or [])

    def _politics_errors(self) -> list[str]:
        """world/politics.yaml: every legislature in a territory with a known system, every party with a flag,
        a place on the spectrum, targets only where there is a legislature and a card's worth of text."""
        pol = self.politics
        errors: list[str] = []
        legs = pol.get("legislatures", {})
        for tid, leg in legs.items():
            if self.divisions.get(tid, {}).get("subtype") not in ("dependency", "country") or tid not in self._parents:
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
                if self.divisions.get(cid, {}).get("parent") != tid:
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
                    if leg.get("system") != "pr_regional" or inside != sorted(d for d, v in self.divisions.items() if v.get("parent") == cid):
                        errors.append(f"politics: {cid}: constituencies are for pr_regional and take in each of the city's districts once")
        for nid, ac in pol.get("appointed_councils", {}).items():
            if nid not in self.states or nid in legs or nid not in self._parents:
                errors.append(f"politics: appointed_councils {nid}: a state with cities on the map and no elected parliament")
            for k in ("names", "mayor", *(("notes",) if "notes" in ac else ())):
                if not all((ac.get(k) or {}).get(lang) for lang in REQUIRED_LANGS):
                    errors.append(f"politics: appointed_councils {nid}: {k} needs zh and en")
            if set(ac) - {"names", "mayor", "notes"}:
                errors.append(f"politics: appointed_councils {nid}: names, mayor (the title) and notes only")
        party_ids = {p["id"] for p in pol.get("parties", [])}
        for key, c in pol.get("councils", {}).items():
            if key not in self.divisions or key in legs or any(a in legs for a in self.ancestors(key)):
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
                if key not in self.ancestors(d):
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
            if not ID_PATTERN.match(pid) or not pid.startswith("pty_") or pid in self.entities or pid in ids:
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
            errors += [f"politics: {pid}: flag {e}" for e in self._flag_errors(p, drawn_ok=True)]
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
                if "targets" in p or based not in self.states:
                    errors.append(f"politics: {pid}: state names the state of a party that stands in no election (one with targets has none: its home follows from them)")
                elif self.party_seated(p):
                    if p.get("standing", "lead") not in PARTY_STANDINGS:
                        errors.append(f"politics: {pid}: standing is one of {', '.join(PARTY_STANDINGS)}")
                elif p.get("standing") not in UNSEATED_STANDINGS:
                    errors.append(f"politics: {pid}: a party with no seat (no group of its state's chamber names it) has a standing of {', '.join(UNSEATED_STANDINGS)}")
                if not self.party_seated(p) and p.get("standing") == "illegal" and ("hq_in" not in p or based in [p["hq_in"], *self.ancestors(p["hq_in"])]):
                    errors.append(f"politics: {pid}: an illegal party works from exile, so its hq_in is a city outside {based}")
            elif "standing" in p or not p.get("targets") or set(p["targets"]) - set(legs):
                errors.append(f"politics: {pid}: targets name only territories with a legislature; its standing follows from the result")
            for k in ("legal_status", "reunification", "secession"):
                if k in p and not all(p[k].get(lang) for lang in REQUIRED_LANGS):
                    errors.append(f"politics: {pid}: {k} needs zh and en")
            if bad := [x for x in p.get("backers", []) if x not in self.entities]:
                errors.append(f"politics: {pid}: unknown backers {', '.join(bad)}")
            if "hq_in" in p and self.divisions.get(p["hq_in"], {}).get("subtype") not in ("locality", "borough"):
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
        for did, d in self.divisions.items():
            fl = d.get("nation", {}).get("legislature", {})
            for g in [*fl.get("groups", []), *(g for c in fl.get("chambers", []) for g in c.get("groups", []))]:
                if "party" in g and seated.get(g["party"]) != did:
                    errors.append(f"politics: {did}: legislature group {g['names'].get('en')} names {g['party']}, which is not a party of that state (its `state`)")
        return errors
