"""The planted faults of the sources: the checks of the sources refuse what they should, each is still called, and
none of them alters the world it checks (M331). A step of the whole gate (scripts/gate.sh); it needs no build.

    python pipeline/tests/faults.py

Four proofs, each with the case that must fail beside the one that must pass:

1. the checks of the sources alter nothing: every table of the world is digested, order kept, before and after
   every check that needs only the sources has run on it, and the digests are equal. (The map is made from the same
   world in the same process after those checks: a check that set a key or moved a record would make a map of
   sources no file holds.) Two planted checks show the proof can fail: one sets a key, one moves a record.
2. every term of the sources' own check is called: `the sources hold together` (atlas/checks.py) is the sum of 23
   lists, and for each of them a fault is planted that only it reports. The faults go in through the registered
   row, as build.py runs it, so a term dropped from the sum, or a row no longer wired to it, fails here.
3. the checks by name (atlas/worldcheck.py): a fault and the sources as they stand for each check that the row
   reaches only through another, and more for the four longest.
4. every name the code takes from atlas/world.py and atlas/worldcheck.py is there (the checks were World's methods
   until M331: a caller left behind would fail only when it ran), and the definition gives one tree for one field.

The faults are planted on copies in memory: nothing is written under world/. A fixture is found in the world by
what it is (the first route, a city with a colour), never by a name or an id, so this file names no state. It
prints a case's name and whether it came out as wanted, and no text of a record."""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "pipeline" / "tools"))
import private_ids  # noqa: E402
from atlas import checks, pipeline, schema, world as world_module, worldcheck  # noqa: E402, F401  (checks registers the table)
from atlas.pipeline import Have  # noqa: E402
from atlas.world import World  # noqa: E402


SOURCES = frozenset({"sources"})
ROW = "the sources hold together"
RESULTS: list[bool] = []
NO_CARD = "no-such-card"  # what a planted reference names: no card, and not the form of an id (a test names no card)
NO_WORLD = ("flag_errors", "_structure_name_errors", "chamber_errors")  # these read what they are given alone


def say(name: str, good: bool, note: str = "") -> None:
    RESULTS.append(bool(good))
    print(f"[{'ok  ' if good else 'FAIL'}] {name}{' | ' + note if note else ''}")


# ---- 1: nothing is altered ------------------------------------------------------------------------------------------

def plain(v):
    """A value as JSON can hold it, its order kept: a record's keys and a table's records as they stand, a set sorted."""
    if isinstance(v, dict):
        return {str(k): plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [plain(x) for x in v]
    if isinstance(v, (set, frozenset)):
        return sorted((plain(x) for x in v), key=str)
    return v if v is None or isinstance(v, (str, int, float, bool)) else str(v)


def _other(v):
    """What JSON has no form for: a set as its members in order, anything else (a date, a path) as its text."""
    return sorted(v, key=str) if isinstance(v, (set, frozenset)) else str(v)


def ordered(v) -> str:
    """A digest of a value that keeps its order: the order of a table's records and of a record's keys is part of it."""
    try:
        text = json.dumps(v, ensure_ascii=False, default=_other)
    except TypeError:  # a key that is no text (a table of files by their paths): the slow way, key by key
        text = json.dumps(plain(v), ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


def tables(world) -> dict[str, str]:
    """Every attribute of a world, digested with its order."""
    return {a: ordered(v) for a, v in vars(world).items()}


def altered(before: dict[str, str], after: dict[str, str]) -> list[str]:
    """The tables whose digest is not what it was."""
    return sorted(a for a in set(before) | set(after) if before.get(a) != after.get(a))


STOOD: list[str] = []  # what the checks a build stops on say of the sources as they stand


def every_source_check(world) -> None:
    """Every check that needs only the sources: those a build stops on, asked as build.py asks, and those that hold
    publication."""
    STOOD[:] = pipeline.problems(Have(SOURCES, world=world), holds=("build",))
    pipeline.problems(Have(SOURCES, world=world), holds=("publish",))


def sets_a_key(world) -> None:
    next(iter(world.routes.values()))["planted"] = 1


def moves_a_record(world) -> None:
    first = next(iter(world.places))
    world.places[first] = world.places.pop(first)  # the same records, the first now last


# ---- 2: through the registered row ----------------------------------------------------------------------------------

def row(world) -> list[str]:
    """What the registered check of the sources says of `world`: a crash is a finding, as in a build."""
    check = next(c for c in pipeline.CHECKS if c.name == ROW)
    return [msg for bad in pipeline.run_check(check, Have(SOURCES, world=world)).values() for msg in bad]


def first(table: dict, want=lambda r: True) -> dict:
    return next(r for r in table.values() if want(r))


@contextmanager
def definition(plant):
    """The cards' definition with a fault planted in it, as schema.py holds it in memory. `plant(whole)` gives the one
    table it changes and the change; the table is put back as it was, the same object with the same keys in the same
    order (schema.py remembers what it has worked out by the identity of the definition's own objects: a copy put in
    their place would leave it remembering another's)."""
    table, change = plant(schema._whole())
    was = list(table.items())
    try:
        change(table)
        yield
    finally:
        table.clear()
        table.update(was)


def merged(world, method: str, key: str, item: dict) -> list[str]:
    """What a loader of World (`_merge_structure`, `_merge_flag_records`) says of a folder with one file holding `item`."""
    with tempfile.TemporaryDirectory(prefix="atlas-faults-") as tmp:
        (Path(tmp) / "planted.yaml").write_text(json.dumps({key: [item]}), encoding="utf-8")
        return getattr(world, method)(Path(tmp))


def no_name(whole: dict):
    enum = next(e for e in whole["enums"].values() if e.get("names"))
    return next(iter(enum["values"].values())), lambda row: row.update(en="")


def no_heading(whole: dict):
    system = next(r for r in whole["enums"]["road_system"]["values"].values() if r.get("words"))
    return next(iter(system["words"].values())), lambda word: word.pop("heading")


def named_like_code(w) -> None:
    first(w.blocs)["names"]["en"] = "Tippecanoe Pact"  # pipeline/tiles.py runs tippecanoe: the code now names a bloc


def crossing(w) -> None:
    line = next((r for r in [*w.routes.values(), *w.railways.values()] if "crossing" in r), None)
    if line is None:
        first(w.routes)["crossing"] = []
    else:
        line["tunnel_names"] = {}


def detect(w) -> None:
    first(w.features)["detect"] = {"kind": "planted", "at_km": [0, 0]}


# (the term of the sum, what is planted, the plant, words only that term says): those planted in the cards' definition,
# each alone, and those planted in the world, all in one copy of it (each costs the row's seconds otherwise)
IN_DEFINITION = [
    ("schema.definition_errors", "a value of an enumeration with names has no English name", no_name, "has no name in zh and en"),
    ("traits.definition_errors", "a road system's word for a network has no heading", no_heading, "the heading of its list"),
]
IN_WORLD = [
    ("codecheck.errors", "a bloc is renamed to a word the code uses", named_like_code, "the code names"),
    ("traits.errors", "a city says a road_system", lambda w: first(w.divisions, lambda d: d["subtype"] == "locality").update(road_system="planted"), "road_system is a state-level body's"),
    ("_source_key_errors", "a route writes a key its kind does not have", lambda w: first(w.routes).update(planted_field=1), "planted_field"),
    ("filing.errors", "the registry of file stems names what is no state", lambda w: w.file_stems.update({NO_CARD: "planted-stem"}), "is no state or territory"),
    ("military.source_errors", "a force's precedence is 0", lambda w: w.forces[0].update(precedence=0), "precedence is a positive whole number"),
    ("figures.source_errors", "a stray {{ in a text", lambda w: first(w.routes, lambda r: (r.get("background") or {}).get("zh"))["background"].update(zh="{{"), "a stray {{ or }}"),
    ("structure_errors", "a structure file names no party of politics.yaml",
     lambda w: setattr(w, "structure_errors", merged(w, "_merge_structure", "parties", {"id": NO_CARD})), "is not one of the parties in politics.yaml"),
    ("flag_record_errors", "a flag record names no owner",
     lambda w: setattr(w, "flag_record_errors", merged(w, "_merge_flag_records", "flags", {"id": NO_CARD})), "is not a division, party or organisation"),
    ("_international_errors", "an international's founding is no year", lambda w: first(w.internationals).update(founded="planted"), "founded is a year"),
    ("_bloc_errors", "a bloc led by no member", lambda w: first(w.blocs).update(leader_nation=NO_CARD), "leader_nation must be one of its member nations"),
    ("_state_and_entity_errors", "a feature of no status", lambda w: first(w.features).update(status="planted"), "status must be canon | draft | generated"),
    ("_division_errors", "a city without a colour", lambda w: first(w.divisions, lambda d: d["subtype"] == "locality").pop("color"), "a city needs a colour"),
    ("_route_errors", "a road's build_order is 0", lambda w: first(w.routes).update(build_order=0), "build_order must be a positive whole number"),
    ("_line_errors", "undersea: yes", lambda w: first(w.routes).update(undersea="yes"), "undersea takes only true"),
    ("_feature_errors", "a landform detected as no known kind", detect, "detect.kind must be one of"),
    ("_place_errors", "access_road: true", lambda w: first(w.places).update(access_road=True), "access_road takes only false"),
    ("_railway_errors", "closed: yes", lambda w: first(w.railways).update(closed="yes"), "closed takes only true"),
    ("_crossing_errors", "a crossing line without its tunnel's names", crossing, "a crossing line needs tunnel_names"),
    ("_generator_errors", "snow sheds without a height", lambda w: w.generators[0].update(snow_sheds={}), "snow_sheds needs above_m"),
    ("_politics_errors", "a party at 9 on a spectrum of -3 to 3", lambda w: w.politics["parties"][0].update(spectrum=9), "spectrum is a number from -3"),
    ("_organization_errors", "an organisation coloured red", lambda w: w.politics["organizations"][0].update(color="red"), "color is #RRGGBB"),
]


def crashed(found: list[str]) -> bool:
    return any(m.lstrip().startswith(("Traceback", "File ")) for m in found)


# ---- 3: by name -----------------------------------------------------------------------------------------------------

def by_name(world, name: str, what: str, args, needle: str | None) -> None:
    """One case of a check of atlas/worldcheck.py called by name. `args(w)` gives its arguments from a copy of the
    world (and may plant in the copy); `needle`: the words it must say, or None where it must say nothing."""
    fn = getattr(worldcheck, name, None)
    if fn is None:
        return say(f"{name}: {what}", False, "no check of that name in atlas/worldcheck.py")
    w = copy.deepcopy(world) if needle else world  # a case that plants nothing reads the world itself
    got = fn(*args(w)) if name in NO_WORLD else fn(w, *args(w))
    good = any(needle in m for m in got) if needle else not got
    say(f"{name}: {what}", good, f"want {'refused' if needle else 'passed'}, got {len(got)} findings")


def state_on_map(w) -> dict:
    return first(w.states, lambda s: s["id"] in w.divisions and isinstance(s.get("nation"), dict))


def with_(record: dict, **change) -> dict:
    record.update(change)
    return record


def without(record: dict, *keys) -> dict:
    for k in keys:
        record.pop(k, None)
    return record


def city(w) -> dict:
    return first(w.divisions, lambda d: d["subtype"] == "locality")


def in_nation(w, **change) -> tuple:
    s = state_on_map(w)
    s["nation"].update(change)
    return (s,)


def party(w, **change) -> tuple:
    w.politics["parties"][0].update(change)
    return ()


def generator(w, fn) -> tuple:
    fn(w.generators[0])
    return ()


def place(w, fn) -> tuple:
    fn(first(w.places, lambda p: p.get("site")))
    return ()


NAMED = [
    ("_nation_errors", "a state as it stands", lambda w: (state_on_map(w),), None),
    ("_nation_errors", "a state without its card block", lambda w: (without(state_on_map(w), "nation"),), "a nation needs its card block"),
    ("_nation_errors", "a key the block does not have", lambda w: in_nation(w, planted=1), "nation: unknown keys planted"),
    ("_nation_errors", "recognition in words", lambda w: in_nation(w, recognition="many"), "recognition is how many"),
    ("_nation_errors", "no freedom scores", lambda w: in_nation(w, freedom={}), "freedom scores political, civil, press and economic"),
    ("_nation_errors", "a bloc that is in no registry", lambda w: in_nation(w, bloc="planted"), "is not in world/registry/blocs.yaml"),
    ("_state_errors", "a state as it stands", lambda w: (state_on_map(w),), None),
    ("_state_errors", "a state with a parent", lambda w: (with_(state_on_map(w), parent=NO_CARD),), "a state has no parent"),
    ("_state_errors", "a state coloured red", lambda w: (with_(state_on_map(w), color="red"),), "a state needs a colour"),
    ("_code_errors", "a state's codes as they stand", lambda w: (state_on_map(w),), None),
    ("_code_errors", "a state on the map without codes", lambda w: (with_(state_on_map(w), codes={}),), "codes give alpha3"),
    ("_code_errors", "a state off the map without codes", lambda w: (with_(first(w.countries), codes={}),), "keeps the code of the standard for country codes"),
    ("_trait_errors", "a city's traits as they stand", lambda w: (city(w).get("traits", {}),), None),
    ("_trait_errors", "a trait that is none", lambda w: ({"planted": 1},), "unknown traits planted"),
    ("_trait_errors", "founded in words", lambda w: ({"founded": "long ago"},), "founded is the year the place was founded"),
    ("_division_code_errors", "a city's codes as they stand", lambda w: (city(w), w.entities[city(w)["parent"]], {}), None),
    ("_division_code_errors", "a city whose admin code is not its parent's", lambda w: (with_(city(w), codes={**city(w)["codes"], "admin": "planted"}), w.entities[city(w)["parent"]], {}), "admin code planted"),
    ("_division_code_errors", "a code another division has", lambda w: (city(w), w.entities[city(w)["parent"]], {city(w)["codes"]["admin"]: NO_CARD}), "already used by " + NO_CARD),
    ("_local_errors", "a city without emblems or facts", lambda w: ({k: v for k, v in city(w).items() if k not in ("symbols", "facts", "religion")},), None),
    ("_local_errors", "an emblem of no known kind", lambda w: (with_(city(w), symbols={"planted": {"zh": "x", "en": "x"}}),), "symbols name any of"),
    ("flag_errors", "a city's flag as it stands", lambda w: (first(w.divisions, lambda d: d["subtype"] == "locality" and isinstance(d.get("flag"), dict)),), None),
    ("flag_errors", "no flag", lambda w: ({},), "missing: a city flag gives at least a layout and its colours"),
    ("flag_errors", "a layout nobody draws, in red", lambda w: ({"flag": {"layout": "planted", "colors": ["red"]}, "names": {}},), "layout 'planted' is not one of"),
    ("flag_errors", "a drawing nobody made", lambda w: ({"flag": "planted"}, True), "is not a drawing in src/lib/nationFlags.tsx"),
    ("_structure_name_errors", "a road with no structure named", lambda w: ("a-road", {}), None),
    ("_structure_name_errors", "a viaduct named", lambda w: ("a-road", {"structure_names": {"viaduct": {"zh": "x", "en": "x"}}}), "structure_names gives the longest bridge or tunnel its names"),
    ("chamber_errors", "one chamber", lambda w: ({},), None),
    ("chamber_errors", "a second chamber with nothing said of it", lambda w: ({"chambers": [{}]},), "chamber 2: names, seats, basis"),
    ("chamber_errors", "two chambers and no word on how they settle", lambda w: ({"chambers": [{}]},), "how they settle a disagreement"),
    ("_metro_errors", "a generator's metro as it stands", lambda w: (w.generators[0],), None),
    ("_metro_errors", "a metro in no city, on axis 2", lambda w: ({"metro": {"cities": [{"city": NO_CARD, "lines": [{"axis": 2}]}]}},), "axis must be 0 or 1"),
    ("_street_errors", "a generator's streets as they stand", lambda w: (w.generators[0],), None),
    ("_street_errors", "streets without a core density", lambda w: ({"streets": {"districts": {}}},), "streets needs core_people_per_km2"),
    ("_street_errors", "a street style nobody lays out", lambda w: ({"streets": {"core_people_per_km2": 1, "districts": {NO_CARD: {"style": "planted"}}}},), "style must be one of"),
    ("_generator_errors", "the generators as they stand", lambda w: (), None),
    ("_generator_errors", "snow sheds without a height", lambda w: generator(w, lambda g: g.update(snow_sheds={})), "snow_sheds needs above_m"),
    ("_generator_errors", "an anchor for what is no division", lambda w: generator(w, lambda g: g.setdefault("layout", {}).setdefault("cities", {}).update({NO_CARD: [0, 0]})), "generator: unknown division " + NO_CARD),
    ("_generator_errors", "a ridge of no feature", lambda w: generator(w, lambda g: g.setdefault("terrain", {}).update(ridges=[{"feature": NO_CARD}])), "generator: unknown feature " + NO_CARD),
    ("_generator_errors", "states that are none", lambda w: generator(w, lambda g: g.update(states=[*g.get("states", []), NO_CARD])), "are not states or provinces drawn on the map"),
    ("_place_errors", "the places as they stand", lambda w: (), None),
    ("_place_errors", "access_road: true", lambda w: place(w, lambda p: p.update(access_road=True)), "access_road takes only false"),
    ("_place_errors", "a spot written `at`", lambda w: place(w, lambda p: p.update(at=[0, 0])), "a place's fixed spot is written at_km"),
    ("_place_errors", "a site of no layout", lambda w: place(w, lambda p: p["site"].update(layout="planted")), "site layout must be one of"),
    ("_place_errors", "a site of no size", lambda w: place(w, lambda p: p["site"].update(size_m=[0, 0])), "site size_m must be [along, across]"),
    ("_place_errors", "a building type named otherwise than by its parameters", lambda w: (w.building_types.update(planted=copy.deepcopy(next(iter(w.building_types.values())))), ())[1], "building type planted: its name follows its parameters"),
    ("_politics_errors", "politics as it stands", lambda w: (), None),
    ("_politics_errors", "a party at 9 on a spectrum of -3 to 3", lambda w: party(w, spectrum=9), "spectrum is a number from -3"),
    ("_politics_errors", "a party of no type", lambda w: party(w, party_type="planted"), "party_type is one of"),
    ("_politics_errors", "a party with no members", lambda w: party(w, members=0), "members must be a whole number"),
    ("_politics_errors", "a party with one policy", lambda w: party(w, policies=[{"zh": "x", "en": "x"}]), "at least three policies"),
    ("_politics_errors", "a legislature elected by no known system", lambda w: (next(iter(w.politics["legislatures"].values())).update(system="planted"), ())[1], "system must be one of"),
    ("_politics_errors", "a ministry listed twice", lambda w: (w.politics["ministries"].append(w.politics["ministries"][0]), ())[1], "ministries lists each ministry once"),
    ("_organization_errors", "the organisations as they stand", lambda w: (), None),
    ("_organization_errors", "an organisation of no kind", lambda w: (w.politics["organizations"][0].update(org_type="planted"), ())[1], "org_type is one of"),
    ("_international_errors", "an international with no full member", lambda w: (first(w.internationals).update(membership=[]), ())[1], "needs full members"),
    ("_bloc_errors", "a bloc coloured red", lambda w: (first(w.blocs).update(color="red"), ())[1], "color must be #RRGGBB"),
    ("_state_and_entity_errors", "an entity with no English name", lambda w: (first(w.features)["names"].update(en=""), ())[1], "missing name in 'en'"),
    ("_division_errors", "a division of no level", lambda w: (city(w).update(subtype="planted"), ())[1], "unknown subtype planted"),
    ("_route_errors", "two roads of one number", lambda w: (list(w.routes.values())[1].update(ref=first(w.routes)["ref"]), ())[1], "already used by"),
    ("_line_errors", "the lines as they stand", lambda w: (), None),
    ("_feature_errors", "a feature of no kind", lambda w: (first(w.features).update(subtype="planted"), ())[1], "subtype must be one of"),
    ("_railway_errors", "a railway of one stop", lambda w: (first(w.railways).update(via=first(w.railways)["via"][:1]), ())[1], "a railway needs at least two stops"),
    ("_crossing_errors", "a crossing that gives no portals", lambda w: (first(w.routes).update(crossing=[]), ())[1], "crossing must give a portal"),
    ("_source_key_errors", "the records as they stand", lambda w: (), None),
]


# ---- 4: the names taken from atlas/world.py ---------------------------------------------------------------------------

def missing_names(files: dict[str, str], modules: dict) -> list[str]:
    """Each name a file imports from one of `modules` ({name: module}) that the module does not have, and each
    attribute of World it names that World does not have. `files`: {path: source}."""
    out = []
    for rel, src in sorted(files.items()):
        tree = ast.parse(src, rel)
        bound = {(a.asname or a.name).split(".")[0] for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
        used = [n for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "worldcheck"]
        if used and "worldcheck" not in bound:
            out.append(f"{rel}:{used[0].lineno}: worldcheck.{used[0].attr}: the file does not import worldcheck")
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[-1] in modules \
                    and (node.level == 1 or (node.module or "").startswith("atlas.")):
                mod = (node.module or "").split(".")[-1]
                out += [f"{rel}:{node.lineno}: imports {a.name} from atlas/{mod}.py, which has none" for a in node.names if not hasattr(modules[mod], a.name)]
            elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "World" and not hasattr(World, node.attr):
                out.append(f"{rel}:{node.lineno}: World.{node.attr}: World has none")
            elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "worldcheck" and not hasattr(modules["worldcheck"], node.attr):
                out.append(f"{rel}:{node.lineno}: worldcheck.{node.attr}: atlas/worldcheck.py has none")
            elif isinstance(node, ast.Attribute) and node.attr == "validate" and isinstance(node.value, ast.Call) \
                    and isinstance(node.value.func, ast.Name) and node.value.func.id == "World":
                out.append(f"{rel}:{node.lineno}: World(…).validate: the world's check is worldcheck.source_errors(world) since M331")
            elif isinstance(node, ast.Attribute) and node.attr == "validate" and not isinstance(node.value, ast.Name):
                pass  # another thing's validate
            elif isinstance(node, ast.Attribute) and node.attr == "validate" and node.value.id in ("world", "new", "w", "textless"):
                out.append(f"{rel}:{node.lineno}: {node.value.id}.validate: the world's check is worldcheck.source_errors(world) since M331")
    return out


def code_files() -> dict[str, str]:
    return {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8") for p in sorted((ROOT / "pipeline").rglob("*.py")) if "__pycache__" not in p.parts}


def main() -> None:
    private_ids.filter_output()
    world = World()

    print("== 1 the checks of the sources alter nothing")
    before = tables(world)
    every_source_check(world)
    got = altered(before, tables(world))
    say(f"every table of the world ({len(before)}) is as it was after every check of the sources", not got, f"altered: {', '.join(got) or 'none'}")
    for what, check, want in (("sets a key on a route", sets_a_key, ["entities", "routes"]), ("moves a place to the end of its table", moves_a_record, ["places"])):
        w = copy.deepcopy(world)
        check(w)
        got = altered(before, tables(w))  # a copy of the world has the world's digests: nothing but the planted check differs
        say(f"a planted check that {what} is seen", got == want, f"altered: {', '.join(got) or 'none'}")

    print("== 2 every term of the sources' check, through the registered row")
    say("the sources as they stand pass every check a build stops on, asked as build.py asks", not STOOD, f"{len(STOOD)} findings")
    for term, what, plant, needle in IN_DEFINITION:
        with definition(plant):
            got = row(world)
        say(f"{term}: {what}", any(needle in m for m in got), f"want refused, got {len(got)} findings")
    w = copy.deepcopy(world)
    for _term, _what, plant, _needle in IN_WORLD:
        plant(w)
    got = pipeline.problems(Have(SOURCES, world=w), holds=("build",))  # as build.py asks
    if crashed(got):  # one plant made another check crash: each alone then, through the row
        say("the faults planted together crash no check", False, "each is tried alone")
    for term, what, plant, needle in IN_WORLD:
        if crashed(got):
            w = copy.deepcopy(world)
            plant(w)
            alone = row(w)
            say(f"{term}: {what}", any(needle in m for m in alone), f"want refused, got {len(alone)} findings")
        else:
            say(f"{term}: {what}", any(needle in m for m in got), "want refused, and it is not among the findings" if not any(needle in m for m in got) else "")
    say("the row passes again: no plant outlived its case", not row(world))

    print("== 3 the checks by name")
    for name, what, args, needle in NAMED:
        by_name(world, name, what, args, needle)

    print("== 4 every name the code takes from atlas/world.py and atlas/worldcheck.py is there")
    modules = {"world": world_module, "worldcheck": worldcheck}
    got = missing_names(code_files(), modules)
    say(f"the imports from {' and '.join(f'atlas/{m}.py' for m in modules)} under pipeline/", not got, "; ".join(got[:5]))
    got = missing_names({"planted.py": "from atlas.world import World, NO_SUCH_NAME\nWorld._no_such_check()\nworldcheck.no_such_check()\n"
                                       "world.validate()\n"}, modules)
    say("a planted import of a name that is gone, and planted calls of three checks that are gone, one of them in a file that does not import its module, are seen", len(got) == 5, f"{len(got)} of 5")
    # the definition gives one tree for one field however often it is asked (schema.written): until M331 a field
    # written otherwise than built was parsed anew at each call, and the fields remembered for the dropped tree
    # went to the next one made in its place: the record checks then differed from run to run
    fields = [n for k in schema.load()["kinds"] for n, _ in schema.card_fields(k).values() if n.get("source") not in (None, "built")]
    say(f"a field written otherwise than built has one written form, the same tree each time ({len(fields)} fields)",
        bool(fields) and all(schema.written(n) is schema.written(n) for n in fields))

    print(f"\n{sum(RESULTS)} of {len(RESULTS)} as wanted")
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
