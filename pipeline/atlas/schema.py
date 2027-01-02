"""One definition per kind of card (M313, docs/engineering.md §7, docs/schema.md).

schema/ at the repository root is data that both sides read: this module for the build, scripts/gen-schema.mjs for
the site (whose TypeScript types and tables of names it writes). Nothing else says what a card of a kind holds:

- schema/kinds/<kind>.json: the kind's name, the field that says what type of it a card is and the enumeration that
  field takes its values from, how it belongs (M312), its pictures, its fields, what a type of it must or may not
  have (`when`: if / unless a field has one of some values, or `lacks`: where the card has none of some fields), its seats (where the card names who holds an office), and its inputs (what a source record may
  write besides the card's fields: what the build takes in);
- schema/parts/*.json: fields and seats several kinds share (a state's facts, on a state and on a union of states);
- schema/types.json: shapes several kinds share; schema/enums.json: every enumerated value, with its zh/en name,
  its icon and its explore-panel group where it has them; schema/card.json: what every card has.

The notation of a type (a string or a small object):
    str int num bool null     text ({zh, en}, both written)     color (#RRGGBB)
    id   id:place|division    a card's id (of those kinds); checked against the cards when they are all there
    @Name                     a shape of types.json           #name      a value of an enumeration
    T[]                       a list                          A | B      either
    {"field": T, "opt?": T}   an object: closed (a key it does not name is an error); `?` marks a key that may be absent
    {"$list": T} {"$map": T, "$keys": K, "$require": [...]} {"$union": [...]} {"$tuple": [...]} {"$enum": [...]}
    {"$const": v} {"$extends": "@Name", ...}   {"$type": T, "$doc": "...", "$sealed": "<readers>"} (a field with notes)
    {"$retired": {"key": "what is written now"}, ...}   an object's keys a migration retired: refused with that message

`card_errors` holds built cards to their kind's definition (a build stops on any, --lint lists them, verify.py
runs them again); `definition_errors` holds the definition to itself (--check). The lists of allowed values the
pipeline's own checks use (military.TYPES, world.ORG_TYPES …) are `values(<enum>)`.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

DIR = Path(__file__).resolve().parents[2] / "schema"
SCALARS = ("str", "int", "num", "bool", "null", "text", "color")
HOLDERS = ("card", "listed", "named")
HOWS = ("located", "anchored", "stateless")
COLOR = re.compile(r"^#(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})$")


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# What this process has read of the definition (M327): each narrow read as (reader, *arguments), and ("whole",) when the
# definition was taken whole. The map stage is held to the narrow reads its key covers by their values (cache.Ran):
# a kind's fields and the shapes, which only the cards use, are then no input of the map.
READ: set[tuple] = set()


def load() -> dict:
    """The whole definition: {card, types, enums, parts: {name: …}, kinds: {kind: …}}, each kind with the fields and
    seats of the parts it includes already merged in (`fields`, `seats`)."""
    READ.add(("whole",))
    return _whole()


@lru_cache(maxsize=None)
def _whole() -> dict:
    return _parsed()


def _parsed() -> dict:
    """The definition as the files have it now."""
    parts = {p.stem: _read(p) for p in sorted((DIR / "parts").glob("*.json"))}
    card = _read(DIR / "card.json")
    kinds = {}
    for p in sorted((DIR / "kinds").glob("*.json")):
        k = _read(p)
        fields, seats = dict(card["fields"]), []
        for name in k.get("include", []):
            fields.update(parts[name]["fields"])
            seats += parts[name].get("seats", [])
        own = k.get("fields", {})
        for key in own:  # a kind may narrow a field (a required `status`, `names` in two languages only)
            fields.pop(key.rstrip("?"), None)
            fields.pop(key.rstrip("?") + "?", None)
        fields.update(own)
        kinds[k["kind"]] = {**k, "fields": fields, "seats": [*k.get("seats", []), *seats]}
    return {"card": card, "types": {k: v for k, v in _read(DIR / "types.json").items() if not k.startswith("$")},
            "enums": {k: v for k, v in _read(DIR / "enums.json").items() if not k.startswith("$")}, "parts": parts, "kinds": kinds}


# The narrow reads: each a function of the definition and a few constants, so that a key can hold what a read gives
# in place of the files' bytes. The map's modules read the definition through these alone (cache.definition_reads).
def _ids(d: dict) -> dict[str, str]:
    return {k: v for k, v in d["card"]["ids"].items() if not k.startswith("$")}  # source, loose, written, marked


def _values(d: dict, enum: str) -> tuple[str, ...]:
    return tuple(d["enums"][enum]["values"])


def _names(d: dict, enum: str) -> dict[str, dict]:
    return d["enums"][enum]["values"]


def _all_inputs(d: dict) -> tuple[str, ...]:
    return tuple(sorted({k for kind_ in d["kinds"].values() for k in kind_.get("inputs", {})}))


READERS = {"ids": _ids, "values": _values, "names": _names, "all_inputs": _all_inputs}
# the functions of this module that run for a narrow read: the map stage runs no other (cache.Ran)
NARROW = (*READERS, *(f.__name__ for f in READERS.values()), "_serve", "_whole", "_parsed", "_read", "as_files")


def _serve(reader: str, *args):
    READ.add((reader, *args))
    return READERS[reader](_whole(), *args)


def as_files(reads) -> dict[str, object]:
    """What each of these narrow reads gives of the files as they are now (not of this process's loaded copy, so that
    an edit made while a build runs shows): the part of the definition a cache key holds (atlas/cache.py)."""
    d = _parsed()
    return {" ".join(r): READERS[r[0]](d, *r[1:]) for r in reads}


def ids() -> dict[str, str]:
    """The grammar of an id (schema/card.json `ids`): `source`, a source record's id whole; `loose`, an id named in
    text (a [[link]], a {{token}})."""
    return _serve("ids")


def id_in(key: str) -> str | None:
    """The id a compound key names after its first part (office:div_x2…:3, deputy:country:XX), read by the grammar
    once, so that no caller splits a key on its colons and has to know which ids hold one."""
    m = re.match(r"[^:]*:(" + ids()["loose"] + r"|(?:bloc|intl):[a-z]+)(?::|$)", key)
    return m.group(1) if m else None


def key_order(kind_name: str) -> dict[str, int]:
    """The place of each field of a kind in a written card: the definition's own order. Both builds write a card's
    keys in it (build.write_entities), so the same cards are the same bytes whichever build wrote them."""
    return {k.rstrip("?"): i for i, k in enumerate(kind(kind_name)["fields"])}


def kinds() -> tuple[str, ...]:
    return tuple(load()["kinds"])


def kind(name: str) -> dict:
    return load()["kinds"][name]


def values(enum: str) -> tuple[str, ...]:
    """The allowed values of an enumeration, in its order."""
    return _serve("values", enum)


def names(enum: str) -> dict[str, dict]:
    """value → its row ({zh, en, …}) of an enumeration."""
    return _serve("names", enum)


def inputs(kind_name: str) -> dict[str, str]:
    """What a source record of this kind may write that is no field of the card: what the build takes in (`inputs`
    in its definition), each with what it is."""
    return kind(kind_name).get("inputs", {})


def all_inputs() -> tuple[str, ...]:
    """Every kind's inputs: the keys of a source record that are left out of the built cards."""
    return _serve("all_inputs")


def shape_keys(name: str) -> tuple[str, ...]:
    """The keys of a shape of schema/types.json (with those it extends), in its order: for the modules that carry a
    record's facts onto its card, so that none keeps a list of its own."""
    return tuple(fields_of(_type(name)))


def block_keys(kind_name: str, field: str) -> tuple[str, ...]:
    """The keys a source record may write in a block of its card (a company's `company`): the block's fields but
    those the build writes."""
    node = resolve(card_fields(kind_name)[field][0])
    return tuple(k for k, (n, _) in fields_of(node).items() if written(n) is not None)


def source_errors(kind_name: str, record: dict, where: str) -> list[str]:
    """A source record against its kind's definition, to its full depth (M313). A kind whose record is not its card
    (a force, a person, an order, a conflict: the build makes the card of it) gives the record's own shape, `source`.
    Otherwise each key is a field of the card, held to the field's type as a record writes it (`$source` where that
    differs from the built form; a field the build writes is refused), or one of the kind's inputs (what the build
    takes in: their shapes are the business of the code that reads them). A key that is neither is refused: a
    misspelt key, or a spelling a migration retired, would otherwise be dropped without a word. Ids are checked to
    be ids here, and to name cards of the right kind once the cards are built."""
    d = kind(kind_name)
    say = lambda path, msg: f"{where}: `{path}` {msg} (schema/kinds/{kind_name}.json)"  # noqa: E731
    record = {k: v for k, v in record.items() if not k.startswith("_")}
    if "source" in d:
        return [say(p.lstrip(".") or "record", m) for p, m in check(record, _source(kind_name), None, True) or []]
    fields, taken, out = card_fields(kind_name), inputs(kind_name), []
    for k, v in record.items():
        if k in taken:
            continue
        if k not in fields:
            out.append(say(k, f"is not a key of a {kind_name} record: a field of the card, or one of its inputs"))
        elif (node := written(fields[k][0])) is None:
            out.append(say(k, "is written by the build, not in a source record"))
        else:
            out += [say(k + p, m) for p, m in check(v, node, None, True) or []]
    return out


@lru_cache(maxsize=None)
def _source(kind_name: str) -> dict:
    return parse(kind(kind_name)["source"])


def value_errors(value, type_name: str, where: str) -> list[str]:
    """A value of a source file that is no card's record (a state's plate style) against a shape of types.json, as
    written."""
    return [f"{where}: `{p.lstrip('.') or type_name}` {m} (schema/types.json {type_name})" for p, m in check(value, _type(type_name), None, True) or []]


# ---- the notation ---------------------------------------------------------------------------------------------------

def _split_union(t: str) -> list[str]:
    return [p.strip() for p in t.split(" | ")]


def parse(t) -> dict:
    """A type of the notation as a tree: {t: scalar|id|ref|enum|list|map|union|tuple|lits|obj, …}."""
    if isinstance(t, str):
        if " | " in t:
            return {"t": "union", "of": [parse(p) for p in _split_union(t)]}
        if t.endswith("[]"):
            return {"t": "list", "of": parse(t[:-2])}
        if t in SCALARS:
            return {"t": t}
        if t == "id" or t.startswith("id:"):
            return {"t": "id", "kinds": tuple(t[3:].split("|")) if ":" in t else ()}
        if t.startswith("@"):
            return {"t": "ref", "name": t[1:]}
        if t.startswith("#"):
            return {"t": "enum", "name": t[1:]}
        raise ValueError(f"unknown type {t!r}")
    if not isinstance(t, dict):
        raise ValueError(f"a type is a string or an object, not {t!r}")
    meta = {k[1:]: t[k] for k in ("$doc", "$sealed", "$source", "$retired") if k in t}
    if "$type" in t:
        return {**parse(t["$type"]), **meta}
    if "$list" in t:
        return {"t": "list", "of": parse(t["$list"]), **meta}
    if "$map" in t:
        return {"t": "map", "of": parse(t["$map"]), "keys": parse(t.get("$keys", "str")), "require": tuple(t.get("$require", ())), **meta}
    if "$union" in t:
        return {"t": "union", "of": [parse(p) for p in t["$union"]], **meta}
    if "$tuple" in t:
        return {"t": "tuple", "of": [parse(p) for p in t["$tuple"]], **meta}
    if "$enum" in t:
        return {"t": "lits", "values": tuple(t["$enum"]), **meta}
    if "$const" in t:
        return {"t": "lits", "values": (t["$const"],), **meta}
    if unknown := [k for k in t if k.startswith("$") and k not in ("$doc", "$sealed", "$source", "$extends", "$retired")]:
        raise ValueError(f"unknown directive {unknown[0]}")
    ext = t.get("$extends", [])
    return {"t": "obj", "extends": [e[1:] for e in ([ext] if isinstance(ext, str) else ext)],
            "fields": {k.rstrip("?"): (parse(v), not k.endswith("?")) for k, v in t.items() if not k.startswith("$")}, **meta}


def fields_of(node: dict) -> dict[str, tuple[dict, bool]]:
    """An object's fields with those it extends: name → (type, required)."""
    out: dict[str, tuple[dict, bool]] = {}
    for name in node.get("extends", ()):
        base = resolve({"t": "ref", "name": name})
        if base["t"] != "obj":
            raise ValueError(f"@{name} is extended but is not an object")
        out.update(fields_of(base))
    out.update(node["fields"])
    return out


@lru_cache(maxsize=None)
def _type(name: str) -> dict:
    return parse(load()["types"][name])


def resolve(node: dict) -> dict:
    """A node with references followed."""
    while node["t"] == "ref":
        node = _type(node["name"])
    return node


@lru_cache(maxsize=None)
def card_fields(kind_name: str) -> dict[str, tuple[dict, bool]]:
    """A kind's fields: name → (type, required)."""
    return {k.rstrip("?"): (parse(v), not k.endswith("?")) for k, v in kind(kind_name)["fields"].items()}


# ---- checking a value ------------------------------------------------------------------------------------------------

def _is(v, t: str) -> bool:
    if t == "str":
        return type(v) is str
    if t == "int":
        return type(v) is int
    if t == "num":
        return type(v) in (int, float)
    if t == "bool":
        return type(v) is bool
    if t == "null":
        return v is None
    if t == "color":
        return type(v) is str and bool(COLOR.match(v))
    raise ValueError(t)


WORDS = {"str": "a string", "int": "a whole number", "num": "a number", "bool": "true or false", "null": "null", "color": "a colour (#RRGGBB)",
         "text": "text in zh and en"}


def describe(node: dict) -> str:
    t = node["t"]
    if t in WORDS:
        return WORDS[t]
    if t == "id":
        return "the id of a " + " or ".join(node["kinds"]) if node["kinds"] else "a card's id"
    if t == "ref":
        return node["name"]
    if t == "enum":
        return f"one of {node['name']}"
    if t == "list":
        return f"a list of {describe(node['of'])}"
    if t == "union":
        return " or ".join(describe(n) for n in node["of"])
    if t == "lits":
        return " or ".join(json.dumps(v) for v in node["values"])
    return {"map": "a mapping", "tuple": f"a list of {len(node.get('of', []))}", "obj": "an object"}[t]


Err = list  # of (path, message)


@lru_cache(maxsize=None)
def _enum_set(name: str) -> frozenset:
    return frozenset(load()["enums"][name]["values"])


def written(node: dict) -> dict | None:
    """A field's type as a source record writes it: its `$source` type where the written form differs from the built
    one, None for a field the build writes (`$source: built`), else the field's own type."""
    src = node.get("source")
    if src is None:
        return node
    if src == "built":
        return None
    # one tree for one field, kept with its field: `check` remembers an object's fields by the tree it was given
    # (_obj_fields), so a tree parsed anew at each call and dropped after it would leave its place in memory, and the
    # fields remembered for it, to the next tree made there (M331: the record checks then said different things of
    # the same records from one run to the next, once anything else had been allocated between two calls)
    if id(node) not in _WRITTEN:
        _WRITTEN[id(node)] = (node, parse(src))
    return _WRITTEN[id(node)][1]


_WRITTEN: dict[int, tuple[dict, dict]] = {}  # {id of a field's tree: (the tree, held so that its id stays its own; its written form)}


def check(v, node: dict, cards: dict | None, src: bool = False) -> Err | None:
    """What is wrong with a value against a type: [(path below it, message)], or None. `cards`: every card by id,
    to check ids against; None where they are not all there (a source record). `src`: the value is a source
    record's, so each field is held to its written form (`written`)."""
    t = node["t"]
    if t == "ref":
        return check(v, _type(node["name"]), cards, src)
    if t == "text":
        if type(v) is dict and len(v) == 2 and type(v.get("zh")) is str and type(v.get("en")) is str and v["zh"] and v["en"]:
            return None
        return [("", "is not text in zh and en, both written and nothing else")]
    if t in SCALARS:
        return None if _is(v, t) else [("", f"is not {WORDS[t]}")]
    if t == "id":
        if type(v) is not str:
            return [("", "is not an id")]
        if cards is not None:
            target = cards.get(v)
            if target is None:
                return [("", f"names {v}, which is no card")]
            if node["kinds"] and target.get("kind") not in node["kinds"]:
                return [("", f"names {v}, a {target.get('kind')}, where {describe(node)} is asked")]
        return None
    if t == "enum":
        return None if type(v) is str and v in _enum_set(node["name"]) else [("", f"{v!r} is not one of {node['name']} (schema/enums.json)")]
    if t == "lits":
        return None if any(v == x and type(v) is type(x) for x in node["values"]) else [("", f"is not {describe(node)}")]
    if t == "list":
        if type(v) is not list:
            return [("", "is not a list")]
        out = []
        for x in v:
            if e := check(x, node["of"], cards, src):
                out += [("[]" + p, m) for p, m in e]
        return out or None
    if t == "tuple":
        if type(v) is not list or len(v) != len(node["of"]):
            return [("", f"is not a list of {len(node['of'])}")]
        out = []
        for x, n in zip(v, node["of"]):
            if e := check(x, n, cards, src):
                out += [("[]" + p, m) for p, m in e]
        return out or None
    if t == "map":
        if type(v) is not dict:
            return [("", "is not a mapping")]
        out = [("", f"has no {k}") for k in node["require"] if k not in v]
        for k, x in v.items():
            if e := check(k, node["keys"], cards):
                out.append(("", f"key {k!r} {e[0][1]}"))
            if e := check(x, node["of"], cards, src):
                out += [(".*" + p, m) for p, m in e]
        return out or None
    if t == "union":
        best = None
        for n in node["of"]:
            e = check(v, n, cards, src)
            if e is None:
                return None
            if resolve(n)["t"] in ("obj", "map", "list", "tuple") and (type(v) in (dict, list)) and (best is None or len(e) < len(best)):
                best = e
        return best if best and len(node["of"]) > 1 and type(v) in (dict, list) else [("", f"is not {describe(node)}")]
    if t == "obj":
        if type(v) is not dict:
            return [("", "is not an object")]
        fields = _obj_fields(node)
        retired = node.get("retired") or {}  # a spelling a migration retired: say what is written now
        out = [("", f"`{k}` is no longer written here: {retired[k]}" if k in retired else f"unknown key {k!r}") for k in v if k not in fields]
        for k, (n, required) in fields.items():
            if src and (n := written(n)) is None:
                if k in v:
                    out.append(("", f"{k} is written by the build, not in a source record"))
            elif k not in v:
                if required:
                    out.append(("", f"has no {k}"))
            elif e := check(v[k], n, cards, src):
                out += [("." + k + p, m) for p, m in e]
        return out or None
    raise ValueError(t)


_FIELDS: dict[int, tuple[dict, dict]] = {}  # {id of an object's tree: (the tree, held so that its id stays its own; its fields)}


def _obj_fields(node: dict) -> dict:
    if id(node) not in _FIELDS:
        _FIELDS[id(node)] = (node, fields_of(node))
    return _FIELDS[id(node)][1]


def _matches(e: dict, cond: dict) -> bool:
    return all(e.get(k) in vs for k, vs in cond.items())


def card_problems(e: dict, cards: dict | None) -> Err:
    """One card against its kind's definition: [(path, message)]."""
    k = e.get("kind")
    if k not in load()["kinds"]:
        return [("kind", f"{k!r} is no kind of card (schema/kinds/)")]
    fields = card_fields(k)
    out = [(key, "is not a field of this kind") for key in e if key not in fields]
    for key, (node, required) in fields.items():
        if key not in e:
            if required:
                out.append((key, "is missing"))
        elif err := check(e[key], node, cards):
            out += [(key + p, m) for p, m in err]
    for rule in kind(k).get("when", []):
        if ("if" in rule and _matches(e, rule["if"])) or ("unless" in rule and not _matches(e, rule["unless"])) \
                or ("lacks" in rule and not any(f in e for f in rule["lacks"])):
            cond = rule.get("if") or rule.get("unless") or {}
            said = ("without " + ", ".join(rule["lacks"]) if "lacks" in rule else
                    ("for " if "if" in rule else "unless ") + ", ".join(f"{f} {'/'.join(v)}" for f, v in cond.items()))
            out += [(f, f"is missing ({said})") for f in rule.get("require", []) if f not in e]
            out += [(f, f"does not apply ({said})") for f in rule.get("forbid", []) if f in e]
    return out


def card_errors(entities: dict, ids: bool = True) -> list[str]:
    """Every built card against its kind's definition. One line per kind, field and fault, with how many cards and
    the first of them. `ids`: check that each id names a card of the kind asked."""
    found: dict[tuple[str, str, str], list[str]] = {}
    cards = entities if ids else None
    for eid, e in entities.items():
        for path, msg in card_problems(e, cards):
            found.setdefault((str(e.get("kind")), path, re.sub(r"names \S+, (which|a )", r"names an id, \1", msg)), []).append(eid)
    return [f"schema: {k} `{path}` {msg}: {len(ids_)} card{'s' if len(ids_) > 1 else ''} (first: {ids_[0]}; schema/kinds/{k}.json)"
            for (k, path, msg), ids_ in sorted(found.items())]


# ---- seats -----------------------------------------------------------------------------------------------------------

def seats(kind_name: str) -> list[dict]:
    """A kind's seats: where its card names who holds an office. Each: `at` (the path of the holder: a.b[].name),
    `title` (the key beside the holder that gives the seat's title; "title" unless said, None for a seat with none),
    `role` (the role a seat that gives a card gives, or by the card's type {type: role}), `title_default` (the title
    the build writes where the record gives the seat none of its own), `holder`:
    card (the seat gives its holder a person card, tied by id), listed (a person of the registry, with no card from
    this seat), named (a name only: not in the registry, never linked)."""
    return [{"title": "title", "role": None, **s} for s in kind(kind_name).get("seats", [])]


def _walk(x, steps: list[str], at: str):
    """(holder, the object it is in or None for a list of holders, path) for each value at the path under x."""
    if not steps:
        return
    step, rest = steps[0], steps[1:]
    many = step.endswith("[]")
    key = step[:-2] if many else step
    if type(x) is not dict or key not in x:
        return
    below = f"{at}.{step}" if at else step
    for v in (x[key] if many and type(x[key]) is list else [x[key]]):
        if rest:
            yield from _walk(v, rest, below)
        else:
            yield v, (None if many else x), below


def seat(kind_name: str, at: str) -> dict:
    """One seat of a kind, by the path of its holder."""
    return next(s for s in seats(kind_name) if s["at"] == at)


def role_of(seat: dict, e: dict) -> str | None:
    """The role a seat gives on this card: its own, or the one for the card's type."""
    r = seat["role"]
    return r.get(e.get(kind(e["kind"])["type"]["field"])) if isinstance(r, dict) else r


def holders(e: dict):
    """Every holder a card names, by its kind's seats: (holder {zh, en, id?}, seat, the seat's own object or None,
    the path without indices, the seat's title {zh, en} or None)."""
    if e.get("kind") not in load()["kinds"]:
        return
    for seat in seats(e["kind"]):
        for holder, box, path in _walk(e, seat["at"].split("."), ""):
            if type(holder) is not dict:
                continue
            key = seat["title"]
            title = None if key is None else e.get(key[1:]) if key.startswith("/") else (box or {}).get(key)
            yield holder, seat, box, path, title


# ---- the definition held to itself -----------------------------------------------------------------------------------

def _holder_paths(node: dict, at: str, seen: tuple = ()) -> list[str]:
    """Every path under a type where a Holder is written."""
    if node["t"] == "ref":
        if node["name"] == "Holder":
            return [at]
        if node["name"] in seen:
            return []
        return _holder_paths(_type(node["name"]), at, (*seen, node["name"]))
    if node["t"] == "list":
        return _holder_paths(node["of"], at + "[]", seen)
    if node["t"] in ("union", "tuple"):
        return sorted({p for n in node["of"] for p in _holder_paths(n, at, seen)})
    if node["t"] == "map":
        return _holder_paths(node["of"], at + ".*", seen)
    if node["t"] == "obj":
        return [p for k, (n, _) in fields_of(node).items() for p in _holder_paths(n, f"{at}.{k}" if at else k, seen)]
    return []


def _at(node: dict, steps: list[str]) -> dict | None:
    """The type at a path under a type, or None."""
    node = resolve(node)
    if node["t"] == "union":
        return next((n for n in (_at(alt, steps) for alt in node["of"]) if n), None)
    if not steps:
        return node
    step = steps[0]
    key = step[:-2] if step.endswith("[]") else step
    if node["t"] != "obj" or key not in fields_of(node):
        return None
    below = fields_of(node)[key][0]
    if step.endswith("[]"):
        below = resolve(below)
        if below["t"] != "list":
            return None
        below = below["of"]
    return _at(below, steps[1:]) if steps[1:] else below


def _refs(node: dict, out: list) -> None:
    if node["t"] in ("ref", "enum"):
        out.append((node["t"], node["name"]))
    for n in node.get("of", []) if isinstance(node.get("of"), list) else [node["of"]] if "of" in node else []:
        _refs(n, out)
    if node["t"] == "map":
        _refs(node["keys"], out)
    if node["t"] == "obj":
        out += [("ref", n) for n in node.get("extends", ())]
        for n, _ in node["fields"].values():
            _refs(n, out)


def definition_errors() -> list[str]:
    """The definition held to itself: every reference resolves; every kind names its type field and enumeration,
    every type has a name, an icon and an explore group (or says it is in none); a kind says how it belongs; its
    seats are exactly the places its fields write a Holder, each saying what its holder is."""
    out: list[str] = []
    try:
        s = load()
        parsed = {name: parse(t) for name, t in s["types"].items()}
    except (ValueError, KeyError, json.JSONDecodeError, OSError) as err:
        return [f"schema: cannot be read: {err}"]
    enums, kinds_ = s["enums"], s["kinds"]
    for name, en in enums.items():
        for v, row in en["values"].items():
            if en.get("names") and not all(isinstance(row.get(l), str) and row[l] for l in ("zh", "en")):
                out.append(f"schema/enums.json: {name}.{v} has no name in zh and en")
    used: list = []
    for name, node in parsed.items():
        _refs(node, used)
    for k, d in kinds_.items():
        where = f"schema/kinds/{k}.json"
        try:
            fields = card_fields(k)
        except ValueError as err:
            out.append(f"{where}: {err}")
            continue
        for node, _ in fields.values():
            _refs(node, used)
        if not all(isinstance((d.get("name") or {}).get(l), str) for l in ("zh", "en")):
            out.append(f"{where}: name gives the kind's name in zh and en")
        ty = d.get("type") or {}
        en = enums.get(ty.get("enum"))
        if ty.get("field") not in fields or en is None or fields[ty["field"]][0] != {"t": "enum", "name": ty["enum"]} or not fields[ty["field"]][1]:
            out.append(f"{where}: type names the field that says what type of {k} a card is and its enumeration; that field is required and of that enumeration")
        elif ty.get("named_by") not in ("type", "kind"):
            out.append(f"{where}: type.named_by is `type` (a card is headed by its type's name) or `kind` (by the kind's)")
        else:
            if ty["named_by"] == "type" and not en.get("names"):
                out.append(f"{where}: its cards are headed by their type's name, and enumeration {ty['enum']} has no names")
            for v, row in en["values"].items():
                if not (row.get("icon") or en.get("icon")):
                    out.append(f"schema/enums.json: {ty['enum']}.{v}, a type of {k}, has no icon (its own, or the enumeration's)")
                if "explore" not in row and "explore" not in en:
                    out.append(f"schema/enums.json: {ty['enum']}.{v}, a type of {k}, names no explore group (or null: listed in none)")
        b = d.get("belongs") or {}
        if b.get("how") not in HOWS:
            out.append(f"{where}: belongs.how is one of {', '.join(HOWS)}")
        elif b["how"] == "anchored" and _at({"t": "obj", "fields": fields}, str(b.get("by") or "?").split(".")) is None:
            out.append(f"{where}: belongs.by is the field that names the body the card belongs to; {b.get('by')!r} is no field")
        elif b["how"] != "stateless" and not isinstance(b.get("stated"), bool):
            out.append(f"{where}: belongs.stated says whether every card of the kind has a state")
        for f in fields:
            if f in ("ancestors", "state", "spans") and "sealed" not in fields[f][0]:
                out.append(f"{where}: `{f}` is read through the reading layer; mark it $sealed with its readers")
        written = sorted({p for f, (node, _) in fields.items() for p in _holder_paths(node, f)})
        listed = {}
        for seat in d["seats"]:
            if seat.get("holder") not in HOLDERS:
                out.append(f"{where}: seat {seat.get('at')}: holder is one of {', '.join(HOLDERS)}")
                continue
            roles = seat.get("role")
            roles = list(roles.values()) if isinstance(roles, dict) else [roles] if roles else []
            if bad := [r for r in roles if r not in enums["person_role"]["values"]]:
                out.append(f"{where}: seat {seat['at']}: role {bad[0]!r} is not one of person_role")
            if bool(roles) != (seat["holder"] == "card"):
                out.append(f"{where}: seat {seat['at']}: a seat that gives a card (holder: card) names the role it gives, and no other does")
            at = _at({"t": "obj", "fields": fields}, seat["at"].split("."))
            if seat["holder"] == "named":
                if at != {"t": "text"}:
                    out.append(f"{where}: seat {seat['at']}: a holder named only is written as text (zh, en), with no id")
            else:
                listed[seat["at"]] = seat
        if sorted(listed) != written:
            for p in sorted(set(written) - set(listed)):
                out.append(f"{where}: `{p}` writes a Holder and no seat lists it (seats: at, role, holder)")
            for p in sorted(set(listed) - set(written)):
                out.append(f"{where}: seat {p} is no place its fields write a Holder")
        for rule in d.get("when", []):
            for f in (*rule.get("require", []), *rule.get("forbid", []), *rule.get("lacks", []), *(rule.get("if") or rule.get("unless") or {})):
                if f not in fields:
                    out.append(f"{where}: when: {f!r} is no field")
    for what, name in sorted(set(used)):
        if what == "ref" and name not in parsed:
            out.append(f"schema: @{name} is used and schema/types.json has no such shape")
        if what == "enum" and name not in enums:
            out.append(f"schema: #{name} is used and schema/enums.json has no such enumeration")
    return out
