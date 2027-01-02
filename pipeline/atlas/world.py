"""Loading the world source files under world/: the World every command reads. Their checks are atlas/worldcheck.py."""
from __future__ import annotations

import copy
import hashlib
import re
from pathlib import Path

import numpy as np
import yaml

from . import filing, languages, placeforms, schema

ROOT = Path(__file__).resolve().parents[2]
WORLD_DIR = ROOT / "world"

ID_PATTERN = re.compile(schema.ids()["source"])  # the grammar of an id: schema/card.json `ids`
B32 = "0123456789abcdefghjkmnpqrstvwxyz"  # the alphabet of an id's six characters
# Name languages: Chinese and English are required, the conlangs optional. The list comes from the cards' definition
# (schema/enums.json, M313), as the lists only a check reads do (atlas/worldcheck.py).
NAME_LANGS = schema.values("name_lang")
REQUIRED_LANGS, CONLANGS = NAME_LANGS[:2], NAME_LANGS[2:]


def zone_of(lon: float, lat: float) -> str:
    """The 10° zone a point lies in: row letter from the south, column from 180°W."""
    return f"{chr(65 + int((lat + 90) // 10))}{int((lon + 180) // 10) + 1:02d}"


# Units a region can lay out as its top level with their cities as its last (states:): a state of its own, or a
# first-level unit of a state (a province, an autonomous region, a colony: subtype dependency, its kind in title).
STATE_UNITS = ("country", "dependency")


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
RUNWAY_LAYOUTS = ("airport", "spaceport", "airbase", "launch_track", "racetrack")  # roads and railways go round these
COASTAL_LAYOUTS = ("port", "harbour")  # sites centred on the shore
RAIL_NETWORKS = ("intercity_rail", "freight_rail")
# Road networks whose cards list the districts they pass through (segments) and need a 400-character intro.
SEGMENTED_NETWORKS = ("national_expressway", "territorial_expressway", "territorial_highway")
# Lines whose cards carry a construction background, and who runs them (operators in the territory record).
BACKGROUND_NETWORKS = (*SEGMENTED_NETWORKS, *RAIL_NETWORKS)
OPERATOR_KIND = dict(zip(BACKGROUND_NETWORKS, ("expressway", "expressway", "highway", "rail", "rail")))
# Card text, traits and flags: no region build reads them, so they stay out of a region's cache key and
# build.py takes them from the sources after the regions are merged.
TEXT_KEYS = ("notes", "background", "motto", "military", "traits", "wonder", "records", "flag", "flag_notes", "climate_notes", "nation", "bloc",
             "symbols", "unit_type", "road_system", "serves", "facts", "religion", "founded", "regime")


# libyaml's loader reads the sources about nine times faster than the Python one and gives the same result
FastLoader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def load_yaml(text):
    """A YAML text or open file, read as yaml.safe_load would."""
    return yaml.load(text, Loader=FastLoader)  # noqa: S506 (a safe loader)


def _load(path: Path):
    with open(path, encoding="utf-8") as f:
        return load_yaml(f) or {}


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


# Names of real places a street of the fictional world must not carry (a national animal written "马达加斯加狐猴").
REAL_PLACE_WORDS = re.compile(r"马达加斯加|Madagascar|非洲|Africa|印度|India|阿拉伯|Arab")


class ValidationError(Exception):
    pass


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
        in or reaching its territory, engineering standards and name lists. Unchanged sources, unchanged region.
        The records come in the world's order (the order of the files, M331), not sorted: a region's build goes through
        them in that order, so two records written the other way round are another input (atlas/cache.py `_written`).
        `tables` says which table each of those records stands in, in the table's order (M334): a region asks the
        tables themselves (a line is a railway because it is in `railways`), and `entities` alone is every table run
        together, so the last road made the first railway was the same input."""
        tid = spec["territory"]
        inside = self.region_members(spec)
        places = {pid for pid, p in self.places.items() if p["in"] in inside}
        lines = {r["id"] for r in [*self.routes.values(), *self.railways.values()]
                 if tid in r.get("crossing", {}) or any(v in inside or v in places for v in r["via"])}
        named = str(spec)
        features = {f["id"] for f in self.region_features(spec)} | {fid for fid in self.features if fid in named}
        ids = inside | set(self.ancestors(tid)) | places | lines | features
        entities = {i: {k: v for k, v in e.items() if k not in TEXT_KEYS} for i, e in self.entities.items() if i in ids}
        # of the cards' records, those in or reaching the region; every other table a region may read, whole
        # (REGION_TABLES: a region's process is held to them and to the cards' tables, mapstage.region_worker)
        out = {"spec": spec, "entities": entities, "tables": {t: [i for i in getattr(self, t) if i in ids] for t in ENTITY_TABLES},
               **{t: getattr(self, t) for t in REGION_TABLES}}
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

    def records_by_kind(self) -> tuple:
        """Every source record that becomes a card, by the kind of card: ((kind, {id: record}), …)."""
        import yaml as _yaml  # noqa: PLC0415
        conflicts = (_yaml.safe_load((self.root / "conflicts.yaml").read_text(encoding="utf-8")) or {}).get("conflicts") or []
        by_id = lambda records: {str(r.get("id", "?")): r for r in records if isinstance(r, dict)}  # noqa: E731
        return (("division", {**self.divisions, **self.countries}), ("natural", self.features), ("route", {**self.routes, **self.railways}),
                ("place", self.places), ("bloc", {**self.blocs, **self.internationals}),
                ("party", by_id(self.politics.get("parties", []) or [])), ("organization", by_id(self.politics.get("organizations", []) or [])),
                ("force", by_id(self.forces)), ("person", by_id(self.person_cards)), ("order", by_id(self.orders)), ("conflict", by_id(conflicts)))

    def party_seated(self, p: dict) -> bool:
        """Whether a party that stands in no election (it names its `state`) holds a group of that state's fixed
        chamber: said once, by the chamber's groups naming it."""
        fl = ((self.divisions.get(p.get("state") or "") or {}).get("nation") or {}).get("legislature") or {}
        groups = [*fl.get("groups", []), *(g for c in fl.get("chambers", []) for g in c.get("groups", []))]
        return any(g.get("party") == p.get("id") for g in groups)
