"""What each picture was made from (M316): one recipe a picture, and the check that its card still says the same.

The portraits, medals, paintings and logos are drawn outside the build (pipeline/tools/portraits.py, medals.py,
paintings.py, logos.py) and committed. This module is the one reader of what each depends on, and holds the record:

- **Inputs.** `described(family, world, entities)` gives every picture's inputs by name (a portrait's age, look,
  dress …; a logo's description): all that its card, the looks and the drawing code put into it. A tool's `prompt(inputs)`
  is made from that dict and nothing else, so what the check compares cannot drift from what was drawn.
- **Recipes.** world/registry/pictures/<family>.yaml, one line a picture, sorted by id, each value written as JSON
  (which is YAML), so that a diff shows the pictures that changed and the 6,500 portraits are read in a moment:
    made     `recipe` (written by the tool as it drew the picture) or `before-recipes` (the picture is older than
             M316: nothing recorded what it was drawn from, and nothing here claims to know it)
    tool, model, seed, prompt   how it was drawn, for `made: recipe` alone (a logo has no seed and no prompt; the
             portrait of a person whose card is private has `prompt_digest` in place of the prompt)
    fields   each input's name and a short digest of its value: what the picture was made from; for `before-recipes`,
             what its card said when the record was opened, or when the picture was committed where history shows that
             it said something else then
    file     the digest of the picture's bytes (sha256; of a logo's two files, one after the other)
    accepted [{fields, because, on}]: the inputs that changed after the picture was made and were looked at, and why the
             picture is still right (pipeline/tools/pictures.py accept, which brings `fields` up to date)
- **The check.** `errors(world, entities)`: a picture without a recipe, a recipe without its picture, a picture whose
  bytes are not the recipe's, a picture nothing describes any more, and a stale picture, whose inputs are no longer the
  recipe's. A message names the picture and the inputs, never a value.
  That a card which must have a picture has one is verify.py's (check_images, belong.picture_errors).

Known debt (atlas/debt.py): `picture_stale`, case by case; `picture_before_recipes`, counted here (before_recipes) and
pinned. The build needs neither the image model nor the fonts for any of this. The units' insignia (public/insignia)
and the thumbnails have no recipe: the build draws them itself from the cards, so they cannot be out of date."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from . import debt, logodraw
from . import people as P
from .world import load_yaml

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public"
RECIPES = ROOT / "world" / "registry" / "pictures"


@dataclass(frozen=True)
class Family:
    folders: tuple[str, ...]  # under public/
    endings: tuple[str, ...]  # a picture's files: <id><ending>, in this order
    tool: str                 # pipeline/tools/…, whose `make` draws it
    prompted: bool            # drawn by the image model from a prompt and a seed


FAMILIES = {
    "portraits": Family(("portraits",), (".webp",), "portraits.py", True),
    "medals": Family(("orders",), (".webp",), "medals.py", True),
    "paintings": Family(("conflicts", "wonders"), (".webp",), "paintings.py", True),
    "logos": Family(("logos",), (".svg", "-mark.svg"), "logos.py", False),
}

# ---------------------------------------------------------------- what a picture depends on

LOOKS = ROOT / "world" / "people" / "looks.yaml"  # the house styles (_style …) and each state's look and dress
TAKES = ROOT / "world" / "people" / "portrait-takes.yaml"  # id → take number, for retakes
JUDGES = ("judge", "chief_justice")
NAVAL = re.compile(r"Admiral|Commodore")
# M282: words in a card's own look that settle skin or hair, where the state's list of alternatives must not speak first
SKIN = re.compile(r"\b(brown|dark|black|olive|bronze|copper|golden)[- ]skin|\b(African|Asian|Austronesian|Chinese|Latin American|South American|Mexican|Spanish|Southern European)\b", re.I)
FEATURES = re.compile(r"\b[A-Z][\w-]+(?: [A-Z]?[\w-]+){0,3} features\b")  # "Northern European features": the card says what the person looks like
HAIR = re.compile(r"\b(hair|curls|braids?|plait|bald|shaved head|crop|bob|bun|undercut|fringe|chignon)\b", re.I)
BROAD = {"east asian", "white", "black", "latina", "latino", "han chinese", "chinese"}


def seed(key: str) -> int:
    """The number a picture is drawn from: its id's (or its id and take's), so that a redraw is the same picture."""
    return int(hashlib.sha1(key.encode()).hexdigest()[:8], 16)


def take_key(pid: str, take: int) -> str:
    """What the seed and the picks hash: the id, or the id and its take for a retake."""
    return pid if take <= 1 else f"{pid}#{take}"


def uniform(roles: list[dict], ents: dict) -> str | None:
    """M229: the uniform of the force a commander leads, or of the nearest force above it that gives one; M248: the
    same for the force's other officers, where their card gives them a rank (a civilian on the staff wears none)."""
    for r in roles:
        f = ents.get(r["at"]) if r.get("role") in ("commander", "staff") else None
        while f and f.get("kind") == "force":
            if (u := (f["force"].get("uniform") or {}).get("prompt")):
                return u
            f = ents.get(f["force"].get("parent") or "")
    return None


_RUNGS: dict[int, dict[str, list[dict]]] = {}  # the cards being read → each state's rungs (one pass over the cards, not one a portrait)


def rank_dress(card: dict, ents: dict) -> str | None:
    """M324: the dress of the card's rank alone, where its rung of a ladder of the card's state gives one (`uniform`
    on the rung: a rank whose holder is dressed apart from the rest of the force). The rung is the longest the
    rank's words contain; of two as long, the one they name first (as atlas/ranks.py matches a rank)."""
    if id(ents) not in _RUNGS:
        _RUNGS.clear()
        by_state = _RUNGS.setdefault(id(ents), {})
        for e in ents.values():
            if e.get("kind") == "force":
                by_state.setdefault(e.get("state"), []).extend(r for r in e["force"].get("ranks") or [] if r.get("zh"))
    rank = (card.get("rank") or {}).get("zh") or ""
    found = [(-len(r["zh"]), rank.index(r["zh"]), r["zh"], r) for r in _RUNGS[id(ents)].get(card.get("state"), []) if r["zh"] in rank]
    return ((min(found, key=lambda x: x[:3])[3].get("uniform") or {}).get("prompt") if found else None) or None


def portrait_inputs(card: dict, roles: list[dict], looks: dict, take: int, ents: dict) -> dict:
    """What a person's portrait is drawn from: the card's age, sex and own look, their state's look (or their own
    descent), the dress of their role with the rank and the headwear their card adds, and what the id and the take
    pick from the looks' lists."""
    born = int(card["born"]["date"][:4])
    age = (int(card["died"]["date"][:4]) if card.get("died") else P.NOW) - born
    sex = "woman" if card.get("sex") == "f" else "man"
    st = looks.get(card.get("state"), {})
    eth = (card.get("ethnicity") or {}).get("en", "")
    # a card that names a broad ethnicity (someone born abroad, or of a minority) is drawn as that, not as the state's look
    own = not card["born"].get("place") or eth.lower() in BROAD
    look = eth if own else st.get("look") or eth
    mine = card["look"] if isinstance(card.get("look"), str) else ""
    if FEATURES.search(mine):  # M286: whatever the state; its list of alternatives would be drawn before the card's own
        look = ""
    elif st.get("base") and eth.lower() not in BROAD:  # a state of several peoples whose cards describe each person (M282)
        descent = next((v for k, v in (looks.get("_descent") or {}).items() if k in eth), "")
        if descent:
            look = descent
        elif SKIN.search(mine):
            look = "dark-haired Southern European features" if "olive" in mine else "mixed-heritage features"
        elif HAIR.search(mine):
            look = st["base"]  # features and skin only: the hair is the card's
    dress = st.get("dress") or {}
    kinds = {r["role"] for r in roles}
    rank = ""
    if card.get("monarch") and dress.get("monarch"):
        wear = dress["monarch"]
    elif card.get("rank"):
        rank = card["rank"].get("en") or ""
        wear = rank_dress(card, ents) or uniform(roles, ents) or dress.get("military") or "military uniform with shoulder boards and ribbon bars"
        if dress.get("navy") and NAVAL.search(rank) and not re.search("nav(al|y)", wear):
            wear = dress["navy"]  # a sailor on a joint staff keeps the sea service's uniform
    elif card.get("clergy") and dress.get("clergy"):
        wear = dress["clergy"]
    elif kinds & set(JUDGES):
        wear = dress.get("judge") or "dark judicial robe"
    else:
        wear = dress.get("default") or "dark suit"
    # headwear by the person's own faith, not by their state: a Muslim man's cap, a Muslim woman's headscarf
    faith = ((card.get("religion") or {}).get("en") or "").lower()
    headwear = ""
    if ("muslim" in faith or "islam" in faith) and not any(w in f"{wear} {rank}" for w in ("turban", "cap", "headscarf")):
        headwear = "a small embroidered round cap" if sex == "man" else "a neat headscarf"
    key = take_key(card["id"], take)

    def pick(what: str) -> str:
        options = (looks.get("_vary") or {}).get(what) or []
        return options[seed(f"{key}:{what}") % len(options)] if options else ""
    return {"style": looks["_style"], "age": age, "sex": sex, "look": look, "own_look": mine if mine.strip() else "",
            "dress": wear, "rank": rank, "headwear": headwear, "suit": pick("suit") if "dark suit" in wear else "",
            "pose": pick("pose"), "light": pick("light"), "background": pick("background"), "brush": pick("brush"),
            "expression": pick("expression") or "calm composed expression", "take": take, "seed": seed(key)}


def load_takes() -> dict[str, int]:
    return {str(k): int(v) for k, v in (load_yaml(TAKES.read_text(encoding="utf-8")).get("takes") or {}).items()}


def _portraits(world, entities: dict) -> tuple[dict, list[str]]:
    looks, takes = load_yaml(LOOKS.read_text(encoding="utf-8")), load_takes()
    names = {p["id"]: p["en"] for p in world.people}
    roles = P.roles(entities)
    # a card with no birth date yet is refused by people.card_errors, and has no portrait
    return {c["id"]: portrait_inputs(c, [r for r in roles.get(names[c["id"]], []) if r["role"]], looks, takes.get(c["id"], 1), entities)
            for c in world.person_cards if c["id"] in names and P._day((c.get("born") or {}).get("date"))}, []


def scene_inputs(pid: str, style: str, scene: str, name: str = "scene") -> dict:
    """What a medal or a painting is drawn from: the house style, its own line, and the seed its id gives."""
    return {"style": style, name: scene.strip(), "seed": seed(pid)}


def _medals(world, entities: dict) -> tuple[dict, list[str]]:
    style = load_yaml(LOOKS.read_text(encoding="utf-8"))["_medal_style"]
    return {o["id"]: scene_inputs(o["id"], style, o["image"], "image") for o in world.orders if o.get("image")}, []


def wonder_scenes(world) -> dict:
    """world/wonders.yaml: the wonders' painting `style`, and `paintings`, a scene for each wonder's id (M308)."""
    return load_yaml((world.root / "wonders.yaml").read_text(encoding="utf-8"))


def _paintings(world, entities: dict) -> tuple[dict, list[str]]:
    """The conflicts' `painting` lines (world/conflicts.yaml, M269) and the wonders' scenes, which have a style of
    their own (world/wonders.yaml, M308)."""
    style = load_yaml(LOOKS.read_text(encoding="utf-8"))["_painting_style"]
    wars = load_yaml((world.root / "conflicts.yaml").read_text(encoding="utf-8"))["conflicts"]
    wonders = wonder_scenes(world)
    return {**{c["id"]: scene_inputs(c["id"], style, c["painting"]) for c in wars if isinstance(c.get("painting"), str) and c["painting"].strip()},
            **{i: scene_inputs(i, wonders["style"], s) for i, s in wonders["paintings"].items() if isinstance(s, str) and s.strip()}}, []


@lru_cache(maxsize=None)
def _code(module: str) -> str:
    return hashlib.sha256((Path(__file__).parent / f"{module}.py").read_bytes()).hexdigest()


def logo_inputs(raw: dict, color: str | None) -> dict:
    """What a logo is drawn from: its description, key by key as written; the company's colour, where the description
    gives no first colour of its own; the font files; and the code that draws it (with the marks', if it takes one)."""
    return {**raw, **({} if "a" in raw else {"company_colour": color}), "font_files": logodraw.font_files(logodraw.normal(raw, color)),
            "drawing": _code("logodraw"), **({"marks": _code("logokit")} if raw.get("mark") else {})}


def logo_specs(folder: Path) -> tuple[dict[str, dict], list[str]]:
    """Every logo's description (world/registry/logos/*.yaml), and what is wrong with the set of them."""
    specs: dict[str, dict] = {}
    twice = []
    for f in sorted(folder.glob("*.yaml")):
        for oid, raw in (load_yaml(f.read_text(encoding="utf-8")).get("logos") or {}).items():
            if oid in specs:
                twice.append(f"{oid}: described twice ({f.name})")
            specs[oid] = raw
    return specs, twice


def company_colours(world) -> dict[str, str | None]:
    """Each company's colour: the one a logo falls back to where its description gives no first colour of its own.
    The one reader of it: the check here and pipeline/tools/logos.py, which draws, both take it from this."""
    return {o["id"]: o.get("color") for o in world.politics["organizations"] if o.get("org_type") == "company"}


def _logos(world, entities: dict) -> tuple[dict, list[str]]:
    specs, bad = logo_specs(world.root / "registry" / "logos")
    colours = company_colours(world)
    out = {}
    for oid, raw in specs.items():
        if oid not in colours:
            bad.append(f"{oid}: a logo is described, and it is no company")
        elif not isinstance(raw, dict) or raw.get("font", "inter") not in logodraw.FONTS:
            bad.append(f"{oid}: its description cannot be read (python pipeline/tools/logos.py check)")
        else:
            out[oid] = logo_inputs(raw, colours[oid])
    return out, bad


_READERS = {"portraits": _portraits, "medals": _medals, "paintings": _paintings, "logos": _logos}


def described(family: str, world, entities: dict) -> tuple[dict[str, dict], list[str]]:
    """({id: its inputs} for every picture of the family the sources describe, what is wrong with the descriptions).
    entities: the build's cards, for what a card is only given by others (a person's roles, their force's uniform)."""
    return _READERS[family](world, entities)


@lru_cache(maxsize=65536)
def _short(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:8]


def digests(inputs: dict) -> dict[str, str]:
    """Each input's name and a short digest of its value."""
    return {k: _short(json.dumps(v, ensure_ascii=False, sort_keys=True)) for k, v in inputs.items()}


def changed(fields: dict[str, str], inputs: dict) -> list[str]:
    """The names of the inputs that are not what a recipe's `fields` say, one that is new or gone among them."""
    now = digests(inputs)
    return sorted(k for k in fields.keys() | now.keys() if fields.get(k) != now.get(k))


# ---------------------------------------------------------------- the recipe files and the pictures

MADE = ("recipe", "before-recipes")
KEYS = ("made", "tool", "model", "seed", "prompt", "prompt_digest", "fields", "file", "accepted")


def files(family: str, public: Path = PUBLIC) -> dict[str, list[Path]]:
    """{id: its files} for every picture of the family under public/."""
    fam, out = FAMILIES[family], {}
    for folder in fam.folders:
        for f in sorted((public / folder).iterdir()):
            if f.is_file() and not f.name.startswith("."):
                ending = next((e for e in sorted(fam.endings, key=len, reverse=True) if f.name.endswith(e)), "")
                out.setdefault(f.name.removesuffix(ending), []).append(f)
    return {pid: sorted(fs, key=lambda f: len(f.name)) for pid, fs in out.items()}


def file_digest(paths: list[Path]) -> str:
    h = hashlib.sha256()
    for p in paths:
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def file_digests(there: dict[str, list[Path]]) -> dict[str, str]:
    """{id: the digest of its files}. Opening several thousand files is most of the check's time: a few at once."""
    with ThreadPoolExecutor(16) as pool:
        return dict(zip(there, pool.map(file_digest, there.values())))


def read(family: str, folder: Path = RECIPES) -> tuple[dict[str, dict], list[str]]:
    """({id: recipe}, what is wrong with the file's form)."""
    name = f"world/registry/pictures/{family}.yaml"
    out: dict[str, dict] = {}
    bad = []
    for n, row in enumerate((folder / f"{family}.yaml").read_text(encoding="utf-8").splitlines(), 1):
        if not row or row.startswith("#"):
            continue
        pid, _, body = row.partition(": ")
        try:
            entry = json.loads(body)
        except ValueError:
            bad.append(f"{name} line {n}: a picture is one line, `<id>: {{…}}` in JSON (the tools write it)")
            continue
        if pid in out:
            bad.append(f"{name}: {pid} has two recipes")
        if problem := _form(family, entry):
            bad.append(f"{name}: {pid} {problem}")
            continue
        out[pid] = entry
    if list(out) != sorted(out):
        bad.append(f"{name}: the pictures are in the order of their ids")
    return out, bad


def _form(family: str, entry) -> str:
    """What is wrong with one recipe's form, or ''."""
    if not isinstance(entry, dict) or entry.get("made") not in MADE:
        return f"says how it was made: `made` is one of {', '.join(MADE)}"
    prompted = entry["made"] == "recipe" and FAMILIES[family].prompted
    drawn = ("tool", "model", *(("seed",) if prompted else ())) if entry["made"] == "recipe" else ()
    need = {"made", "fields", "file", *drawn}
    if miss := need - entry.keys():
        return f"({entry['made']}) has no {', '.join(sorted(miss))}"
    if prompted:  # the prompt, or for a picture of someone on the private list its digest alone (without_prompt)
        if ("prompt" in entry) == ("prompt_digest" in entry):
            return "(recipe) has its prompt, or (a person whose card is private) the prompt's digest, and not both"
        need |= {"prompt"} & entry.keys() | {"prompt_digest"} & entry.keys()
    if extra := entry.keys() - need - {"accepted"}:
        return f"({entry['made']}) has {', '.join(sorted(extra))}, which it cannot have"
    if any(not isinstance(a, dict) or a.keys() != {"fields", "because", "on"} or not str(a["because"]).strip() for a in entry.get("accepted", [])):
        return "has an `accepted` that does not say which fields, because of what, and on which day"
    return ""


def write(family: str, recipes: dict[str, dict], folder: Path = RECIPES) -> None:
    """The family's file: its heading comment as it stands, then one line a picture, by id."""
    path = folder / f"{family}.yaml"
    head = [row for row in path.read_text(encoding="utf-8").splitlines() if row.startswith("#")]
    rows = [f"{pid}: {json.dumps({k: recipes[pid][k] for k in KEYS if k in recipes[pid]}, ensure_ascii=False)}" for pid in sorted(recipes)]
    tmp = path.with_name(path.name + ".tmp")  # written whole, then swapped in
    tmp.write_text("\n".join([*head, *rows]) + "\n", encoding="utf-8")
    tmp.replace(path)


def recipe(family: str, inputs: dict, model: str, prompt: str | None = None) -> dict:
    """The recipe of a picture about to be drawn from these inputs; `file` is added once it is (keep)."""
    return {"made": "recipe", "tool": FAMILIES[family].tool, "model": model,
            **({"seed": inputs["seed"], "prompt": prompt} if FAMILIES[family].prompted else {}), "fields": digests(inputs)}


def without_prompt(entry: dict) -> dict:
    """A recipe that does not carry its prompt: the prompt's digest in its place. A portrait's prompt is made of the
    person's card (age, look, dress); for the people whose cards are private (pipeline/tools/private_ids.py) it is
    kept out of this committed file, which tools and diffs print. The fields' digests still tell a stale picture."""
    if "prompt" not in entry:
        return entry
    return {**{k: v for k, v in entry.items() if k != "prompt"}, "prompt_digest": _short(entry["prompt"])}


def keep(family: str, drawn: dict[str, dict], gone: set[str] = frozenset(), folder: Path = RECIPES, public: Path = PUBLIC) -> None:
    """Write the recipes of the pictures just drawn, each with the digest of the file it made, in place of what the
    file said of them (an acceptance of the old picture goes with it), and drop those of the pictures removed."""
    recipes, bad = read(family, folder)
    if bad:
        raise ValueError("\n".join(bad))
    there = files(family, public)
    for pid, entry in drawn.items():
        recipes[pid] = {**entry, "file": file_digest(there[pid])}
    write(family, {pid: r for pid, r in recipes.items() if pid not in gone}, folder)


# ---------------------------------------------------------------- the check


def survey(world, entities: dict) -> tuple[list[str], dict[str, tuple[str, list[str]]]]:
    """(every fault but staleness, {id: (family, the inputs that changed)} of the stale pictures)."""
    out: list[str] = []
    stale: dict[str, tuple[str, list[str]]] = {}
    for family, fam in FAMILIES.items():
        recipes, bad = read(family)
        inputs, wrong = described(family, world, entities)
        there = files(family)
        bytes_of = file_digests(there)
        out += bad + wrong
        redraw = f"python pipeline/tools/{fam.tool} make"
        for pid in sorted(there.keys() - recipes.keys()):
            out.append(f"{family} {pid}: a picture with no recipe: nothing says what it was made from. {redraw} {pid} draws it and writes one")
        for pid in sorted(recipes.keys() - there.keys()):
            out.append(f"{family} {pid}: a recipe with no picture: draw it ({redraw} {pid}), or take its line out of world/registry/pictures/{family}.yaml")
        for pid in sorted(there.keys() & recipes.keys()):
            if recipes[pid]["file"] != bytes_of[pid]:
                out.append(f"{family} {pid}: the picture is not the one its recipe is of (`file`): it was replaced without its recipe. {redraw} {pid} writes both")
            if pid not in inputs:
                out.append(f"{family} {pid}: a picture that nothing describes any more: its card, or the line it was drawn from, is gone")
            elif names := changed(recipes[pid]["fields"], inputs[pid]):
                stale[pid] = (family, names)
    return out, stale


def case(pid: str, names: list[str]) -> str:
    """A stale picture's key in world/registry/debt.yaml: its id and the inputs that changed."""
    return f"{pid} {','.join(names)}"


def errors(world, entities: dict) -> list[str]:
    """Every picture has its recipe and is still what its card says (M316)."""
    out, stale = survey(world, entities)
    return out + debt.settle("picture_stale", {
        case(pid, names): f"{family} {pid}: stale: {', '.join(names)} changed since it was made. Draw it again (python pipeline/tools/"
                          f"{FAMILIES[family].tool} make {pid}), or, if it is still right, say why (python pipeline/tools/pictures.py accept {pid} --because \"…\")"
        for pid, (family, names) in stale.items()})


def before_recipes_in(texts: dict[str, str]) -> set[str]:
    """The pictures recorded as older than their recipes in recipe files given as text ({family: text}): `family/id`.
    The debt class picture_before_recipes has no list of its own: these are its cases, here and in the commit before
    (atlas/debt.py reads that commit's files and holds today's cases to be among them)."""
    out = set()
    for family, text in texts.items():
        for row in text.splitlines():
            pid, sep, body = row.partition(": ")
            if sep and not row.startswith("#") and json.loads(body).get("made") == "before-recipes":
                out.add(f"{family}/{pid}")
    return out


def before_recipes() -> set[str]:
    """Today's cases of picture_before_recipes, from the recipe files."""
    return before_recipes_in({family: (RECIPES / f"{family}.yaml").read_text(encoding="utf-8") for family in FAMILIES})
