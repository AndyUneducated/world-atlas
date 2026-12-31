"""M315, once: what the code knew about particular states is written on their records.

Until M315 these were lists and tests in the code, by id, by the `country:` of an id, or by which region a card was
in. Each is now a trait of the state (or of its row in a registry keyed by state), and the code reads it:

- (the two countries of world/registry/countries.yaml, which the code told by `country:`, are told by being in that
  file: World.off_map; nothing is written on them for it.)
- `road_system` on every state-level body: `tiered` on the off-map countries and their territories, `trunk` on the
  states drawn on the map (the site's `onIsland`: under no registry country).
- `unit_type` on every first-level unit, for its `title` and `emblems_as` (both deleted): the territories of the off-map
  countries had no title and were called 领地 by the site; the one under the United States is an autonomous state.
- `traits.military_power` on every state: true on the seven of military.POWERS, false on the rest.
- `street_names` on every nation a generator's `streets.nation_naming` names: the language of the people its
  streets are named after and of its place-like stems, as world.py worked them out from the capital's names by a
  fixed order of languages (with Ranovan when none was found).
- world/registry/numbering.yaml: `roads` on the two states whose road numbers are no sequence (the real numbers of
  one, the military codes of the other), which verify.py and import_csv.py let pass for every state.
- world/registry/facilities.yaml: the lists of a unit's buildings keyed by the kind of unit, not by its title's word.
- (the one card verify.py excused by id from "a card does not describe its own flag" is excused by what its sentence
  says: it names the flag of the unit above it. Nothing is written on it.)
- world/registry/flag-system.yaml: `real_models: true` on the state flagcheck.py allowed to model real flags, and
  `place_flags: {letters: true, icons: true}` on the one whose city flags may carry letters and icon charges.
- world/names/profiles.yaml: `double_surname` on every profile that names people in Spanish: 0.3 on the two bodies
  whose Spanish names mostly have one surname, 1 on the rest.
- world/generator: `city_endings` on the two regions whose cities' names end in the name of their land (city.py kept
  them by language, for every region); world/names/profiles.yaml: `clans`, the map naming.py held of nine clans.
- world/politics.yaml: the party type `us` (a party run by a convention and a committee; seven parties, all of one
  unit) is called `convention`; the unit's words in its template come from the unit's kind (unit_type words).
- world/generator: `yardstick: true` on the region verify.py measured the other islands against.

    .venv/bin/python pipeline/tools/migrations/m315_states.py          # report
    .venv/bin/python pipeline/tools/migrations/m315_states.py --write  # edit the sources

The old rules are kept here and nowhere else. Every file is edited by the position of its nodes and then loaded both
ways and compared (m313_lib.rewrite); on converted data the script finds nothing to do."""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m313_lib import ROOT, WORLD, rewrite  # noqa: E402

# ---- the old rules (the code's, until M315) ----------------------------------------------------------------------
OFF_MAP = "country:"  # belong.ts REGISTRY, companies.unit_of, world._code_errors, verify.py
POWERS = {"country:CN", "country:US", "div_mxk885", "div_srn7wv", "div_s07wh5", "div_rbcxzz", "div_r9whm0"}  # military.py
NATIVE_LANGS = ("art-x-kasiri", "art-x-ranova", "art-x-arshaveti", "art-x-vanian", "art-x-halvic", "art-x-meersk")  # world.py
NO_NATIVE = "art-x-ranova"  # world.street_naming's default
UNIT_OF_TITLE = {"省": "province", "自治区": "autonomous_region", "殖民地": "colony", "占领区": "occupied_zone"}
UNIT_UNDER = {"country:US": "autonomous_state"}  # a territory of the United States; of any other off-map country: territory
REAL_MODEL_STATES = {"div_rbcxzz"}  # flagcheck.py
LETTERED_PLACE_FLAGS = {"div_x2z14w"}  # flagcheck.py is_ca
SINGLE_SURNAME = {"country:US": 0.3, "div_x2z14w": 0.3}  # naming.py: the share of Spanish names with two surnames; 1 everywhere else
OLD_PARTY_TYPE, NEW_PARTY_TYPE = "us", "convention"  # politics.py, partyorg.py: a party of a convention and a committee
OWN_ROADS = {"country:CN"}  # the off-map state with a road that is its own and no territory's (the national expressway between two)
YARDSTICK = "ranova"  # verify.py check_island_parity
# city.py CITY_SUFFIXES: the endings of a city's name that are the name of its land, which the code kept by language
# for every region; each belongs to the one region whose cities bear it
CITY_ENDINGS = {"cn-nv": {"art-x-viking": [" Frei auf Hea", " auf Hea"], "art-x-buckham": [" Libre en Teatu", " en Teatu"]},
                "cn-ao": {"art-x-tavrunaq": [" Nalliqut"]}}
# naming.py CLANS: the clan a person's ethnicity names, and the layer of the name pools its family names are in
CLANS = {"拉诺齐": "clan_ranotsy", "伊特拉索阿": "clan_itrasoa", "瓦洛哈": "clan_valoha", "安齐瓦": "clan_antsiva",
         "法里瓦": "clan_fariva", "安多希": "clan_andohy", "安巴托": "clan_ambato", "安塔洛": "clan_antalo", "曼加西": "clan_mangasy"}
# verify.py REAL_REF and MILITARY_REF, import_csv.py REF_PATTERNS: road numbers that are no sequence, which the code
# let pass for every state alike
ROAD_REFS = {
    "div_x2z14w": {"system": {"zh": "公路沿用现实中的编号：州际、联邦、州道和县道", "en": "Its roads keep the numbers they bear in the world as it is: Interstate, US, state and county routes"},
                   "refs": {"territorial_highway": r"(I|US|SR)-\d{1,3}", "municipal_road": r"[A-Z]\d{1,2}"}},
    "div_s07wh5": {"system": {"zh": "人民军的军用公路用四位随机代号", "en": "The People's Army's military roads bear random four-digit codes"},
                   "refs": {"municipal_road": r"MAS-PA\d{4}"}},
}


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def line_start(text: str, at: int) -> int:
    return text.rfind("\n", 0, at) + 1


def line_end(text: str, at: int) -> int:
    """Just past the newline that ends the line `at` is on."""
    nl = text.find("\n", at)
    return len(text) if nl < 0 else nl + 1


def key_of(mapping, name: str):
    return next(((k, v) for k, v in mapping.value if k.value == name), (None, None))


def add_after(text: str, mapping, after: str, line: str) -> tuple[int, int, str]:
    """A new key of a block mapping, on a line of its own after the line of its scalar key `after`."""
    k, v = key_of(mapping, after)
    if k is None or not isinstance(v, yaml.ScalarNode):
        sys.exit(f"cannot place {line!r}: no scalar {after!r} to put it after")
    at = line_end(text, v.end_mark.index)
    return at, at, " " * k.start_mark.column + line + "\n"


def add_in(text: str, mapping, line: str) -> tuple[int, int, str]:
    """A new key at the end of a mapping, flow or block."""
    if mapping.flow_style:
        at = mapping.end_mark.index - 1
        while text[at - 1] == " ":
            at -= 1
        return at, at, (", " if mapping.value else "") + line
    k, v = mapping.value[-1]
    at = line_end(text, v.end_mark.index) if isinstance(v, yaml.ScalarNode) or v.flow_style else v.end_mark.index
    at = line_start(text, at) if text[at - 1] != "\n" else at
    return at, at, " " * k.start_mark.column + line + "\n"


def drop(text: str, mapping, name: str) -> tuple[int, int, str] | None:
    """A key of a block mapping taken out, with its line (a value in flow style or a scalar)."""
    k, v = key_of(mapping, name)
    if k is None:
        return None
    if not (isinstance(v, yaml.ScalarNode) or v.flow_style):
        sys.exit(f"cannot drop {name!r}: its value is a block")
    start, end = line_start(text, k.start_mark.index), line_end(text, v.end_mark.index)
    if text[start:k.start_mark.index].strip() or text[v.end_mark.index:end].strip():
        sys.exit(f"cannot drop {name!r}: it shares its line")
    return start, end, ""


def records(root, key: str):
    k, seq = key_of(root, key)
    return seq.value if seq is not None else []


def street_names(world: dict) -> dict[str, dict]:
    """For each nation a generator's nation_naming names: {people: language, words: language} as world.street_naming
    took them from the capital's names until M315."""
    divisions = {d["id"]: d for p in sorted((WORLD / "divisions").glob("*.yaml")) for d in load(p).get("divisions") or []}
    local = load(WORLD / "politics.yaml").get("local_names") or {}
    out = {}
    for path in sorted((WORLD / "generator").glob("*.yaml")):
        nn = (load(path).get("streets") or {}).get("nation_naming") if not path.stem.startswith("_") else None
        for nid in (nn or {}).get("nations") or {}:
            cap = divisions.get(divisions[nid].get("capital"), {})
            native = next((k for k in NATIVE_LANGS if (cap.get("names") or {}).get(k)), None)
            lang = native or NO_NATIVE
            own = local.get(nid) or {}
            lang = lang if lang in own else next(iter(own), lang)
            out[nid] = {"people": lang, **({"words": native} if native else {})}
    return out


def flow(v) -> str:
    """A value on one line: a word as it is, a mapping in flow style."""
    if isinstance(v, bool):
        return "true" if v else "false"
    return v if isinstance(v, str) else yaml.safe_dump(v, default_flow_style=True, allow_unicode=True, width=10 ** 6).strip()


def main() -> None:
    write = "--write" in sys.argv
    total = 0
    streets = street_names({})
    off_map = {c["id"] for c in load(WORLD / "registry" / "countries.yaml").get("countries") or [] if c["id"].startswith(OFF_MAP)}

    def state_changes(d: dict) -> dict:
        """What a state's or unit's record gains (key → value) and loses (key → None)."""
        out: dict = {}
        sub, did = d.get("subtype"), d["id"]
        # a state-level body on the map; of the off-map states only the one a road of its own runs under (CHN-G1)
        level = (sub == "country" and did not in off_map) or (sub == "dependency" and d.get("parent") in off_map) or did in OWN_ROADS
        if level and "road_system" not in d:
            out["road_system"] = "tiered" if did in off_map or d.get("parent") in off_map else "trunk"
        if sub == "dependency" and "unit_type" not in d:
            out["unit_type"] = UNIT_OF_TITLE[d["title"]["zh"]] if "title" in d else UNIT_UNDER.get(d.get("parent"), "territory")
        if sub == "dependency":
            out |= {k: None for k in ("title", "emblems_as") if k in d}
        traits = dict(d.get("traits") or {})
        if sub == "country" and "traits" in d and "military_power" not in traits:
            traits["military_power"] = did in POWERS  # every state says which it is: the seven of the list, and the rest
        if traits != (d.get("traits") or {}):
            if "traits" not in d:
                sys.exit(f"{did}: has no traits to write a trait into")
            out["traits"] = traits
        if did in streets and "street_names" not in d:
            out["street_names"] = streets[did]
        return out

    def apply(d: dict) -> dict:
        ch = state_changes(d)
        return {k: ch.get(k, v) for k, v in d.items() if not (k in ch and ch[k] is None)} | {k: v for k, v in ch.items() if v is not None and k not in d}

    def edits_for(key: str):
        def edits_of(root, text):
            out = []
            for rec, loaded in zip(records(root, key), yaml.safe_load(text).get(key) or []):
                ch = state_changes(loaded)
                for k in ("road_system", "unit_type", "street_names"):
                    if ch.get(k) is not None:
                        out.append(add_after(text, rec, "subtype", f"{k}: {flow(ch[k])}"))
                for k in ("title", "emblems_as"):
                    if k in ch and (e := drop(text, rec, k)):
                        out.append(e)
                if "traits" in ch:
                    _, tr = key_of(rec, "traits")
                    for k, v in ch["traits"].items():
                        if k not in (loaded.get("traits") or {}):
                            out.append(add_in(text, tr, f"{k}: {flow(v)}"))
            # several keys added at one place keep the order they were asked in
            merged: dict[tuple[int, int], str] = {}
            for s, e, t in out:
                merged[(s, e)] = merged.get((s, e), "") + t
            return [(s, e, t) for (s, e), t in merged.items()]
        return edits_of

    def expect_for(key: str):
        return lambda old: {**old, key: [apply(d) for d in old.get(key) or []]}

    files = [(WORLD / "registry" / "countries.yaml", "countries")] + [(p, "divisions") for p in sorted((WORLD / "divisions").glob("*.yaml"))]
    for path, key in files:
        n = rewrite(path, edits_for(key), expect_for(key), write)
        if n:
            print(f"{path.relative_to(ROOT)}: {n}")
        total += n

    # the flag systems: who may model real flags, whose places' flags may be lettered
    def flag_changes(s: dict) -> dict:
        out = {}
        if s["id"] in REAL_MODEL_STATES and "real_models" not in s:
            out["real_models"] = True
        if s["id"] in LETTERED_PLACE_FLAGS and "place_flags" not in s:
            out["place_flags"] = {"letters": True, "icons": True}
        return out

    def flag_edits(root, text):
        out = []
        for rec, loaded in zip(records(root, "systems"), yaml.safe_load(text)["systems"]):
            for k, v in flag_changes(loaded).items():
                out.append(add_after(text, rec, "stance", f"{k}: {'true' if v is True else flow(v)}"))
        return out

    path = WORLD / "registry" / "flag-system.yaml"
    n = rewrite(path, flag_edits, lambda old: {**old, "systems": [{**s, **flag_changes(s)} for s in old["systems"]]}, write)
    total += n
    if n:
        print(f"{path.relative_to(ROOT)}: {n}")

    # the buildings each kind of first-level unit must have were keyed by the title's word
    def facility_edits(root, text):
        out = []
        for _, fac in key_of(root, "facilities")[1].value:
            _, units = key_of(fac, "units")
            for k, _v in (units.value if units is not None else []):
                if k.value in UNIT_OF_TITLE:
                    out.append((k.start_mark.index, k.end_mark.index, UNIT_OF_TITLE[k.value]))
        return out

    path = WORLD / "registry" / "facilities.yaml"
    n = rewrite(path, facility_edits, lambda old: {**old, "facilities": {
        sid: ({**f, "units": {UNIT_OF_TITLE.get(k, k): v for k, v in f["units"].items()}} if "units" in f else f) for sid, f in old["facilities"].items()}}, write)
    total += n
    if n:
        print(f"{path.relative_to(ROOT)}: {n}")

    # the naming profiles: how often a Spanish name has two surnames
    def spanish(sid, rec) -> bool:
        """A profile that names people in Spanish (it has `es` among its languages), or one of the old rule's two."""
        _, langs = key_of(rec, "langs")
        return sid in SINGLE_SURNAME or (langs is not None and any(k.value == "es" for k, _v in langs.value))

    def profile_edits(root, text):
        _, states = key_of(root, "states")
        out = []
        for k, rec in states.value:
            if spanish(k.value, rec) and key_of(rec, "double_surname")[0] is None:
                out.append(add_in(text, rec, f"double_surname: {SINGLE_SURNAME.get(k.value, 1)}"))
        return out

    path = WORLD / "names" / "profiles.yaml"
    n = rewrite(path, profile_edits, lambda old: {**old, "states": {k: ({**v, "double_surname": SINGLE_SURNAME.get(k, 1)} if (k in SINGLE_SURNAME or "es" in (v.get("langs") or {})) and "double_surname" not in v else v)
                                                                        for k, v in old["states"].items()}}, write)
    total += n
    if n:
        print(f"{path.relative_to(ROOT)}: {n}")

    # road numbers that are no sequence, beside the forces' numbers
    def number_edits(root, text):
        out, tail = [], ""
        for sid, roads in ROAD_REFS.items():
            _, row = key_of(root, sid)
            line = f"roads: {{system: {flow(roads['system'])}, refs: {{" + ", ".join(f"{k}: '{v}'" for k, v in roads["refs"].items()) + "}}"
            if row is None:
                tail += f"{sid}:\n  {line}\n"
            elif key_of(row, "roads")[0] is None:
                out.append(add_in(text, row, line))
        return out + ([(len(text), len(text), ("" if text.endswith("\n") else "\n") + tail)] if tail else [])

    def with_roads(old):
        return {**old, **{sid: {**(old.get(sid) or {}), "roads": (old.get(sid) or {}).get("roads") or r} for sid, r in ROAD_REFS.items()}}

    path = WORLD / "registry" / "numbering.yaml"
    n = rewrite(path, number_edits, with_roads, write)
    total += n
    if n:
        print(f"{path.relative_to(ROOT)}: {n}")

    # a region's own endings of its cities' names
    for region, endings in CITY_ENDINGS.items():
        path = WORLD / "generator" / f"{region}.yaml"
        line = "city_endings: " + flow(endings) + "  # the name of the land its cities' names end in, dropped where a station is named after one"
        n = rewrite(path, lambda root, text, line=line: [] if key_of(root, "city_endings")[0] is not None else [add_after(text, root, "territory", line)],
                    lambda old, endings=endings: {**old, "city_endings": old.get("city_endings") or endings}, write)
        total += n
        if n:
            print(f"{path.relative_to(ROOT)}: {n}")

    # the clans a person's ethnicity names
    path = WORLD / "names" / "profiles.yaml"
    block = "clans:  # a clan an ethnicity names (zh) → the layer of the name pools its family names are in (atlas/naming.py clans_and_layers)\n" + "".join(f"  {k}: {v}\n" for k, v in CLANS.items()) + "\n"
    n = rewrite(path, lambda root, text: [] if key_of(root, "clans")[0] is not None else [(line_start(text, key_of(root, "states")[0].start_mark.index),) * 2 + (block,)],
                lambda old: {**old, "clans": old.get("clans") or CLANS}, write)
    total += n
    if n:
        print(f"{path.relative_to(ROOT)}: {n}")

    # the party type named after a state is named for what it is
    def type_edits(root, text):
        out = []
        for rec in records(root, "parties"):
            k, v = key_of(rec, "party_type")
            if v is not None and v.value == OLD_PARTY_TYPE:
                out.append((v.start_mark.index, v.end_mark.index, NEW_PARTY_TYPE))
        return out

    path = WORLD / "politics.yaml"
    n = rewrite(path, type_edits, lambda old: {**old, "parties": [{**p, "party_type": NEW_PARTY_TYPE} if p.get("party_type") == OLD_PARTY_TYPE else p for p in old["parties"]]}, write)
    total += n
    if n:
        print(f"{path.relative_to(ROOT)}: {n}")

    # the yardstick region
    path = WORLD / "generator" / f"{YARDSTICK}.yaml"
    n = rewrite(path, lambda root, text: [] if key_of(root, "yardstick")[0] is not None else [add_after(text, root, "ref_owner", "yardstick: true  # the island the others are measured against (verify.py check_island_parity)")],
                lambda old: {**old, "yardstick": True}, write)
    total += n
    if n:
        print(f"{path.relative_to(ROOT)}: {n}")
    print(f"{total} {'edits made' if write else 'edits to make (run with --write)'}")


if __name__ == "__main__":
    main()
