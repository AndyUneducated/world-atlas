"""General officers, held to the band of their state's regime and regular strength (M324).

How many generals a state has, and how high its highest rank stands, goes with how many regular troops it has and
with what kind of state it is. Until M324 nothing held it: a state of twenty-five thousand had thirty-three
generals, one of thirty thousand a single major general at the top. What is data, and what reads it:

- **A rung's grade.** A rank ladder (`ranks` on a state's armed forces or a service, world/military) says of each rung
  that stands for a general officer which grade it is (`grade`, schema/enums.json general_grade), whatever the rung
  is called. The name is not read: a Generalmajor, a 少将 and a Brigadeführer are `major_general` because their
  ladders say so, and a title of a force's own is graded by what it stands for. A ladder with no such rung says so
  (`ranks_ungraded: below_general`). A rung may be `personal` (created for one holder) and may have left the ladder
  in a reform (`until`: nobody holds it now, careers before that year may state it).
- **Regular strength.** Each force with none above it says whether it is counted in its state's regular strength
  (`regular`); the state's `nation.military.active` is the sum of those that are. That figure picks the band: a
  militia, a reserve or part-time volunteers do not lift a state into a higher one.
- **A state's regime** (`nation.regime`), and, where its ranks are inflated on purpose, the sentence that says so
  (`nation.military.rank_inflation`, shown on its card); or, for a state the owner has set outside the bands
  altogether (M322), the sentence `nation.military.rank_outside_band`, which must be beyond what inflation allows.
- **The bands** (world/registry/rank-bands.yaml): by regime and regular strength, the lowest and the highest grade
  the state's highest rank may be of, and general officers per thousand regular troops, from which the range of
  their number is computed.

A state's general officers are its living people whose rank is a graded rung of one of its ladders and who do not
say the rank is honorary, former or an enlisted grade (`rank_standing`); a retired general keeps the rank and is
counted. A rank is matched to the longest rung it contains; of two as long, to the one it names first.

    errors(world)         the table, the fields, the ladders, regular strength against `active`, and every state
                          against its band (known debt: rank_out_of_band)
    career_errors(world)  the ranks a career states rise with its years and do not pass the card's rank (in its words,
                          and in an entry's `rank` field, M318: atlas/careers.py holds that field to the ladders)
    word_errors(world)    English text names a rank as the state's own ladder does

All three need only the sources (build.py --check). No state, regime or rank is named here: the families are the
enum's, the grades the ladders', the bands the table's."""
from __future__ import annotations

import math
import re
from functools import lru_cache
from pathlib import Path

import yaml

from . import debt, schema

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "world" / "registry" / "rank-bands.yaml"
REL = "world/registry/rank-bands.yaml"
KEYS = {"large", "ratios", "tops", "families", "inflated", "pyramid_from"}


@lru_cache(maxsize=None)
def table() -> dict:
    return (yaml.safe_load(TABLE.read_text(encoding="utf-8")) or {}) if TABLE.exists() else {}


def grades() -> list[str]:
    """The grades of general officers, lowest first (the order of the enum)."""
    return list(schema.values("general_grade"))


def _whole(n) -> bool:
    return isinstance(n, int) and not isinstance(n, bool)


def _pair(p) -> bool:
    return isinstance(p, list) and len(p) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in p) and 0 <= p[0] <= p[1]


def table_errors() -> list[str]:
    """The table's own form: every regime names a scale of highest grades and a ratio; a scale runs from strength 0
    upward, each band with the lowest and the highest grade (or none) the highest rank may be of, neither falling
    as strength rises; a ratio gives general officers per thousand, for forces below `large` and from it."""
    t, order, out = table(), grades(), []
    if not t:
        return [f"{REL} is missing: the bands of general officers by regime and regular strength (atlas/ranks.py)"]
    if set(t) != KEYS:
        return [f"{REL} gives {', '.join(sorted(KEYS))}, and nothing else"]
    if not (_whole(t["large"]) and t["large"] > 0):
        out.append(f"{REL}: large is the regular strength from which a ratio's `large` pair applies")
    inf = t["inflated"]
    if not (isinstance(inf, dict) and set(inf) == {"top_up", "count_times"} and _whole(inf["top_up"]) and inf["top_up"] >= 1
            and isinstance(inf["count_times"], (int, float)) and inf["count_times"] > 1):
        out.append(f"{REL}: inflated gives top_up (how many grades above its band's highest a state of inflated ranks may go, from 1) and "
                   f"count_times (how many times its band's most general officers it may have, above 1)")
    if t["pyramid_from"] not in order:
        out.append(f"{REL}: pyramid_from is the grade from which no grade has more holders than the one below it, one of {', '.join(order)}")
    ratios = t["ratios"] if isinstance(t["ratios"], dict) else {}
    for name, r in ratios.items():
        if not (isinstance(r, dict) and set(r) == {"usual", "large"} and _pair(r["usual"]) and _pair(r["large"])):
            out.append(f"{REL}: ratios.{name} gives usual and large, each [fewest, most] general officers per thousand regular troops")
    level = lambda g: -1 if g is None else order.index(g)  # noqa: E731
    scales = t["tops"] if isinstance(t["tops"], dict) else {}
    for name, bands in scales.items():
        where = f"{REL}: tops.{name}"
        if not (isinstance(bands, list) and bands):
            out.append(f"{where} is a list of bands, from strength 0")
            continue
        last, floor, top = None, -1, -1
        for i, b in enumerate(bands):
            if not (isinstance(b, dict) and set(b) == {"from", "top"} and isinstance(b["top"], list) and len(b["top"]) == 2
                    and all(g is None or g in order for g in b["top"])):
                out.append(f"{where}[{i}] gives from (the regular strength it starts at) and top ([lowest, highest]: the grades the state's "
                           f"highest rank may be of; null for none)")
                continue
            n, (lo, hi) = b["from"], b["top"]
            if not _whole(n) or (last is None and n != 0) or (last is not None and n <= last):
                out.append(f"{where}[{i}].from is a strength: the first band starts at 0 and each starts above the one before")
            last = n if _whole(n) else last
            if level(lo) > level(hi):
                out.append(f"{where}[{i}].top: the lowest is above the highest")
            elif level(lo) < floor or level(hi) < top:
                out.append(f"{where}[{i}].top is lower than the band before it: neither grade falls as strength rises")
            else:
                floor, top = level(lo), level(hi)
    families = t["families"] if isinstance(t["families"], dict) else {}
    regimes = schema.values("regime")
    for name in sorted(set(families) - set(regimes)):
        out.append(f"{REL}: families.{name} is no regime (schema/enums.json regime)")
    for name in regimes:
        f = families.get(name)
        if not (isinstance(f, dict) and set(f) == {"tops", "ratio"} and f["tops"] in scales and f["ratio"] in ratios):
            out.append(f"{REL}: families.{name} names its scale of highest grades (tops: one of {', '.join(scales) or 'none'}) and its ratio "
                       f"(ratio: one of {', '.join(ratios) or 'none'}): every regime states both")
    return out


def ladders(world) -> dict[str, list[tuple[dict, list[dict]]]]:
    """state → its rank ladders: (the force that gives it, its rungs)."""
    out: dict[str, list[tuple[dict, list[dict]]]] = {}
    for f in world.forces:
        if isinstance(f.get("ranks"), list):
            out.setdefault(f.get("state"), []).append((f, [r for r in f["ranks"] if isinstance(r, dict) and isinstance(r.get("zh"), str)]))
    return out


def stated(world, sid: str) -> tuple[str | None, int | None, dict | None]:
    """(the family of a state's regime, its regular strength, the sentence of its inflated ranks) as its record
    states them."""
    nation = (world.states.get(sid) or {}).get("nation")
    nation = nation if isinstance(nation, dict) else {}
    military = nation.get("military") if isinstance(nation.get("military"), dict) else {}
    active = military.get("active")
    return nation.get("regime"), active if _whole(active) else None, military.get("rank_inflation")


def band(regime: str, strength: int) -> dict | None:
    """What a state of this regime and regular strength is held to: {floor, top (grades or None), generals
    [fewest, most], ratio}. The range is the ratio's, per thousand, on the strength: the fewest rounded down, the most up."""
    t = table()
    family = (t.get("families") or {}).get(regime)
    if not isinstance(family, dict):
        return None
    bands = t["tops"][family["tops"]]
    own = max(i for i, b in enumerate(bands) if b["from"] <= strength)
    lo, hi = t["ratios"][family["ratio"]]["large" if strength >= t["large"] else "usual"]
    floor, top = bands[own]["top"]
    most = math.ceil(hi * strength / 1000) if top is not None else 0
    return {"floor": floor, "top": top, "generals": [math.floor(lo * strength / 1000) if top is not None else 0, most], "ratio": [lo, hi],
            "from": bands[own]["from"]}


def rung_of(rank: str, rungs: dict[str, dict]) -> dict | None:
    """The rung a rank's words name: the longest it contains; of two as long, the one it names first. Words in
    （） explain the rank ("教官（副总教官）" is an 教官), so a name that begins inside them is read only where
    none begins outside; a rung whose own name has them (少将（赤卫队）) begins outside and is read whole."""
    def explained(i: int) -> bool:
        return rank.count("（", 0, i) > rank.count("）", 0, i)
    found = [(explained(rank.index(z)), -len(z), rank.index(z), z) for z in rungs if z in rank]
    return rungs[min(found)[3]] if found else None


def state_rungs(world, sid: str, by_state: dict | None = None) -> dict[str, dict]:
    """A state's rungs by name, over all its ladders (errors holds one name to one grade)."""
    return {r["zh"]: r for _, ladder in (by_state or ladders(world)).get(sid, []) for r in ladder}


def generals(world, sid: str, by_state: dict | None = None) -> dict[str, list[tuple[str, dict]]]:
    """grade → (id, rung) of each of a state's general officers of that grade (see the module's account of who is counted)."""
    rungs = state_rungs(world, sid, by_state)
    out: dict[str, list[tuple[str, dict]]] = {}
    for p in world.person_cards:
        rank = (p.get("rank") or {}).get("zh") if isinstance(p.get("rank"), dict) else None
        if p.get("state") != sid or not rank or p.get("died") or p.get("rank_standing"):
            continue
        rung = rung_of(rank, rungs)
        if rung is not None and rung.get("grade"):
            out.setdefault(rung["grade"], []).append((p.get("id"), rung))
    return out


def errors(world) -> list[str]:
    out = table_errors()
    if out:
        return out
    order, regimes, t = grades(), schema.values("regime"), table()
    level = lambda g: -1 if g is None else order.index(g)  # noqa: E731
    by_state = ladders(world)
    armed = sorted({f.get("state") for f in world.forces if f.get("state") in world.states})
    # regular strength: each top-level force says whether it is counted, no other force does, and `active` is their sum
    for f in world.forces:
        at = f"{f.get('id')} {(f.get('names') or {}).get('zh', '')}"
        if f.get("parent") and "regular" in f:
            out.append(f"{at}: regular is stated by a force with none above it (whether the state's regular strength counts it); this one has a parent")
        elif not f.get("parent") and not isinstance(f.get("regular"), bool):
            out.append(f"{at}: no regular: a force with none above it says whether its people are counted in its state's regular strength "
                       f"(regular: true for standing forces; false for a militia, a reserve, part-time volunteers or a force the state counts apart)")
    out_of_band: dict[str, str] = {}
    for sid in armed:
        d, who = world.states[sid], _name(world, sid)
        regime, active, inflation = stated(world, sid)
        if regime not in regimes:
            out.append(f"{who}: no nation.regime: a state with forces says what family its regime is of, one of {', '.join(regimes)} "
                       f"(schema/enums.json regime; on its record in {d.get('_source')})")
        tops = [f for f in world.forces if f.get("state") == sid and not f.get("parent")]
        regular = sum(f["strength"] for f in tops if f.get("regular") is True and _whole(f.get("strength")))
        if all(isinstance(f.get("regular"), bool) for f in tops) and active != regular:
            out.append(f"{who}: nation.military.active is {active if active is None else format(active, ',')}, and its forces that say regular: true "
                       f"are {regular:,} strong together ({', '.join(f['names']['zh'] for f in tops if f.get('regular')) or 'none of them'}): the "
                       f"regular strength is theirs. Correct the figure on the state's record, or which forces are regular")
        rungs: dict[str, dict] = {}
        for f, ladder in by_state.get(sid, []):
            at = f"{f.get('id')} {(f.get('names') or {}).get('zh', '')}"
            now = [r for r in ladder if "until" not in r]
            marks = [r.get("grade") for r in now]
            got = [g for g in marks if g]
            if bool(got) == ("ranks_ungraded" in f):
                out.append(f"{at}: its ladder has " + ("graded rungs and says ranks_ungraded: one of the two" if got else
                           "no graded rung: write grade: on each rung that stands for a general officer's grade, whatever it is called "
                           "(schema/enums.json general_grade), or say that it has none (ranks_ungraded: below_general)"))
            first = next((i for i, g in enumerate(marks) if g), len(marks))
            tail = marks[first:]
            if any(g is None for g in tail) or any(level(a) > level(b) for a, b in zip(tail, tail[1:]) if a and b):
                out.append(f"{at}: ranks: from the first graded rung up every rung is graded, and no grade is lower than the one before it "
                           f"(the ladder runs from the lowest rank to the highest; a rung a reform took off says `until`)")
            for r in ladder:
                if r.get("personal") and not r.get("grade"):
                    out.append(f"{at}: ranks: {r['zh']} is personal and has no grade: a rank created for one holder says what it stands for")
                if "until" in r and r.get("personal"):
                    out.append(f"{at}: ranks: {r['zh']} is personal and has an `until`: one of the two")
                if r["zh"] in rungs and (rungs[r["zh"]].get("grade"), "until" in rungs[r["zh"]]) != (r.get("grade"), "until" in r):
                    out.append(f"{who}: the rung {r['zh']} is graded or dated differently on two ladders of the state: a rank is matched to its "
                               f"rung by name, so one name bears one grade (name the service in the rung: 海军少将, 卫队准将)")
                rungs.setdefault(r["zh"], r)
        if inflation is not None and not (isinstance(inflation, dict) and all(isinstance(inflation.get(k), str) and inflation[k].strip() for k in ("zh", "en"))):
            out.append(f"{who}: nation.military.rank_inflation is the sentence that says its ranks are inflated (zh, en)")
        # M322: a state the owner has set outside the bands (a leader's state whose ranks are gifts of the leader, far
        # beyond what rank_inflation allows) says so in a sentence of its own, shown on its card; it is then held to
        # neither the highest rank nor the number, and it cannot be claimed idly: it must pass what inflation allows
        military = ((d.get("nation") or {}).get("military") or {}) if isinstance(d.get("nation"), dict) else {}
        outside = military.get("rank_outside_band") if isinstance(military, dict) else None
        if outside is not None and not (isinstance(outside, dict) and all(isinstance(outside.get(k), str) and outside[k].strip() for k in ("zh", "en"))):
            out.append(f"{who}: nation.military.rank_outside_band is the sentence that says its ranks stand outside the bands (zh, en)")
        if outside is not None and inflation is not None:
            out.append(f"{who}: nation.military says both rank_inflation and rank_outside_band: one of the two")
        held = band(regime, active) if regime in regimes and active is not None else None
        if held is None:
            continue
        got = generals(world, sid, by_state)
        # nobody holds a rung a reform took off; a personal rank has one holder
        for p in world.person_cards:
            rank = (p.get("rank") or {}).get("zh") if isinstance(p.get("rank"), dict) else None
            if p.get("state") == sid and rank and not p.get("died") and not p.get("rank_standing") and "until" in (rung_of(rank, rungs) or {}):
                out.append(f"{p.get('id')}: holds {rung_of(rank, rungs)['zh']}, which left the ladders of {who} in {rung_of(rank, rungs)['until']}: "
                           f"a living officer bears a rank of today's ladder (or says rank_standing: former)")
        for g, people in got.items():
            for zh in sorted({r["zh"] for _, r in people if r.get("personal")}):
                n = [i for i, r in people if r["zh"] == zh]
                if len(n) > 1:
                    out.append(f"{who}: {len(n)} people hold {zh} ({', '.join(sorted(n))}), a personal rank: it was created for one holder")
        count = sum(len(v) for v in got.values())
        top = max((level(g) for g, people in got.items() if any(not r.get("personal") for _, r in people)), default=-1)
        lo, hi = held["generals"]
        named = lambda i: "below general" if i < 0 else order[i]  # noqa: E731
        frm = (f"{who}: {active:,} regular troops (nation.military.active), regime {regime}: band {named(level(held['floor']))} to "
               f"{named(level(held['top']))} at the top and {lo}–{hi} general officers ({held['ratio'][0]}–{held['ratio'][1]} per thousand)")
        fix = f"({REL}; docs/military.md「将官和兵力」)"
        ceiling, most = level(held["top"]), hi
        if inflation is not None:
            if count <= hi and top <= level(held["top"]):
                out.append(f"{frm}; it has {count} and its highest rank is {named(top)}: within its band, so nation.military.rank_inflation "
                           f"says nothing true of it: take the sentence out {fix}")
            ceiling = min(level(held["top"]) + t["inflated"]["top_up"], len(order) - 1) if held["top"] is not None else -1
            most = math.ceil(hi * t["inflated"]["count_times"])
        said = "; its ranks are inflated, so up to " + f"{named(ceiling)} and {most}" if inflation is not None else ""
        if outside is not None:
            roof = min(level(held["top"]) + t["inflated"]["top_up"], len(order) - 1) if held["top"] is not None else -1
            if top <= roof and count <= math.ceil(hi * t["inflated"]["count_times"]):
                out.append(f"{frm}; it has {count} and its highest rank is {named(top)}: within what a state of inflated ranks may have, so "
                           f"nation.military.rank_outside_band says nothing true of it: say rank_inflation, or take the sentence out {fix}")
        elif top > ceiling:
            over = sorted(i for g, people in got.items() if level(g) > ceiling for i, r in people if not r.get("personal"))
            out_of_band[f"{sid} top"] = (f"{frm}{said}; {len(over)} of its people hold a higher rank ({', '.join(over[:5])}{' …' if len(over) > 5 else ''}: "
                                         f"{named(top)}): lower the rank, or, where the state's ranks are inflated on purpose, say so in "
                                         f"nation.military.rank_inflation {fix}")
        elif top < level(held["floor"]):
            out_of_band[f"{sid} top"] = (f"{frm}; its highest rank is {named(top)}, too low for its strength: the officer at the head of its forces "
                                         f"bears a rank of grade {named(level(held['floor']))} or {named(level(held['top']))} {fix}")
        if outside is None and not lo <= count <= most:
            out_of_band[f"{sid} count"] = (f"{frm}{said}; it has {count}: " + (f"too many; lower ranks, or say that its ranks are inflated {fix}" if count > most else
                                           f"too few: the officers in its general officers' posts (commanders of its services, districts and "
                                           f"brigades, chiefs of staff) bear the ranks of those posts {fix}"))
        # from `pyramid_from` up, no grade has more holders than the nearest grade below it that the state's ladders have
        have = sorted({r["grade"] for r in rungs.values() if r.get("grade") and "until" not in r}, key=order.index)
        for below, g in zip(have, have[1:]):
            if order.index(g) >= order.index(t["pyramid_from"]) and len(got.get(g, [])) > len(got.get(below, [])):
                out_of_band[f"{sid} pyramid"] = (f"{who}: {len(got[g])} hold a rank of grade {g} and {len(got.get(below, []))} one of {below}, the grade "
                                                 f"below it on its ladders: from {t['pyramid_from']} up, no grade has more holders than the one below")
    return out + debt.settle("rank_out_of_band", out_of_band)


def _name(world, sid: str) -> str:
    return f"{sid} {((world.states.get(sid) or {}).get('names') or {}).get('zh', '')}".strip()


# ---------------------------------------------------------------- the ranks a career states

HAN = r"[\u4e00-\u9fff]"


def stated_ranks(text: str, start: int, names: list[str]) -> list[tuple[int, str]]:
    """(year, rung) for each rank a career entry's Chinese text states of the person: 「2041 年晋少将」, 「晋升上校」,
    「授少尉」, and a rank alone in brackets after a post (「营长（少校）」, 「（上校，2038 年晋准将）」). An entry's own year
    is the year of a rank it gives no year for. Other wordings are not seen (docs/military.md says so)."""
    rung = "(?:" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + ")"
    out = []
    for m in re.finditer(rf"(?:(\d{{4}}) 年)?(?:晋升为|晋升|晋|授予|授|升为)(?:{HAN}{{0,4}}?)({rung})(?!{HAN}*(?:衔的|待遇))", text):
        out.append((int(m.group(1)) if m.group(1) else start, m.group(2)))
    for m in re.finditer(rf"（(?:{HAN}{{0,3}}?)({rung})[，；）]", text):
        out.append((start, m.group(1)))
    return out


FALLS = ("removed", "detained")  # between two ranks a career states, what lets the later be the lower (atlas/careers.py rule 11)


def career_errors(world) -> list[str]:
    """The general officers' ranks a person's career states rise with the years, none of them is above the rank on
    the card, and a career that states such ranks states the card's too: the card's rank is reached in it. Read
    from the Chinese text of the career, to hold two things the author wrote to each other, the entries and `rank`;
    and from the `rank` field of an entry (M318). A general can be reduced: a rank an entry states as a field may
    be below the one before where that entry is a post whose `step` is `down`, or a `removed` or a `detained`
    stands between the two (the same rule as atlas/careers.py holds every rank to); the card's rank is then the
    last the career states, not the highest. A fall said only in words is not let through.
    Only graded rungs are read (a rung a reform took off the ladder among them: its `until` keeps its grade
    known); ranks below general, and honorary, former and enlisted ranks, are left alone. Known debt:
    career_rank_order (careers written before M324; docs/debt/ranks.md)."""
    order, by_state = grades(), ladders(world)
    failing: dict[str, str] = {}
    graded = {sid: {z: order.index(r["grade"]) for z, r in state_rungs(world, sid, by_state).items() if r.get("grade") in order} for sid in by_state}
    for p in world.person_cards:
        sid, rank = p.get("state"), (p.get("rank") or {}).get("zh") if isinstance(p.get("rank"), dict) else None
        if not rank or p.get("rank_standing") or not graded.get(sid):
            continue
        own = rung_of(rank, state_rungs(world, sid, by_state))
        top = graded[sid].get(own["zh"], -1) if own else -1
        career = [c for c in p.get("career") or [] if isinstance(c, dict)]
        seen: list[tuple[int, int, str, int, bool]] = []  # year, grade, rung, the entry's place, stated as a field
        for i, c in enumerate(career):
            m = re.match(r"(\d{4})", str(c.get("when", "")))
            if m and isinstance(c.get("zh"), str):  # a rank the words give that is the entry's own `rank` is read once, as the field
                seen += [(year, graded[sid][z], z, i, False) for year, z in stated_ranks(c["zh"], int(m.group(1)), list(graded[sid])) if z != c.get("rank")]
            # M318: an entry may state the rank reached as a field (`rank`, a rung's exact name: atlas/careers.py holds
            # it to the ladders); it is read with the ranks the words state
            if m and c.get("rank") in graded[sid]:
                seen.append((int(m.group(1)), graded[sid][c["rank"]], c["rank"], i, True))
        if not seen:
            continue
        seen.sort(key=lambda x: (x[0], x[3]))
        fell = False
        # reduced below general officer: the last `rank` the career states is no graded rung, on a post that is `down` or
        # after a removal (atlas/careers.py holds that rank to the card's, rule 12): the generals' ranks before it stand
        ranked = [i for i, c in enumerate(career) if c.get("rank")]
        if ranked and seen and ranked[-1] > seen[-1][3] and career[ranked[-1]].get("rank") not in graded[sid] and (
                career[ranked[-1]].get("step") == "down" or any(c.get("kind") in FALLS for c in career[seen[-1][3] + 1:ranked[-1]])):
            continue
        for (y1, n1, z1, i1, _), (y2, n2, z2, i2, field) in zip(seen, seen[1:]):
            if n2 < n1 and (y2 > y1 or (y2 == y1 and i2 > i1 and field)):
                if field and (career[i2].get("step") == "down" or any(c.get("kind") in FALLS for c in career[i1 + 1:i2])):
                    fell = True
                    continue
                failing[f"{p['id']} order"] = (f"{p['id']}: its career states {z1} in {y1} and {z2}, a lower rank, in {y2}: the ranks a career states "
                                              f"rise with the years, unless the later is the `rank` of a post whose step is down or follows a removal "
                                              f"(docs/military.md「将官和兵力」)")
                break
        high = seen[-1] if fell else max(seen, key=lambda x: x[1])
        if high[1] > top:
            failing[f"{p['id']} above"] = (f"{p['id']}: its career states {high[2]} ({high[0]}), above the card's rank {rank}: the card's rank is the "
                                          f"highest its career reaches")
        elif high[1] < top:
            failing[f"{p['id']} end"] = (f"{p['id']}: its career states ranks up to {high[2]} and the card's rank is {rank}: a career that states its "
                                        f"general officers' ranks says when the card's rank was reached")
    return debt.settle("career_rank_order", failing)


# ---------------------------------------------------------------- English text names a rank as the state's ladder does

# rank words that are also ordinary words or posts: text is not held to the ladder for these alone (a ship's captain, a
# brigade's commander, "the generals"); the check says so in its account of what it cannot see
ORDINARY = ("general", "major", "captain", "commander", "lieutenant", "admiral", "marshal", "private", "leader", "section leader", "chief", "guard", "inspector",
            "commissioner")


COMMON = 3  # an English name is "another state's" where the ladders of at least this many states give it to the rung


def _plain(en: str) -> str:
    return re.sub(r"\s*\(.*?\)", "", en).strip().lower().replace("-", " ")


def foreign_words(world) -> dict[str, dict[str, str]]:
    """ladder (its force's id) → {an English rank name that other states' ladders commonly give one of its rungs: the
    ladder's own English name of that rung}. Only where the ladder has the rung (the same Chinese name) under another
    English name, the common name is no part of any rung's name on any ladder of its state, at least COMMON states
    give the rung that name, and it is no ordinary word: an officer of a ladder whose 上校 is `Oberst` is not written
    of as a `colonel`."""
    by_state = ladders(world)
    elsewhere: dict[str, dict[str, set[str]]] = {}
    for sid, lads in by_state.items():
        for _, ladder in lads:
            for r in ladder:
                if isinstance(r.get("en"), str):
                    elsewhere.setdefault(r["zh"], {}).setdefault(_plain(r["en"]), set()).add(sid)
    out: dict[str, dict[str, str]] = {}
    for sid, lads in by_state.items():
        mine = " | ".join(_plain(r["en"]) for _, ladder in lads for r in ladder if isinstance(r.get("en"), str))
        for f, ladder in lads:
            for r in ladder:
                for word, states in elsewhere.get(r["zh"], {}).items():
                    if (isinstance(r.get("en"), str) and word and len(states) >= COMMON and word != _plain(r["en"]) and word not in ORDINARY
                            and not re.search(rf"(?<![a-z]){re.escape(word)}(?![a-z])", mine)):
                        out.setdefault(f["id"], {})[word] = r["en"]
    return out


def word_errors(world) -> list[str]:
    """A person card's English career and notes do not call a rank by the name other states' ladders commonly give it
    where the ladder the card's own rank stands on has its own name for the rung (foreign_words). What it cannot see: the ordinary words
    (ORDINARY: a ship's captain, a brigade's commander, "the generals"); a name fewer than COMMON states use; a rank
    of another state's service that the text rightly names (it is then worded another way, or the card is listed);
    and text outside person cards. Known debt: rank_word_foreign (cards written before M324 in states whose ladders
    have always had their own English names; docs/debt/ranks.md)."""
    words, by_state = foreign_words(world), ladders(world)
    failing = {}
    for p in world.person_cards:
        rank = (p.get("rank") or {}).get("zh") if isinstance(p.get("rank"), dict) else None
        # M322: an officer another state lends (the card's rank names that state's force in its brackets: 「大校（中国人民解放军）」
        # in a trust territory's multinational force) is held to the ladders of the state that sent him, whose ranks he bears
        lent = re.findall(r"（(.*?)）", rank or "")
        home = next((sid for sid, lads in by_state.items() if sid != p.get("state")
                     and any((f.get("names") or {}).get("zh") in lent for f, _ in lads)), p.get("state"))
        own = rung_of(rank, state_rungs(world, home, by_state)) if rank else None
        # the ladders the card's rank stands on: text is held to their names (an officer's earlier service under
        # another ladder of the state, or abroad, is not this check's to judge)
        mine = {w: en for f, ladder in by_state.get(home, []) if own and any(r["zh"] == own["zh"] for r in ladder)
                for w, en in words.get(f["id"], {}).items()}
        if not mine:
            continue
        pat = re.compile(r"(?<![A-Za-z])(" + "|".join(re.escape(w).replace(r"\ ", "[ -]") for w in sorted(mine, key=len, reverse=True)) + r")(?![A-Za-z])", re.I)
        # M322: an entry that begins before the card's state was founded tells service under the state before it (a
        # commission of 2009 in the United Republic's army, on the card of an officer of a state of 2017): its ranks are
        # that army's and are not held to this ladder
        founded = (world.states.get(p.get("state")) or {}).get("founded")
        def before(c) -> bool:
            m = re.match(r"(\d{4})", str(c.get("when", "")))
            return bool(m) and _whole(founded) and int(m.group(1)) < founded
        texts = [(f"career {c.get('when')}", c.get("en")) for c in p.get("career") or [] if isinstance(c, dict) and not before(c)]
        texts.append(("notes", (p.get("notes") or {}).get("en") if isinstance(p.get("notes"), dict) else None))
        hits = [(at, m.group(1)) for at, s in texts if isinstance(s, str) for m in pat.finditer(s)]
        if hits:
            at, w = hits[0]
            failing[str(p.get("id"))] = (f"{p.get('id')} {at}: English text says {w!r}; its state's ladder calls that rung {mine[w.lower().replace('-', ' ')]!r}"
                                         + (f" ({len(hits)} places on this card)" if len(hits) > 1 else "") + ": name a rank as the state's ladder does")
    return debt.settle("rank_word_foreign", failing)
