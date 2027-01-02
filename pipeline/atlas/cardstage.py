"""The cards and write stages of the pipeline (M316, atlas/pipeline.py): everything a build does after the map, in
one list. A full build, --text and --lint all run these steps, from the map stage's intermediate (atlas/mapstage.py),
never from the last entities.json: so nothing has to be cleared or undone first, and what a step leaves on a card is
exactly what the sources and the steps before it give.

Each step says what it may write: the card keys it may put on or take off a card that was there before it, and the
kinds of card it makes (`kind:…`). pipeline.hold_writes holds every run to it.

`run` is the one driver. dry: the steps write their files into a temporary folder (insignia) or are left out (the
thumbnails), and the write stage, when asked for, writes there too: --lint, and verify.py's check that a second run
from the same map gives the same bytes."""
from __future__ import annotations

import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from . import belong, common, companies, conflicts, economy, figures, insignia, mapstage, military, orders, people, pipeline, plates, politics, schema, thumbs, traits
from .common import OUT, log, warn
from .mapstage import BUILD_ONLY_KEYS, base_entities
from .pipeline import Have, step, steps
from .world import TEXT_KEYS, World

WARNINGS_FILE = "warnings.json"
# source keys the build rewrites (a person drawn for a head, a line's stops and technology as built): every other key
# of a source record that is a field of the card reaches entities.json as written (a kind's inputs, which the build
# takes in and does not pass on, are left out by slim)
SOURCE_KEYS_REWRITTEN = ("head", "nation", "tech", "via")


class Build:
    """What the steps pass along: the world, the sources' own cards, the cards being built, and where files go."""

    def __init__(self, world: World, stored: dict | None, dry: bool, folder: Path | None = None):
        self.world, self.map, self.dry = world, stored, dry
        self.public = folder if dry else OUT.parent  # public/: insignia, thumbnails
        self.out = folder / "data" if dry else OUT   # public/data
        self.base = base_entities(world)
        self.cards: dict = stored["cards"]
        self.problems: list[str] = []  # what stops the build before anything is written

    def layer(self, name: str) -> list:
        """A layer's features as the map stage wrote them to public/data. The layers the cards stage reads are never
        packed away by tiles.py; one that is not there is not this map's output, and nothing stands in for it."""
        src = OUT / f"{name}.geojson"
        if not src.exists():
            raise SystemExit(f"build stopped: public/data/{name}.geojson is not there: the map's layers are gone; run python pipeline/build.py")
        return json.loads(src.read_text(encoding="utf-8"))["features"]


def slim(e: dict) -> dict:
    """An entity as the site reads it: without the keys only the build reads (each kind's `inputs`). Every other key
    of a card is written on every card alike."""
    return {k: v for k, v in e.items() if k not in BUILD_ONLY_KEYS}


# ---- the cards stage --------------------------------------------------------------------------------------------------

@step("cards", reads=("sources", "map"), writes=("cards", *TEXT_KEYS))
def text(b: Build) -> None:
    """Card text from the sources onto the cards: the map stage is built without it. A generated metro line takes
    its text from its record in the generator (World.generated_text)."""
    for eid, e in b.base.items():
        for k in TEXT_KEYS:
            if k in e:
                b.cards[eid][k] = e[k]
    for eid, written in b.world.generated_text().items():
        if eid in b.cards:
            b.cards[eid].update(written)


@step("cards", reads=("sources", "cards"), writes=("cards", "member_nations", "population", "area_km2", "stats", "bbox", "center"))
def states(b: Build) -> None:
    """A bloc spans its member nations and a state that is not on the map its territories, so they open on the
    map; a bloc lists its members and such a state the nations it backs (nation.backers), and its density is from
    its national figures."""
    world, entities = b.world, b.cards

    def union(ids):
        boxes = [entities[i]["bbox"] for i in ids if entities.get(i, {}).get("bbox")]
        return [min(x[0] for x in boxes), min(x[1] for x in boxes), max(x[2] for x in boxes), max(x[3] for x in boxes)] if boxes else None

    nations = {sid: s["nation"] for sid, s in world.states.items() if sid in world.divisions}
    for bid, bloc in world.blocs.items():
        members = sorted((n for n, v in nations.items() if v.get("bloc") == bid), key=lambda n: world.divisions[n]["codes"]["numeric"])
        entities[bid].update({"member_nations": members,
                              "population": sum(world.divisions[n].get("population", 0) for n in members)})
        if "nation" in bloc and members:  # M278: a union is shown as a state is, with its land
            area = sum(world.divisions[n].get("area_km2", 0) for n in members)
            entities[bid]["area_km2"] = area
            entities[bid]["stats"] = {"density_per_km2": round(entities[bid]["population"] / area, 1)}
        if box := union(members):
            entities[bid]["bbox"] = box
            entities[bid]["center"] = [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]
    for cid, c in world.off_map_states().items():
        backed = sorted(n for n, v in nations.items() if cid in v.get("backers", []))
        if backed:
            entities[cid]["member_nations"] = backed
        if box := union([did for did, d in world.divisions.items() if d.get("parent") == cid]):
            entities[cid]["bbox"] = box
            entities[cid]["center"] = [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]
        entities[cid].setdefault("stats", {})["density_per_km2"] = round(c["population"] / c["area_km2"], 1)


@step("cards", reads=("sources", "cards"), writes=("cards", "economy", "demographics", "population", "traits"))
def economies(b: Build) -> None:
    economy.annotate(b.world, b.cards)


@step("cards", reads=("sources", "cards"), writes=("cards", "offices", "government", "legislature", "council", "election", "member_parties", "membership", "center", "bbox", "nation", "kind:party", "kind:organization"))
def elections(b: Build) -> None:
    politics.annotate(b.world, b.cards)


@step("cards", reads=("sources", "pictures", "cards"), writes=("cards", "company", "companies", "operated_by", "logo", "logo_mark"))
def firms(b: Build) -> None:
    for msg in companies.annotate(b.world, b.cards):  # M300
        warn(msg)


@step("cards", reads=("sources", "cards"), writes=("cards", "plates", "plate", "plate_sample"))
def licence_plates(b: Build) -> None:
    plates.annotate(b.world, b.cards)


@step("cards", reads=("sources", "cards"), writes=("cards", "garrisons", "nation", "kind:force"))  # nation: each listed force's branches (M324)
def forces(b: Build) -> None:
    for msg in military.annotate(b.world, b.cards):
        warn(msg)


# a person is put on every seat that names them: the seats' keys change their values (schema/kinds/*.json `seats`)
@step("cards", reads=("sources", "pictures", "cards"),
      writes=("cards", "kind:person", "branches", "council", "departments", "force", "government", "head", "leader", "leadership", "legislature",
              "nation", "officers", "offices", "offices_held", "organs", "second"))
def persons(b: Build) -> None:
    # M318: a career names a war by its link, and the conflicts' cards are made by a later step
    people.REGISTERED.update(str(c.get("id")) for c in conflicts.load() if isinstance(c, dict))
    for msg in people.annotate(b.world, b.cards):
        warn(msg)


@step("cards", reads=("sources", "pictures", "cards"), writes=("cards", "kind:order", "force", "person"))  # each honour's sentence on its holder
def honours(b: Build) -> None:
    for msg in orders.annotate(b.world, b.cards):
        warn(msg)


@step("cards", reads=("sources", "cards"), writes=("cards", "image"), dry="temp")
def badges(b: Build) -> None:
    """M266: each force's insignia, public/insignia/<id>.svg, drawn from its card on every run."""
    for msg in insignia.build(b.cards, b.public, b.world.forces):
        warn(msg)


@step("cards", reads=("sources", "pictures", "cards"), writes=("cards", "kind:conflict", "nation"))  # a state's wars link their cards
def wars(b: Build) -> None:
    for msg in conflicts.annotate(b.cards):  # M268
        warn(msg)


@step("cards", reads=("pictures", "cards"), writes=("cards", "image"))
def wonder_pictures(b: Build) -> None:
    conflicts.wonder_pictures(b.cards)  # M308


@step("cards", reads=("sources", "layers", "cards"), writes=("cards", "state", "spans", "ancestors"))
def belonging(b: Build) -> None:
    """M312: where each card belongs (atlas/belong.py): on the layers the map stage wrote."""
    b.problems += belong.settle(b.world, b.cards, b.layer)
    belong.annotate(b.world, b.cards)


@step("cards", reads=("sources", "cards"), writes=("cards", "force", *TEXT_KEYS))  # it fills the tokens of any text (M324: a force's own texts too, its equipment line)
def figures_in_text(b: Build) -> None:
    """M314: the figures and records card text names with {{tokens}} are filled in from the fields (atlas/figures.py),
    once every card exists and each knows where it belongs. A token that cannot be filled stops the build."""
    b.problems += figures.fill(b.cards, b.world)


@step("cards", reads=("pictures", "cards"), writes=("cards",), dry="skip")
def thumbnails(b: Build) -> None:
    """M312: public/portraits/thumb/<id>.webp, the small portrait the lists show."""
    log(f"{thumbs.build(b.cards, b.public)} portrait thumbnails drawn")


@step("cards", reads=("sources", "layers", "cards"), writes=("cards", "ward"))
def wards(b: Build) -> None:
    """M247: each place in a state's city with wards (M238) names the ward it stands in (`ward`), from the ward shapes
    in divisions.geojson, so its card's chain of divisions reaches its district or county."""
    from shapely.geometry import Point, shape  # noqa: PLC0415
    world, found = b.world, {}
    for f in b.layer("divisions"):
        did = (f.get("properties") or {}).get("id")
        if did and world.is_ward(did) and f.get("geometry"):
            found.setdefault(world.divisions[did]["parent"], []).append((did, shape(f["geometry"])))
    n = 0
    for e in b.cards.values():
        if e.get("kind") != "place":
            continue
        at = next((a for a in e.get("ancestors") or [] if a in found), None)
        if not at or not e.get("center"):
            continue
        pt = Point(e["center"])
        e["ward"] = next((did for did, g in found[at] if g.contains(pt)), None) or min(found[at], key=lambda w: w[1].distance(pt))[0]
        n += 1
    log(f"{n} places placed in their wards")


# ---- the write stage --------------------------------------------------------------------------------------------------

def entities_json(cards: dict) -> str:
    """entities.json: each card as slim() leaves it, its keys in the order of its kind's definition (then any other
    by name), the cards in the order of their ids. The bytes do not depend on the order steps made things in."""
    orders_ = {k: schema.key_order(k) for k in schema.kinds()}

    def ordered(e: dict) -> dict:
        place = orders_.get(e.get("kind"), {})
        return {k: e[k] for k in sorted(e, key=lambda k: (place.get(k, len(place)), k))}
    return json.dumps({eid: ordered(slim(cards[eid])) for eid in sorted(cards)}, ensure_ascii=False, separators=(",", ":"))


@step("write", reads=("cards",), writes=("output",))
def write_entities(b: Build) -> None:
    tmp = b.out / "entities.json.tmp"  # written whole, then swapped in: a failure leaves the last good file
    tmp.write_text(entities_json(b.cards), encoding="utf-8")
    tmp.replace(b.out / "entities.json")


@step("write", reads=("layers", "cards"), writes=("output",))
def write_zones(b: Build) -> None:
    log(f"{military.write_zones(b.cards, b.out, b.layer('divisions'))} defence zones")


@step("write", reads=("sources", "map", "cards"), writes=("output",))
def write_manifest(b: Build) -> None:
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "planet": b.world.planet,
        "regions": traits.write_regions(b.world, b.cards, b.map["regions"]),  # with each region's traits (M315): key, names, states
        "dem": b.map["dem"],
        "layers": b.map["layers"],
    }
    if tiles := mapstage.packed():  # tiles.py has packed this map's display layers: the site reads them from its archive
        manifest["tiles"] = tiles
    (b.out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


@step("write", reads=("map", "cards"), writes=("output",))
def write_warnings(b: Build) -> None:
    """Every warning of this build: the regions' and the merge's (kept with the map), and the cards stage's."""
    found = b.map["warnings"] + [{"region": "", "message": m} for m in common.WARNINGS]
    (b.out / WARNINGS_FILE).write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")


# ---- the driver -------------------------------------------------------------------------------------------------------

def have(b: Build, artifacts: tuple[str, ...]) -> Have:
    return Have(frozenset(artifacts), world=b.world, cards=b.cards, base=b.base, out=b.out)


def unmapped(world: World, stored: dict) -> list[str]:
    """The cards of the sources that the stored map does not have (a place, a line, a division written since it was
    made). The cards stage has no place on the map for them: no mode runs it on a map that lacks any."""
    return sorted(base_entities(world).keys() - stored["cards"].keys())


def run(world: World, stored: dict, *, dry: bool, write: bool, folder: Path | None = None, checked: bool = True) -> Build:
    """The cards stage on the stored map, the checks of the cards, and (write) the write stage.
    Not dry: any problem stops the run before a file of public/data is touched. Dry: problems are gathered in
    Build.problems with the warnings (common.WARNINGS), and files go under `folder`.
    checked=False (a dry run only): the steps and the write stage without the table's checks of the cards, for a
    caller that wants the bytes and runs those checks itself (verify.py's second run, M326: it runs every row of the
    table on the files as written, and ran them all a second time here for nothing). What the steps themselves
    refuse (a write a step does not declare, a card that belongs nowhere, a token that cannot be filled) is still
    gathered in Build.problems."""
    if not checked and not dry:
        raise ValueError("cardstage.run: only a dry run may leave the checks of the cards out; a build that writes public/data runs them")
    from . import checks  # noqa: PLC0415, F401  (registers the table)
    b = Build(world, stored, dry, folder)
    common.WARNINGS.clear()
    if lacking := sorted(b.base.keys() - b.cards.keys()):
        raise SystemExit(f"build stopped: {len(lacking)} cards of the sources are not in the map (first: {lacking[0]}): run python pipeline/build.py")
    if dry:
        (folder / "data").mkdir(parents=True, exist_ok=True)
    before = pipeline.snapshot(b.cards)
    for s in steps("cards"):
        if dry and s.dry == "skip":
            continue
        s.run(b)
        beyond, before = pipeline.hold_writes(s, before, b.cards)
        b.problems += beyond
        if b.problems and not dry:
            for msg in b.problems:
                warn(msg)
            raise SystemExit(f"build stopped at step {s.name}: {len(b.problems)} problems (WARN above)")
    found = pipeline.problems(have(b, ("sources", "pictures", "cards")), holds=("build", "publish") if dry and not write else ("build",), of="cards") if checked else []
    b.problems += found
    if found and not dry:
        for msg in found:
            warn(msg)
        raise SystemExit(f"build stopped: {len(found)} problems in the cards (WARN above); nothing was written")
    if write:
        for s in steps("write"):
            s.run(b)
    return b


def dry_run(world: World, stored: dict, write: bool = False, checked: bool = True) -> tuple[Build, Path]:
    """`run` as a dry run in a fresh temporary folder (the caller removes it)."""
    folder = Path(tempfile.mkdtemp(prefix="atlas-dry-"))
    return run(world, stored, dry=True, write=write, folder=folder, checked=checked), folder
