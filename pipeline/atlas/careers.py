"""A career is a list of records (M318): what each entry is, the rules every typed career passes, and the mix a state holds.

Until M318 a career was a list of dated sentences. Now each entry says what it is (`kind`, schema/enums.json
career_kind), and where the kind calls for them how a post stands to the one before (`step`), its line of work (`line`,
each in one sector), centre or local (`tier`), the host abroad (`abroad`), the card of the body (`body`) and the rank
reached (`rank`, a rung of a rank ladder: atlas/ranks.py). docs/people-research.md 第六节 is the same account for
writers.

    table()                         world/people/careers.yaml: the measures, each family's bands, the conditions
    file_errors(world)              that table's own form (build.py --check)
    untyped(show)                   the ids of the people whose career has an entry without a kind: counted debt
                                    (atlas/debt.py COUNTED career_untyped; docs/debt/careers.md)
    career_errors(world, cards)     rules 1–20, on every typed career (a kind on every entry)
    founding_errors(world)          no post starts before its body was founded (known debt: post_before_founded)
    join_errors(world)              nobody's party line has them join a party before it was founded
    seat_errors(world, cards)       where a card seats one person under a title, nobody else holds it at the same time
    example_errors(world)           the entries the documents show writers pass the rules
    war_name_errors(world)          a conflict's English name carries no article
    commander_errors(world)         a conflict's commanders were of age in its years
    succession_errors(world)        a seat's former holders' closed posts follow in the list's order (rule 21)
    share_errors(world, cards)      each state's shares, and its median length, within its family's bands
    reach_errors(world, cards)      every band can be met from the facts a writer may not change (FORCED)
    quotas(world, cards, state, lanes)  the counts each writer of a state must hit (pipeline/tools/people.py quota)

A career is **typed** when every entry has a kind; only typed careers are held to the rules and counted in the
shares, so a state nobody has rewritten holds nothing, with no switch and no list. The family is the state's regime
(`nation.regime`; a territory that governs itself: `regime`), read through traits.regime_of: no state, family or id is
named here. The shares are computed from the fields; nobody writes that a career is varied.

What the rules do not see (said in docs/people-research.md too): a rank or a war mentioned only in prose about someone
else; a unit without a card; whether a `leap` was really out of turn; whether two people in one unlinked unit agree."""
from __future__ import annotations

import math
import re
from functools import lru_cache
from pathlib import Path
from statistics import median

import yaml

from . import debt, filing, ranks, schema, traits

ROOT = Path(__file__).resolve().parents[2]
REL = "world/people/careers.yaml"
TABLE = ROOT / REL
NOW_WORD = "今"
DATE = r"\d{4}(?:\.(?:0[1-9]|1[0-2]))?"
WHEN = re.compile(rf"^({DATE})(?:–({DATE}|{NOW_WORD}))?$")
LINK = re.compile(r"\[\[(" + schema.ids()["loose"] + r")\]\]")
POPULATIONS = ("forces", "civil", "elected")
AGE_BANDS = (("to_29", 0, 29), ("to_39", 30, 39), ("to_59", 40, 59), ("from_60", 60, 999))  # rule 19's; a median's are the last three
MEDIAN_BANDS = (("to_39", 0, 39), ("to_59", 40, 59), ("from_60", 60, 999))
LONG_POST = 9        # a post held this many years is long (the measure `plateau`)
SHARED = 1           # two full posts may share this many years (a handover); beyond it one of them is a side post
HOLE = 2             # this many calendar years in a row covered by no entry is a hole
HELD_FROM = 3        # a band is held where it stands for at least this many people
MEDIAN_FROM = 10     # a median is held over at least this many people
POST_ZH = 20         # the median length of a person's post entries, in characters of the zh text, at least
ENTRY_ZH = 8         # no entry that is a span of the person's time is shorter than this
TURN_ZH = 4          # and no dated turn shorter than this (「加入[[pty_…]]」 says all there is to say)
SENIOR_RUNG = 2      # from this place on its ladder (the third rung) a rank was reached from a lower one
P_FROM_AGE = 18      # the youngest a person holds a post (atlas/people.py FROM_AGE): a war's commander was that old in its years


def now() -> int:
    from . import people  # noqa: PLC0415  (the world's present year is the person cards')
    return people.NOW


@lru_cache(maxsize=None)
def table() -> dict:
    return (yaml.safe_load(TABLE.read_text(encoding="utf-8")) or {}) if TABLE.exists() else {}


def _kinds() -> dict[str, dict]:
    return schema.names("career_kind")


def _class(kind: str) -> str | None:
    return (_kinds().get(kind) or {}).get("class")


def _sector(line: str | None) -> str | None:
    return (schema.names("career_line").get(line or "") or {}).get("sector")


def _sector_has(line: str | None, what: str) -> bool:
    return bool((schema.names("career_sector").get(_sector(line) or "") or {}).get(what))


# ---- an entry, read ----------------------------------------------------------------------------------------------------

class Entry:
    """A career entry with its `when` read: a = (year, month | None) it starts; b likewise where it is a span; `open`
    for –今. `single` for one date."""
    __slots__ = ("i", "raw", "kind", "a", "b", "open", "single", "ok", "beside")

    def __init__(self, i: int, raw: dict, last: int):
        self.i, self.raw, self.kind = i, raw, raw.get("kind")
        self.beside = 0
        m = WHEN.match(str(raw.get("when", "")))
        self.ok = bool(m)
        self.a = self.b = (0, None)
        self.open = self.single = False
        if m:
            self.a = _ym(m.group(1))
            self.single = m.group(2) is None
            self.open = m.group(2) == NOW_WORD
            self.b = (last, None) if self.open else _ym(m.group(2)) if m.group(2) else self.a

    @property
    def start(self) -> int:
        return self.a[0]

    @property
    def end(self) -> int:
        return self.b[0]

    def get(self, k):
        return self.raw.get(k)


def _ym(s: str) -> tuple[int, int | None]:
    return (int(s[:4]), int(s[5:7]) if len(s) > 4 else None)


def _after(x: tuple[int, int | None], y: tuple[int, int | None]) -> bool:
    """x is later than y: by the month where both give one, else by the year."""
    if x[1] is not None and y[1] is not None:
        return x > y
    return x[0] > y[0]


def overlap(e: Entry, f: Entry) -> bool:
    """Two entries share time: touching years are fine (2029–2033 then 2033–2040); where both give months, months decide."""
    return _after(e.b, f.a) and _after(f.b, e.a) if not (e.single and f.single) else e.a == f.a


def years_meet(a1: int, b1: int, a2: int, b2: int) -> bool:
    return a1 <= b2 and a2 <= b1


def last_year(card: dict) -> int:
    d = card.get("died")
    return int(str(d["date"])[:4]) if isinstance(d, dict) and re.match(r"\d{4}", str(d.get("date", ""))) else now()


def age(card: dict) -> int | None:
    """Their age now, or at death."""
    b = (card.get("born") or {}).get("date") if isinstance(card.get("born"), dict) else None
    return last_year(card) - int(str(b)[:4]) if re.match(r"\d{4}", str(b or "")) else None


def entries(card: dict) -> list[Entry]:
    last = last_year(card)
    out = [Entry(i, c, last) for i, c in enumerate(card.get("career") or []) if isinstance(c, dict)]
    if out:  # the posts the card holds now beside its first: each is answered by an open `side` (rule 9), which the measure `side` does not count
        out[0].beside = max(sum(1 for r in card.get("posts") or [] if isinstance(r, dict) and r.get("until") is None) - 1, 0)
    return out


def typed(card: dict) -> bool:
    """Every entry of the career says what it is."""
    career = card.get("career") or []
    return bool(career) and all(isinstance(c, dict) and c.get("kind") for c in career)


# ---- counted debt: the careers not yet typed ---------------------------------------------------------------------------

def _untyped_of(doc: dict) -> set[str]:
    return {str(c.get("id")) for c in doc.get(filing.FOLDERS["person"].key) or [] if isinstance(c, dict) and not typed(c)}


def _untyped_in(text: str) -> set[str]:
    return _untyped_of(yaml.load(text, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)) or {})  # noqa: S506 (a safe loader)


# the person files as a world of this process has already parsed them (file → document): the count below reads these
# and does not parse the 349 files a second time (M327: it was 18% of the checks of the sources)
_LOADED: dict[str, dict] = {}


def loaded(world) -> None:
    """Give the count the person files `world` (the world of the repository, just loaded) has parsed."""
    if world.root == ROOT / "world":
        _LOADED.update({Path(p).relative_to(ROOT).as_posix(): doc for p, doc in world.filed["person"].items()})


@lru_cache(maxsize=None)
def _untyped_today() -> dict[str, tuple[str, frozenset]]:
    """file (its path from the repository's root) → (its text, the ids of its people whose career is not typed)."""
    out = {}
    for p in sorted((ROOT / "world" / filing.FOLDERS["person"].path).glob("*.yaml")):
        text, rel = p.read_text(encoding="utf-8"), p.relative_to(ROOT).as_posix()
        out[rel] = (text, frozenset(_untyped_of(_LOADED[rel]) if rel in _LOADED else _untyped_in(text)))
    return out


def untyped(show=None) -> set[str] | None:
    """The cases of career_untyped: the ids of the people whose career has an entry without a kind. Today's, or with
    `show` (path → that file's text in another commit, None where it has none) that commit's; None where that
    commit has no person cards. Counts and ids only: no text of a card is read out."""
    today = _untyped_today()
    if show is None:
        return {i for _, ids in today.values() for i in ids}
    out, any_file = set(), False
    for rel, (text, ids) in today.items():  # a record never moves and a file is never taken away (atlas/filing.py)
        then = show(rel)
        if then is None:
            continue
        any_file = True
        out |= ids if then == text else _untyped_in(then)
    return out if any_file else None


# the class is counted from this module's reading of the cards (atlas/debt.py counted)
debt.counted("career_untyped", untyped, "world/people/cards/*.yaml, a career with an entry that has no `kind`")


# ---- the table ---------------------------------------------------------------------------------------------------------

def _band(p) -> bool:
    return isinstance(p, list) and len(p) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in p) and 0 <= p[0] <= p[1] <= 100


def _share_form(name: str, band) -> str | None:
    """What is wrong with one measure's band: a pair over everyone, or a pair per population."""
    if _band(band):
        return None
    if isinstance(band, dict) and band and all(k in POPULATIONS and _band(v) for k, v in band.items()):
        if "elected" in band and len(band) > 1:
            return "gives elected alone (who can lose an election), or forces and civil"
        if "elected" not in band and set(band) != {"forces", "civil"}:
            return "gives both forces and civil, or one pair over everyone"
        return None
    return "is [lowest, highest] percent, in order, or such a pair for forces and for civil (or for elected alone)"


def conflict_sides(world) -> dict[str, set[str]]:
    """state → the conflicts whose sides name it."""
    out: dict[str, set[str]] = {}
    for c in conflicts(world).values():
        for side in c.get("sides") or []:
            for sid in (side.get("states") or []) if isinstance(side, dict) else []:
                out.setdefault(sid, set()).add(c["id"])
    return out


@lru_cache(maxsize=None)
def _conflicts_file(root: str) -> dict:
    p = Path(root) / "conflicts.yaml"
    rows = ((yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("conflicts") or []) if p.exists() else []
    return {str(c.get("id")): c for c in rows if isinstance(c, dict)}


def conflicts(world) -> dict[str, dict]:
    return _conflicts_file(str(world.root))


def with_people(world) -> list[str]:
    """Every state-level body that has a person's card."""
    return sorted({str(p.get("state")) for p in world.person_cards})


def file_errors(world) -> list[str]:
    """world/people/careers.yaml held to itself: every measure is one this module can count and says who it is counted
    over; every family of regimes states every measure, in order, and its lengths; a condition states which states
    bear it and is borne out by a conflict card; every state with a person's card has a family."""
    t, out = table(), []
    if not t:
        return [f"{REL} is missing: the measures of a career, each family's bands and the conditions (atlas/careers.py)"]
    if set(t) != {"measures", "families", "conditions"}:
        return [f"{REL} gives measures, families and conditions, and nothing else"]
    measures = t["measures"] if isinstance(t["measures"], dict) else {}
    for name in sorted(set(measures) - set(MEASURES)):
        out.append(f"{REL}: measures.{name} is no measure atlas/careers.py counts ({', '.join(MEASURES)})")
    for name in MEASURES:
        m = measures.get(name)
        if not (isinstance(m, dict) and set(m) <= {"from_age"} and all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in m.values())):
            out.append(f"{REL}: measures.{name} says who it is counted over: {{}} for everyone, or {{from_age: <years>}}")
    regimes = schema.values("regime")
    families = t["families"] if isinstance(t["families"], dict) else {}
    for name in sorted(set(families) - set(regimes)):
        out.append(f"{REL}: families.{name} is no regime (schema/enums.json regime)")
    bands = [b for b, *_ in AGE_BANDS]
    for name in regimes:
        f = families.get(name)
        where = f"{REL}: families.{name}"
        if not (isinstance(f, dict) and set(f) == {"shares", "length"} and isinstance(f["shares"], dict) and isinstance(f["length"], dict)):
            out.append(f"{where} gives shares (a band for every measure) and length: every family is written out, none inherits")
            continue
        for m in MEASURES:
            if m not in f["shares"]:
                out.append(f"{where}.shares has no {m}: a family states every measure")
            elif why := _share_form(m, f["shares"][m]):
                out.append(f"{where}.shares.{m} {why}")
        for m in sorted(set(f["shares"]) - set(MEASURES)):
            out.append(f"{where}.shares.{m} is no measure ({', '.join(MEASURES)})")
        ln = f["length"]
        if not (set(ln) == {"median", "least", "most"} and isinstance(ln["median"], dict) and set(ln["median"]) == {b for b, *_ in MEDIAN_BANDS}
                and all(_band(v) for v in ln["median"].values()) and isinstance(ln["least"], dict) and set(ln["least"]) == set(bands)
                and all(isinstance(v, int) and not isinstance(v, bool) and v >= 1 for v in ln["least"].values()) and isinstance(ln["most"], int)):
            out.append(f"{where}.length gives median ({', '.join(b for b, *_ in MEDIAN_BANDS)}: [lowest, highest] entries, by age now or at death), "
                       f"least ({', '.join(bands)}: the fewest entries a career of that age has) and most")
        elif any(ln["least"][b] > ln["median"]["to_39" if b == "to_29" else b][0] for b in bands) or ln["most"] < max(v[1] for v in ln["median"].values()):
            out.append(f"{where}.length: least is no more than the median's lowest for the age, and most no less than its highest")
    sides = conflict_sides(world)
    conds = t["conditions"] if isinstance(t["conditions"], dict) else {}
    level = traits.state_level(world)
    for name, c in conds.items():
        where = f"{REL}: conditions.{name}"
        if not (isinstance(c, dict) and set(c) == {"states", "shares"} and isinstance(c["states"], list) and c["states"] and isinstance(c["shares"], dict) and c["shares"]):
            out.append(f"{where} gives states (who bears it) and shares (the bands it sets in place of the family's)")
            continue
        for m, band in c["shares"].items():
            if m not in MEASURES:
                out.append(f"{where}.shares.{m} is no measure")
            elif why := _share_form(m, band):
                out.append(f"{where}.shares.{m} {why}")
        if len(set(c["states"])) != len(c["states"]):
            out.append(f"{where}.states lists a state twice")
        for sid in c["states"]:
            if sid not in level:
                out.append(f"{where}.states: {sid} is no state-level body")
            elif not sides.get(sid):
                out.append(f"{where}.states: {traits.name(world, sid)} is on no side of a conflict card (world/conflicts.yaml `sides[].states`): the condition "
                           f"is borne out by a conflict, or it is not the state's")
    for m in sorted({m for c in conds.values() if isinstance(c, dict) for m in (c.get("shares") or {})}):
        bearers = [sid for c in conds.values() if isinstance(c, dict) and m in (c.get("shares") or {}) for sid in c.get("states") or []]
        for sid in sorted({s for s in bearers if bearers.count(s) > 1}):
            out.append(f"{REL}: conditions: two conditions of {sid} set {m}: one band a measure")
    for sid in with_people(world):
        if traits.regime_of(world, sid) not in regimes:
            out.append(f"{traits.name(world, sid)}: has people's cards and no family of regime: a state says nation.regime, a territory that governs itself "
                       f"regime, one of {', '.join(regimes)} (its people's careers are held to that family's shares, {REL})")
    return out


def bands(world, state: str) -> dict | None:
    """What a state's careers are held to: {family, conditions, shares: {measure: {population: [lo, hi]}}, length}. A
    band over everyone is under the population `all`. None where the state has no family."""
    t = table()
    family = traits.regime_of(world, state)
    f = (t.get("families") or {}).get(family)
    if not isinstance(f, dict):
        return None
    shares = dict(f["shares"])
    mine = []
    for name, c in (t.get("conditions") or {}).items():
        if state in (c.get("states") or []):
            mine.append(name)
            shares.update(c["shares"])
    return {"family": family, "conditions": mine, "length": f["length"],
            "shares": {m: ({"all": b} if isinstance(b, list) else dict(b)) for m, b in shares.items()}}


# ---- the measures ------------------------------------------------------------------------------------------------------

def _posts(es: list[Entry]) -> list[Entry]:
    return [e for e in es if e.kind == "post"]


def _two_lines_one_sector(es):
    by: dict[str, set] = {}
    for e in _posts(es):
        if s := _sector(e.get("line")):
            by.setdefault(s, set()).add(e.get("line"))
    return any(len(v) > 1 for v in by.values())


FLAT = ("level", "aside")


def _beside(es) -> int:
    """How many of a career's open side posts the card itself settles: a person who holds several posts now holds all
    but the first beside it, and rule 9 has each of those answered by a `side` (the count is left on the entries by
    person_errors; a career read without its card settles none)."""
    return getattr(es[0], "beside", 0) if es else 0


def _plateau(es) -> bool:
    """Passed over, or settled: a post that ended after LONG_POST years or more in it; a post held now for as long
    that was reached by a move at the same grade (`level`, `aside`); or two such moves one after the other. One
    rotation at grade is an ordinary career and is not counted; nor is the post a person holds now and rose into
    (a head of state fifteen years in office has not been passed over)."""
    posts = _posts(es)
    for before, e in zip([None, *posts], posts):
        if e.end - e.start >= LONG_POST and (not e.open or e.get("step") in FLAT):
            return True
        if before is not None and e.get("step") in FLAT and before.get("step") in FLAT:
            return True
    return False


MEASURES = {
    "dept": _two_lines_one_sector,                                                           # two lines of one sector among their posts
    "tier": lambda es: {"centre", "local"} <= {e.get("tier") for e in _posts(es)},            # posts at the centre and local
    "sector": lambda es: len({_sector(e.get("line")) for e in _posts(es)} - {None}) > 1,      # posts in two sectors
    "abroad": lambda es: any(e.get("abroad") for e in es),
    "plateau": _plateau,
    "leap": lambda es: any(e.get("step") == "leap" for e in es),
    "setback": lambda es: any(e.get("step") in ("down", "aside") or e.kind == "removed" for e in es),
    "defeat": lambda es: any(e.kind == "defeated" for e in es),
    "gap": lambda es: any(e.kind in ("idle", "sick", "care", "sabbatical") for e in es),
    # and came back to a post, or kept one through it (a party's chairman held and released)
    "detained": lambda es: any(e.kind == "detained" and any(p.start >= e.end or p.end > e.end for p in _posts(es)) for e in es),
    "exile": lambda es: any(e.kind == "exile" for e in es),
    "early": lambda es: any(e.kind == "early" for e in es),
    "side": lambda es: any(e.kind == "side" and not e.open for e in es) or sum(1 for e in es if e.kind == "side" and e.open) > _beside(es),
}
RARE = ("leap", "setback", "defeat", "gap", "detained", "exile")  # a writer gives one person at most three of these


def _year(v) -> int | None:
    m = re.match(r"\d{4}", str(v))
    return int(m.group()) if m else None


def _long_closed_row(card: dict) -> bool:
    return any(isinstance(r, dict) and r.get("until") is not None and (a := _year(r.get("since"))) is not None and (b := _year(r["until"])) is not None
               and b - a >= LONG_POST for r in card.get("posts") or [])


# What the facts a writer may not change (`posts`, honours, rank) already settle of a measure, whatever career is
# written round them: measure → whether it holds for this card as its rows stand. A closed row of `posts` is answered
# by an entry of the same years, so one that ran LONG_POST years is a plateau before a word is written. A measure
# that is not here is forced by no fixed fact. reach_errors holds every band to what is forced; quotas starts from it.
FORCED = {
    "plateau": _long_closed_row,
}


def population(cards: dict, pid: str) -> str | None:
    """forces, elected or civil: by the seat the built card files them under (schema/enums.json person_role `careers`).
    One filed under a civil seat who also holds a seat of the forces (a corps commander who is his state's
    Inspector-General by office) is of the forces (M322): the office is how the state seats him, the command is his
    career. The elected stay elected whatever else they hold."""
    card = cards.get(pid) or {}
    roles = schema.names("person_role")
    pop = (roles.get(card.get("subtype") or "") or {}).get("careers")
    if pop == "civil" and any((roles.get(r.get("role") or "") or {}).get("careers") == "forces" for r in card.get("roles") or []):
        return "forces"
    return pop


def in_population(pop: str | None, band_pop: str) -> bool:
    """`civil` in a band is everyone not of the forces (the elected among them); `elected` the elected alone."""
    return pop is not None and (band_pop == "all" or band_pop == pop or (band_pop == "civil" and pop != "forces"))


def counted(world, cards: dict, people: list[dict], measure: str, band_pop: str) -> tuple[int, int]:
    """(how many of these typed people the measure holds for, of how many it is counted over) for one population."""
    floor = ((table().get("measures") or {}).get(measure) or {}).get("from_age", 0)
    over = [p for p in people if in_population(population(cards, p["id"]), band_pop) and (age(p) or 0) >= floor]
    return sum(1 for p in over if MEASURES[measure](entries(p))), len(over)


def held(band: list, n: int) -> bool:
    """Whether a band is held over n people: where it stands for at least HELD_FROM of them (its upper bound, where its lower is 0)."""
    lo, hi = band
    return (lo if lo else hi) * n / 100 >= HELD_FROM


def outside(band: list, k: int, n: int) -> bool:
    """k of n is outside the band, with one person's grace either way for whole numbers."""
    lo, hi = band
    return k < math.ceil(lo * n / 100) - 1 or k > math.floor(hi * n / 100) + 1


def _age_band(a: int | None, table_=MEDIAN_BANDS) -> str | None:
    return next((name for name, lo, hi in table_ if a is not None and lo <= a <= hi), None)


def share_errors(world, cards: dict) -> list[str]:
    """Each state's typed careers within its family's bands: a band is held at the state where it stands for three
    people or more there, and over all the typed people of the family's states that bear the same band in every
    case, so that no band of the table goes unheld however small the states (one person's grace either way, as at
    a state); the median number of entries, by age, at a state from ten people and over the family likewise."""
    out: list[str] = []
    by_state: dict[str, list[dict]] = {}
    for p in world.person_cards:
        if typed(p):
            by_state.setdefault(str(p.get("state")), []).append(p)
    pools: dict[tuple, list] = {}     # (family, measure, population) → [(band, people of a state where it was not held)]
    lengths: dict[tuple, list] = {}   # (family, age band) → likewise
    for sid in sorted(by_state):
        held_to = bands(world, sid)
        if held_to is None:
            continue  # file_errors names the state
        people, who = by_state[sid], traits.name(world, sid)
        for m, per in held_to["shares"].items():
            for pop, band in per.items():
                k, n = counted(world, cards, people, m, pop)
                pools.setdefault((held_to["family"], m, pop, tuple(band)), []).append((sid, people))
                if held(band, n) and outside(band, k, n):
                    out.append(_share_message(who, m, pop, k, n, band, held_to))
        for name, lo, hi in MEDIAN_BANDS:
            group = [p for p in people if _age_band(age(p)) == name]
            pair = held_to["length"]["median"][name]
            lengths.setdefault((held_to["family"], name, tuple(pair)), []).append((sid, group))
            if len(group) >= MEDIAN_FROM and not pair[0] <= (mid := median(len(p["career"]) for p in group)) <= pair[1]:
                out.append(f"{who}: the median career of its {len(group)} typed people aged {_ages(lo, hi)} has {mid:g} entries; its family "
                           f"({held_to['family']}) holds it to {pair[0]}–{pair[1]} ({REL} families.{held_to['family']}.length.median.{name})")
    for (family, m, pop, band), parts in sorted(pools.items(), key=lambda kv: kv[0][:3]):
        people = [p for _, group in parts for p in group]
        k, n = counted(world, cards, people, m, pop)
        if n and outside(list(band), k, n):
            states = ", ".join(sorted(sid for sid, _ in parts))
            out.append(_share_message(f"the {family} states that bear this band, together ({states})", m, pop, k, n, list(band), {"family": family, "conditions": []}))
    for (family, name, pair), parts in sorted(lengths.items()):
        group = [p for _, g in parts for p in g]
        if len(group) >= MEDIAN_FROM and not pair[0] <= (mid := median(len(p["career"]) for p in group)) <= pair[1]:
            out.append(f"the {family} states together ({', '.join(sorted(s for s, g in parts if g))}): the median "
                       f"career of their {len(group)} typed people in {name} has {mid:g} entries; the family holds it to {pair[0]}–{pair[1]} ({REL})")
    return out


def _ages(lo: int, hi: int) -> str:
    return f"{lo} and over" if hi > 150 else f"under {hi + 1}" if lo == 0 else f"{lo}–{hi}"


def _share_message(who: str, m: str, pop: str, k: int, n: int, band: list, held_to: dict) -> str:
    over = "its typed people" if pop == "all" else f"its typed people of the population `{pop}`"
    cond = f", {' and '.join(held_to['conditions'])}" if held_to.get("conditions") else ""
    return (f"{who}: {m}: {k} of {n} of {over} ({100 * k / n:.0f}%); its family ({held_to['family']}{cond}) holds it to {band[0]}–{band[1]}% "
            f"(with one person's grace: {max(math.ceil(band[0] * n / 100) - 1, 0)}–{math.floor(band[1] * n / 100) + 1} people; {REL})")


# ---- what the fixed facts force, and the quotas of a state's writers -----------------------------------------------------

def allowed(band: list, n: int) -> tuple[int, int]:
    """The counts of n people that lie in a band, as whole people; where no whole number does (the band stands for
    less than one person of them), the two beside it: none or one."""
    lo, hi = math.ceil(band[0] * n / 100), math.floor(band[1] * n / 100)
    return (lo, hi) if lo <= hi else (hi, lo)


def _over(cards: dict, people: list[dict], measure: str, pop: str) -> list[dict]:
    """The people a measure is counted over, of one population: of its age or more (world/people/careers.yaml measures)."""
    floor = ((table().get("measures") or {}).get(measure) or {}).get("from_age", 0)
    return [p for p in people if in_population(population(cards, p["id"]), pop) and (age(p) or 0) >= floor]


def _forced(measure: str, people: list[dict]) -> int:
    fn = FORCED.get(measure)
    return sum(1 for p in people if fn(p)) if fn else 0


def reach_errors(world, cards: dict) -> list[str]:
    """Every band can be met from the facts a writer may not change: for every state with people's cards, typed or
    not, and every measure and population of its bands, the people the fixed facts already put under the measure
    (FORCED) are no more than the band lets pass (one person's grace, as share_errors gives). A band that fails here
    can be met by no career: the measure or the band is wrong, not the people (M318 review B1: the first `plateau`
    counted the post a person holds now, and twenty states were over their band before a word was written)."""
    out: list[str] = []
    by_state: dict[str, list[dict]] = {}
    for p in world.person_cards:
        by_state.setdefault(str(p.get("state")), []).append(p)
    for sid in sorted(by_state):
        held_to = bands(world, sid)
        if held_to is None:
            continue  # file_errors names the state
        for m, per in held_to["shares"].items():
            for pop, band in per.items():
                over = _over(cards, by_state[sid], m, pop)
                k, top = _forced(m, over), math.floor(band[1] * len(over) / 100) + 1
                if k > top:
                    out.append(f"{traits.name(world, sid)}: {m}{'' if pop == 'all' else ' ' + pop}: the rows of `posts` already put {k} of its {len(over)} people under "
                               f"the measure, and its family ({held_to['family']}) lets {top} pass at most ({band[0]}–{band[1]}%): no career can meet the band; "
                               f"the measure or the band is wrong ({REL}, atlas/careers.py FORCED)")
    return out


def _apportion(total: int, weights: dict[str, int], floors: dict[str, int] | None = None) -> dict[str, int]:
    """`total` shared out by weight in whole numbers: nobody below their floor or above their weight, each next one
    to whoever is furthest below their exact share (ties by name): the largest remainders, with floors."""
    out = {k: (floors or {}).get(k, 0) for k in weights}
    whole = sum(weights.values())
    for _ in range(max(total - sum(out.values()), 0)):
        room = [k for k in sorted(weights) if out[k] < weights[k]]
        if not room:
            break
        out[max(room, key=lambda k: total * weights[k] / whole - out[k])] += 1
    return out


def quotas(world, cards: dict, state: str, lanes: dict[str, list[str]], settled: frozenset[str] = frozenset()) -> dict[str, dict]:
    """What each writer of one state must hit, as counts of people: lane (a writer's name, or one pass of a writer
    through a long file) → its quota. A lane is the ids of its people: whole files, or a run of one file's cards.
    All the lanes of a state are shared out together, so that lanes that each pass leave the state inside its band: for each
    measure and population the state's range is the counts its band lets pass over the people of all the lanes
    (allowed), its target the middle of the band; the target is shared among the lanes by their people, none below
    what its fixed facts force (FORCED); and only as many lanes are given one more or one fewer as the state's range
    has room for above and below the target, the largest lanes first. The rest hit their number exactly. Raises
    A state written in rounds names the lanes already written (`settled`): their counts are what their careers
    hold, and the lanes still to write are given what is left of the state's range. Raises
    ValueError where the fixed facts already pass the band (reach_errors says the same of the state), where the
    lanes already written leave the others no way into the band, where an id is no person of the state, or is in two lanes."""
    held_to = bands(world, state)
    if held_to is None:
        raise ValueError(f"{state} has no family of regime")
    card, file_of = {}, {}
    for path, doc in world.filed["person"].items():
        for c in doc.get(filing.FOLDERS["person"].key) or []:
            if c.get("state") == state:
                card[c.get("id")], file_of[c.get("id")] = c, path.name
    every = [i for ids in lanes.values() for i in ids]
    if missing := sorted(i for i in every if i not in card):
        raise ValueError(f"{', '.join(missing[:8])}: no person of {state}")
    if len(set(every)) != len(every):
        raise ValueError(f"{len(every) - len(set(every))} people are in two lanes; a person has one writer")
    people = {lane: [card[i] for i in ids] for lane, ids in lanes.items()}
    floors = table()["measures"]
    out = {lane: {"state": state, "family": held_to["family"], "conditions": held_to["conditions"], "lane": lane, "lanes": sorted(lanes),
                  "files": sorted({file_of[i] for i in ids}), "ids": list(ids), "people": len(ids), "measures": {}, "length": held_to["length"], "rare": list(RARE)}
           for lane, ids in lanes.items()}
    for m, per in held_to["shares"].items():
        for pop, band in per.items():
            over = {lane: _over(cards, ps, m, pop) for lane, ps in people.items()}
            n = sum(len(v) for v in over.values())
            lo, hi = allowed(band, n)
            forced = {lane: _forced(m, v) for lane, v in over.items()}
            if sum(forced.values()) > hi:
                raise ValueError(f"{m}{'' if pop == 'all' else ' ' + pop}: the fixed facts already put {sum(forced.values())} of these {n} people under the measure and "
                                 f"the band ({band[0]}–{band[1]}%) lets {hi} pass: no quota can be met (atlas/careers.py reach_errors)")
            written = {lane: sum(1 for p in over[lane] if MEASURES[m](entries(p))) for lane in lanes if lane in settled}
            if any(not typed(p) for lane in written for p in people[lane]):
                raise ValueError("a lane named as written has a career that is not typed")
            open_ = {lane: len(v) for lane, v in over.items() if lane not in settled}
            done = sum(written.values())
            need, room = sum(forced[lane] for lane in open_), sum(open_.values())
            if settled and (done + need > hi or done + room < lo):
                raise ValueError(f"{m}{'' if pop == 'all' else ' ' + pop}: the lanes already written hold {done} and the state's range is {lo}–{hi} of {n}: the "
                                 f"{room} people still to write ({need} of them fixed) cannot bring it in; a written lane goes back to its writer")
            floor_only = band[1] >= 100  # a floor: the lanes reach it, and beyond it write what the cards say
            target = min(max(lo if floor_only else round((band[0] + band[1]) / 2 * n / 100), lo, done + need), hi, done + room)
            share = {**written, **_apportion(target - done, open_, {lane: forced[lane] for lane in open_})}
            largest = sorted(open_, key=lambda lane: (-len(over[lane]), lane))
            more = [lane for lane in largest if share[lane] < len(over[lane])][: hi - target]
            fewer = [lane for lane in largest if share[lane] > forced[lane]][: target - lo]
            for lane in lanes:
                out[lane]["measures"].setdefault(m, {})[pop] = {
                    "of": len(over[lane]), "from": share[lane] - (lane in fewer and not floor_only),
                    "to": len(over[lane]) if floor_only and lane not in settled else share[lane] + (lane in more), "forced": forced[lane],
                    "band": band, "from_age": (floors.get(m) or {}).get("from_age", 0), "state": {"of": n, "from": lo, "to": hi}}
    return out


def quota_errors(world, cards: dict, people: list[dict], q: dict) -> list[str]:
    """These people's counts against a quota (pipeline/tools/people.py careers --quota): no measure above its range,
    nobody with more than three of the rare turns, a third with none. A count below its range is no fault of a
    writer's: a lower bound that refuses their file is met with a fall or a loan nobody's card knows of (M320). The
    state's band, which the build holds (share_errors), is where a low count shows, and it follows the honest number."""
    out = []
    done = [p for p in people if typed(p)]
    if len(done) < len(people):
        out.append(f"quota: {len(people) - len(done)} of {len(people)} careers are not typed yet (an entry without a kind)")
    for m, per in q["measures"].items():
        for pop, want in per.items():
            k, n = counted(world, cards, done, m, pop)
            if k > want["to"]:
                out.append(f"quota: {m}{'' if pop == 'all' else ' ' + pop}: {k} of {n} people; the mix for these files is {want['from']}–{want['to']}; where every one is true, say so in the report")
    rare = {p["id"]: [m for m in q.get("rare", RARE) if MEASURES[m](entries(p))] for p in done}
    out += [f"quota: {pid} carries {len(ms)} of the rare turns ({', '.join(ms)}); at most three a person" for pid, ms in sorted(rare.items()) if len(ms) > 3]
    if done and 3 * sum(1 for ms in rare.values() if not ms) < len(done):
        out.append(f"quota: {sum(1 for ms in rare.values() if not ms)} of {len(done)} people carry none of the rare turns; at least a third do")
    return out


# ---- a writer changes careers and nothing else ----------------------------------------------------------------------------

CAREER_AT = re.compile(r"^    career:[ \t]*$")
CARD_AT = re.compile(r"^  - id: (\S+)")
KEY_AT = re.compile(r"^ {0,4}[^\s#-]")   # a key of the card (or anything above it) ends a career block; its entries are deeper, or dashes at the key's own column


def _outside_careers(text: str) -> list[tuple[str | None, str]]:
    """A person card file without its careers: (the card a line is in, the line) for every line but those of a
    `career:` block (the lines under `career:` that are indented deeper than a card's keys)."""
    out, cur, inside = [], None, False
    for line in text.split("\n"):
        if m := CARD_AT.match(line):
            cur, inside = m.group(1), False
        elif inside and not KEY_AT.match(line):
            continue  # an entry, at whatever depth its dash stands (`      - {…}` or `    - {…}`), its continuation lines, a blank line
        else:
            inside = bool(CAREER_AT.match(line))
        out.append((cur, line))
    return out


def outside_career_errors(rel: str, then: str | None, today: str) -> list[str]:
    """What a person card file has changed besides careers since another commit (`then`: its text there; None: it
    was not there): the same people in the same order; every field of every card but `career` equal, as loaded; and
    the text outside the `career:` blocks the same byte for byte (a comment, a blank line, a key's spelling). One
    finding a card, by id and field name: no text of a card is given. Whoever rewrites careers runs it on their
    files, and whoever takes their work in runs it again (pipeline/tools/people.py careers --base)."""
    if then is None:
        return [f"{rel}: not a file of the commit compared with: a writer of careers adds no file"]
    load = lambda text: (yaml.load(text, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)) or {}).get(filing.FOLDERS["person"].key) or []  # noqa: E731, S506
    try:
        was, now_ = load(then), load(today)
    except yaml.YAMLError as err:
        return [f"{rel}: does not read as YAML ({type(err).__name__} at line {getattr(getattr(err, 'problem_mark', None), 'line', -1) + 1})"]
    ids = lambda cards: [str(c.get("id")) for c in cards if isinstance(c, dict)]  # noqa: E731
    if ids(was) != ids(now_):
        gone, new = sorted(set(ids(was)) - set(ids(now_))), sorted(set(ids(now_)) - set(ids(was)))
        return [f"{rel}: its people are not the same as before" + (f": {', '.join(gone[:5])} gone" if gone else "") + (f": {', '.join(new[:5])} added" if new else "")
                + ("" if gone or new else ": the same people in another order") + " (a writer of careers adds, removes and moves nobody)"]
    out = []
    for a, b in zip(was, now_):
        fields = sorted(k for k in {*a, *b} if k != "career" and a.get(k) != b.get(k))
        if fields:
            out.append(f"{a.get('id')}: {', '.join(fields)} changed: only `career` may ({rel})")
    said = {m.split(":")[0] for m in out}
    x, y = _outside_careers(then), _outside_careers(today)
    if x != y:
        where = next((a[0] or b[0] for a, b in zip(x, y) if a != b), None) if len(x) == len(y) else next((a[0] for a, b in zip(x, y) if a != b), (x + y)[min(len(x), len(y))][0])
        if where not in said:
            out.append(f"{where or rel}: the text outside its `career:` block is not what it was (a comment, spacing, a key written another way): "
                       f"an edit replaces the lines of `career:` and nothing else ({rel})")
    return out


# ---- what a body's founding year is ------------------------------------------------------------------------------------

def founded_of(world) -> dict[str, int]:
    """id → the year it was founded, for every body a post or a career entry may be held in that states one: a force,
    an organisation, a party, a bloc (`founded`), a state-level body (`founded`), a town (`traits.founded`)."""
    out: dict[str, int] = {}
    year = lambda v: int(str(v)[:4]) if re.match(r"-?\d{1,4}", str(v)) and not isinstance(v, bool) else None  # noqa: E731
    for f in world.forces:
        if (y := year(f.get("founded"))) is not None:
            out[str(f.get("id"))] = y
    for key in ("parties", "organizations"):
        for r in world.politics.get(key) or []:
            if isinstance(r, dict) and isinstance(r.get("founded"), int):
                out[str(r.get("id"))] = r["founded"]
    for eid, e in world.entities.items():
        if isinstance(e.get("founded"), int) and not isinstance(e["founded"], bool):
            out[eid] = e["founded"]
        elif isinstance((e.get("traits") or {}).get("founded"), int):
            out[eid] = e["traits"]["founded"]
    return out


def founding_errors(world) -> list[str]:
    """Every party states its founding year, and no post starts before its body was founded: `posts[].since` against
    the founding year of the body it is held in (founded_of). Known debt: post_before_founded (posts written before states and parties stated their founding
    year; docs/debt/careers.md)."""
    founded = founded_of(world)
    # every party says its year (a state-level body's is held with its other traits: atlas/traits.py errors)
    out = [f"{r.get('id')}: no founded: a party says the year it was founded (founded: <year>, world/politics.yaml)"
           for r in world.politics.get("parties") or [] if isinstance(r, dict) and not (isinstance(r.get("founded"), int) and not isinstance(r["founded"], bool))]
    failing: dict[str, str] = {}
    for p in world.person_cards:
        for row in p.get("posts") or []:
            if not isinstance(row, dict):
                continue
            body, m = row.get("body"), re.match(r"\d{4}", str(row.get("since", "")))
            if m and body in founded and int(m.group()) < founded[body]:
                failing[f"{p.get('id')} {body}"] = (f"{p.get('id')}: a post in {body} since {m.group()}, and {body} was founded in {founded[body]}: "
                                                   f"no post starts before its body was founded (correct the post's year or the founding year)")
    return out + debt.settle("post_before_founded", failing)


# the three ways a party line says when a person joined a party that has a card (docs/people-research.md 第六节「政党」),
# and the English of the first
JOINED = (re.compile(r"\[\[(?P<id>" + schema.ids()["loose"] + r")\]\]（(?P<y>\d{4}) 年(?:入党|加入|入盟|入兄弟会|参与创党|创党|发愿时成为成员)"),
          re.compile(r"(?P<y>\d{4}) 年(?:加入|转入|参加)\[\[(?P<id>" + schema.ids()["loose"] + r")\]\]"),
          re.compile(r"(?P<y>\d{4})–\d{4} 年为\[\[(?P<id>" + schema.ids()["loose"] + r")\]\]"),
          re.compile(r"\[\[(?P<id>" + schema.ids()["loose"] + r")\]\] \((?:joined|member since) (?P<y>\d{4})"),
          re.compile(r"\[\[(?P<id>" + schema.ids()["loose"] + r")\]\] (?P<y>\d{4})–\d{4}"))


def join_errors(world) -> list[str]:
    """Nobody joined a party before it was founded: the year a person's party line gives for joining a party it links
    (JOINED: the line's three stated forms) is not before that party's `founded`. Two things the authors wrote, held
    to each other; a line worded another way is not seen. Someone who belonged to what the party grew out of says
    so in words (「联合共和国劳动党（1974 年入党），2017 年转入[[pty_…]]」): the line links the party from the year
    it existed."""
    founded = founded_of(world)
    parties = {str(r.get("id")) for r in world.politics.get("parties") or [] if isinstance(r, dict)}
    out = []
    for p in world.person_cards:
        line = p.get("party") if isinstance(p.get("party"), dict) else {}
        early = sorted({(m["id"], int(m["y"])) for lang in ("zh", "en") for pat in JOINED for m in pat.finditer(str(line.get(lang, "")))
                        if m["id"] in parties and int(m["y"]) < founded.get(m["id"], 0)})
        out += [f"{p.get('id')}: its party line has them join {pid} in {y}, and {pid} was founded in {founded[pid]}: nobody joins a party before it exists "
                f"(the year is wrong, or they joined what it grew out of: say that in words and link the party from {founded[pid]})" for pid, y in early]
    return out


# ---- rule 21: a seat's former holders follow one another ---------------------------------------------------------------

def succession_errors(world) -> list[str]:
    """For each state that names the earlier holders of its head's office (`nation.predecessors`, oldest first): the
    closed posts those of them who have a card hold in the state under the seat's title are in the list's order, none
    runs into the next, and the last ends no later than the sitting head took the same seat. Reads `posts` only, so it holds whether or not a
    career is typed. Known debt: succession_clash."""
    ids = {(r.get("zh"), r.get("en")): r.get("id") for r in world.people}
    by_id = {p.get("id"): p for p in world.person_cards}
    card_of = lambda name: by_id.get(ids.get(((name or {}).get("zh"), (name or {}).get("en")))) if isinstance(name, dict) else None  # noqa: E731
    bare = lambda t: "".join(sorted(offices(t)))  # noqa: E731  (two seats are one where their offices are the same)

    def terms(card: dict | None, sid: str, title, closed: bool) -> list[dict]:
        """Their posts in the state that are the seat's: the post and the seat share an office, whole (a seat that
        joins two offices is met by either; 副总统 is no term of 总统)."""
        want, state = offices(title), names_of(world.entities.get(sid))
        return [p for p in (card or {}).get("posts") or [] if isinstance(p, dict) and p.get("body") == sid and (p.get("until") is not None) == closed
                and want & offices(p, state)]

    failing: dict[str, str] = {}
    for sid, s in sorted(world.states.items()):
        nation = s.get("nation") if isinstance(s.get("nation"), dict) else {}
        line = []
        for row in nation.get("predecessors") or []:
            card = card_of(row.get("name")) if isinstance(row, dict) else None
            if held_ := terms(card, sid, row.get("title") if isinstance(row, dict) else None, True):
                last = max(held_, key=lambda p: _ym(str(p["until"])))  # of one who held the seat more than once, the last term
                line.append((card["id"], _ym(str(last["since"])), _ym(str(last["until"])), bare(row.get("title"))))
        seat = nation.get("head") if isinstance(nation.get("head"), dict) else {}
        head = card_of(seat.get("name"))
        took = [_ym(str(p["since"])) for p in terms(head, sid, seat.get("title"), False)]
        for (a, _, a_until, _), (b, b_since, _, _) in zip(line, line[1:]):
            if _after(a_until, b_since):
                failing[f"{sid} {a} {b}"] = (f"{traits.name(world, sid)}: its earlier heads {a} and {b} follow one another in nation.predecessors, and {a}'s post "
                                            f"there ends {_show(a_until)}, after {b}'s begins ({_show(b_since)}): a seat has one holder at a time")
        # the sitting head follows the last of them where they hold the same seat (a list of earlier prime ministers
        # says nothing of a president)
        if line and took and line[-1][3] == bare(seat.get("title")) and _after(line[-1][2], min(took)):
            failing[f"{sid} {line[-1][0]} {head['id']}"] = (f"{traits.name(world, sid)}: {line[-1][0]}, the last of its earlier heads, held the post until "
                                                         f"{_show(line[-1][2])}, after the sitting head {head['id']} took office ({_show(min(took))})")
    return debt.settle("succession_clash", failing)


JOINS = re.compile(r"[、，,；;兼暨]")


def offices(title, body: tuple[str, ...] = ()) -> frozenset[str]:
    """The offices a post's or a seat's Chinese words name, each whole: the words without links, brackets and the
    name of the body they are held in (`body`: its names, where the caller knows them: 「第 5 山地步兵旅旅长」 is the
    office 「旅长」 of that brigade), split where offices are joined (、，；兼暨). Two titles are the same office only
    when a part of one is a part of the other, letter for letter: 「总统」 is not in 「副总统」, and is in
    「总统兼武装力量总司令」."""
    words = str((title or {}).get("zh", "") if isinstance(title, dict) else title or "")
    words = re.sub(r"（[^）]*）", "", LINK.sub("", words))
    for name in sorted(body, key=len, reverse=True):
        words = words.replace(name, "")
    return frozenset(part.strip() for part in JOINS.split(words) if part.strip())


def names_of(card: dict | None) -> tuple[str, ...]:
    """A card's Chinese names, full and short: what a post held in it may write before the office."""
    card = card or {}
    short = card.get("short_names") if isinstance(card.get("short_names"), dict) else {}
    return tuple(n for n in ((card.get("names") or {}).get("zh"), short.get("zh")) if isinstance(n, str) and n)


def _show(d: tuple[int, int | None]) -> str:
    return f"{d[0]}.{d[1]:02d}" if d[1] else str(d[0])


# ---- a seat has one holder at a time -----------------------------------------------------------------------------------

TAKES = re.compile(r"^(?:任|出任|升任|调任|接任|担任|回任|改任|转任|兼任)")


def _claims(zh: str, title: str, body: tuple[str, ...]) -> bool:
    """A career entry's Chinese says the person held this office: it opens with the title (after the body's link or
    name and a verb of taking office), whole. The plain form only: a title deep in a sentence is not seen."""
    words = re.sub(r"（[^）]*）", "", LINK.sub("", zh)).strip()
    for name in sorted(body, key=len, reverse=True):
        words = words.replace(name, "")
    words = TAKES.sub("", words.strip())
    return words.startswith(title) and (len(words) == len(title) or words[len(title)] in "，,；;。、 ")


def seat_errors(world, cards: dict) -> list[str]:
    """Where a card seats one person under a title (a force's commander, a state's finance minister: the seats of
    its kind's definition, a title that the card gives to one holder only), nobody else holds that office in that
    body while the sitting holder does, and no two earlier holders at once: a row of `posts` in the same body whose
    words name the office whole (offices), or an entry of a typed career in that body that opens with the title
    (_claims), shares no time with another's beyond the year of the handover. Read from the titles as words, to
    hold what two cards say of one seat to each other; a seat named another way in a sentence is not seen."""
    people = {p.get("id"): p for p in world.person_cards}
    held_in: dict[str, list] = {}     # body → (person, the row's place, the row) for every row of `posts` held in it
    claimed_in: dict[str, list] = {}  # body → (person, the entry) for the post and side entries of typed careers that answer no row
    for pid, p in people.items():
        rows = [r for r in p.get("posts") or [] if isinstance(r, dict)]
        for j, r in enumerate(rows):
            if re.match(DATE, str(r.get("since", ""))):
                held_in.setdefault(str(r.get("body")), []).append((pid, j, r))
        if typed(p):
            answered = {(r.get("body"), f"{r.get('since')}–{r['until'] if r.get('until') is not None else NOW_WORD}") for r in rows}
            for c in entries(p):
                if c.kind in ("post", "side") and c.get("body") and (c.get("body"), c.get("when")) not in answered:
                    claimed_in.setdefault(str(c.get("body")), []).append((pid, c))
    failing: list[str] = []
    for eid, e in cards.items():
        if e.get("kind") == "person":
            continue
        titled: dict[str, set] = {}
        for holder, _seat, _box, _path, title in schema.holders(e):
            if isinstance(title, dict) and isinstance(title.get("zh"), str) and len(offices(title)) == 1:
                titled.setdefault(next(iter(offices(title))), set()).add(holder.get("id") or holder.get("zh"))
        for title, who in titled.items():
            sitting = next(iter(who))
            if len(who) != 1 or sitting not in people:
                continue  # an office several hold (members, judges, deputies), or a holder without a card
            now_ = [r for r in people[sitting].get("posts") or [] if isinstance(r, dict) and r.get("until") is None
                    and (r.get("body") == eid or eid in ((cards.get(r.get("body")) or {}).get("ancestors") or [])) and title in offices(r, names_of(cards.get(r.get("body"))))]
            if len(now_) != 1:
                continue  # the build ties the seat to the holder's posts (atlas/people.py); a row worded another way is not seen
            body = str(now_[0].get("body"))
            called = names_of(cards.get(body))
            terms = []  # (start, end, who, where it is said)
            for pid, j, r in held_in.get(body, []):
                if title in offices(r, called):
                    terms.append((_ym(str(r["since"])), _ym(str(r["until"])) if r.get("until") is not None else (last_year(people[pid]), 12), pid, f"posts[{j}]"))
            for pid, c in claimed_in.get(body, []):
                if _claims(c.get("zh") or "", title, called):
                    terms.append((c.a, c.b if not c.open else (last_year(people[pid]), 12), pid, f"career[{c.i}]"))
            terms.sort(key=lambda t: (t[0][0], t[0][1] or 0, t[2]))
            for n, b in enumerate(terms):
                for a in terms[:n]:
                    if a[2] == b[2] or not _after(a[1], b[0]):
                        continue
                    failing.append(f"{eid}: {title}: {a[2]} ({a[3]}, to {_show(a[1]) if a[1][1] != 12 or a[1][0] != now() else NOW_WORD}) and {b[2]} ({b[3]}, from {_show(b[0])}) "
                                   f"hold the office at once: a seat has one holder at a time (the years of one of them are wrong)")
    return sorted(set(failing))


# ---- rules 1–20: every typed career ------------------------------------------------------------------------------------

BREAKS = ("idle", "sick", "care", "sabbatical", "detained")   # they share no time with work, nor with each other (rule 5)
WORK = ("post", "side", "early")
ENDING = ("removed", "resigned", "defeated")                  # a turn that ends a post
MAY_STAY_OPEN = ("retired", "exile", *BREAKS, "study")        # a state a person may be in now without its being a post of `posts`
HAS_LINE = ("post", "side", "early")
MAY_HAVE_BODY = ("study", "early", "post", "side", "event")   # an event's body is the party joined, the body founded or sworn into
MAY_HAVE_RANK = ("post", "side")                             # a rank is the person's, whatever line the entry is in; early
                                                            # work has one where it is military service (a conscript is a private)
SERVED_ABROAD = ("mission",)                                  # a line that is by its nature served outside the person's state
FALLS = ("removed", "detained")                               # between two ranks, what lets the later be the lower
KEEPS_ITS_OWN = ("party", "organization")                    # a body that keeps its office-holder while the state detains them
CHILD = 16                                                    # an exile before this age is a child carried out of a war
KEYS = ("when", "kind", "step", "line", "tier", "abroad", "body", "rank", "zh", "en")   # the order an entry's keys are written in


@lru_cache(maxsize=None)
def id_kinds(field: str) -> tuple[str, ...]:
    """The kinds of card a career entry's `body` or `abroad` may name: the definition's (schema/types.json PersonFacts
    career), so that the self-check and the build's check of the built card cannot differ."""
    entry = schema.resolve(schema.fields_of(schema._type("PersonFacts"))["career"][0]["of"])  # noqa: SLF001
    return tuple(schema.fields_of(entry)[field][0]["kinds"])
POST_BODIES = ("division", "force", "organization", "party", "bloc")  # the kinds of card a post of `posts` is held in (atlas/people.py BODIES)


class _Atlas:
    """What the rules read of the world besides the person: made once for a run."""

    def __init__(self, world, cards: dict):
        self.world, self.cards = world, cards
        self.founded = founded_of(world)
        self.level = traits.state_level(world)
        self.conflicts = conflicts(world)
        self.by_id = {p.get("id"): p for p in world.person_cards}
        self.orders = {o.get("id"): o for o in world.orders}
        # every rung of every ladder of the atlas: name → [(the ladder's key, its place on it, the rung)]
        self.rungs: dict[str, list[tuple[str, int, dict]]] = {}
        for f in world.forces:
            for key in ("ranks", "enlisted_ranks"):
                for i, r in enumerate(f.get(key) or []):
                    if isinstance(r, dict) and isinstance(r.get("zh"), str):
                        self.rungs.setdefault(r["zh"], []).append((f"{f.get('id')} {key}", i, r))
        # the ladders that are ladders of military rank: those that grade their general officers (M324 `grade`). A
        # corps that "has no ranks, only offices" lists its offices in the same place; nobody is promoted through them
        self.graded = {key for rs in self.rungs.values() for key, _, r in rs if r.get("grade")}
        self.ladder_state = {f"{f.get('id')} {key}": str(f.get("state")) for f in world.forces for key in ("ranks", "enlisted_ranks")}
        self.by_state = ranks.ladders(world)
        # a conflict's names as words (to refuse the old way of naming a war), longest first
        self.war_words = []
        for cid, c in self.conflicts.items():
            names = [(c.get("names") or {}).get("zh"), (c.get("names") or {}).get("en"), *((c.get("aliases") or {}).get("zh") or []), *((c.get("aliases") or {}).get("en") or [])]
            self.war_words += [(n, cid) for n in names if isinstance(n, str) and n.strip()]
        self.war_words.sort(key=lambda nc: (-len(nc[0]), nc))
        self.commanders: dict[str, set[str]] = {}
        for cid, c in self.conflicts.items():
            for side in c.get("sides") or []:
                for pid in (side.get("commanders") or []) if isinstance(side, dict) else []:
                    self.commanders.setdefault(pid, set()).add(cid)

    def kind(self, eid) -> str | None:
        return (self.cards.get(eid) or {}).get("kind")

    def war_years(self, cid: str) -> tuple[int, int]:
        c = self.conflicts[cid]
        a = int(str(c.get("start"))[:4])
        return a, int(str(c["end"])[:4]) if c.get("end") is not None else now()

    def own(self, state: str) -> set[str]:
        """A person's own state, what it lies under and what lies in it: none of them is abroad."""
        return {state, *self.world.ancestors(state)} | {x for x in self.level if state in self.world.ancestors(x)}


def career_errors(world, cards: dict, only: set[str] | None = None) -> list[str]:
    """Rules 1–20 (docs/people-research.md 第六节), on every typed career, or on those of `only` (ids).
    Each finding names the person and the entry; no text of a card is given."""
    atlas = _Atlas(world, cards)
    out: list[str] = []
    for p in world.person_cards:
        if (only is None or p.get("id") in only) and typed(p):
            out += [f"{p.get('id')}: {m}" for m in person_errors(atlas, p)]
    return out


def shape_errors(atlas: _Atlas, es: list[Entry], whole: bool = True) -> list[str]:
    """The rules an entry is held to by itself and by the entries beside it, whoever the person is: which entry has
    which field (rule 1), a turn's one date and a state's span (rule 3), ranks that are rungs and fall only where
    a fall is said (rule 11). `whole`: the entries are a whole career (the first post has no step); a fragment, as
    an example in the docs is, is not held to where its first post stands."""
    out: list[str] = []
    say = out.append
    kinds = _kinds()
    posts_ = _posts(es)
    first_post = posts_[0] if posts_ else None

    # 1. shape: which entry has which field
    for e in es:
        at, k = f"career[{e.i}]", e.kind
        if k not in kinds:
            say(f"{at}.kind {k!r} is no kind of entry ({', '.join(kinds)})")
            continue
        line = e.get("line")
        if k in HAS_LINE and not line:
            say(f"{at}: a {k} says its line of work (line)")
        if line and k not in HAS_LINE and k != "exile":
            say(f"{at}: line is a post's, a side post's or early work's (and may be an exile's); a {k} has none")
        if k == "post" and e is not first_post and not e.get("step") and whole:
            say(f"{at}: a post after the first says how it stands to the post before it (step: {', '.join(schema.values('career_step'))})")
        if e.get("step") and (k != "post" or (e is first_post and whole)):
            say(f"{at}: step is on every post after the person's first, and on nothing else")
        tiered = k == "post" and _sector_has(line, "tier") and not e.get("abroad")
        if tiered and not e.get("tier"):
            say(f"{at}: a post in {_sector(line)} says whether it is at the centre or local (tier), unless it is served abroad")
        if e.get("tier") and not tiered:
            say(f"{at}: tier is on a post in the forces, security, government or justice that is not served abroad, and on nothing else")
        if e.get("rank") and k not in MAY_HAVE_RANK and not (k == "early" and line == "service"):
            say(f"{at}: rank is on a post or a side post (the rank the person reached while in it, whatever its line), or on a call-up "
                f"(early, line: service); {'other early work' if k == 'early' else 'a ' + k} has none")
        if e.get("body") and k not in MAY_HAVE_BODY:
            say(f"{at}: body is a study's, early work's, a post's, a side post's or an event's (the party joined, the body founded); a {k} has none "
                f"(an exile says where by `abroad`)")
        if k in HAS_LINE and line in SERVED_ABROAD and not e.get("abroad"):
            say(f"{at}: line {line} is served outside the person's state and says where (abroad); work at home for an international body is `organisation`")
        if (order := [key for key in KEYS if key in e.raw]) != [key for key in e.raw if key in KEYS]:
            say(f"{at}: its keys are written in the order {', '.join(order)}")
        if k == "event":
            parties = {i for lang in ("zh", "en") for i in LINK.findall(e.get(lang) or "") if atlas.kind(i) == "party"}
            if len(parties) == 1 and not e.get("body"):
                say(f"{at}: an event that links one party ([[{next(iter(parties))}]]: joined, left, led it) says body: {next(iter(parties))}, so that the "
                    f"party's founding year holds it (an oath or an election in another body says that body)")

    # 3. a turn has one date; a state a span, or one year
    for e in es:
        cls = _class(e.kind)
        if cls == "turn" and not e.single:
            say(f"career[{e.i}]: a {e.kind} is a dated event: one date, not a span")
        if cls == "state" and e.single and e.a[1] is not None:
            say(f"career[{e.i}]: a {e.kind} is a span of time: a span, or one year for a short one (not one month)")

    # 11–12. ranks
    ranked = [e for e in es if e.get("rank")]
    for e in ranked:
        rungs = atlas.rungs.get(e.get("rank"))
        if not rungs:
            say(f"career[{e.i}].rank {e.get('rank')!r} is no rung of a rank ladder of the atlas: the ladder's exact name (zh)")
        elif all("until" in r and e.start >= int(str(r["until"])[:4]) for _, _, r in rungs):
            say(f"career[{e.i}].rank {e.get('rank')} left its ladder in {rungs[0][2]['until']}; the entry starts in {e.start}")
    # a rank is the person's and a step the post's: a rise in rank asks nothing of the step (promoted and moved to
    # a lesser post is the commonest setback there is); a fall is on a post that is `down`, or follows a removal
    for e, f in zip(ranked, ranked[1:]):
        places = [(i, j) for la, i, _ in atlas.rungs.get(e.get("rank"), []) for lb, j, _ in atlas.rungs.get(f.get("rank"), []) if la == lb]
        if places and all(j < i for i, j in places) and f.get("step") != "down" and not any(g.kind in FALLS and e.i < g.i < f.i for g in es):
            say(f"career[{f.i}]: {f.get('rank')} is below {e.get('rank')} (career[{e.i}]): a rank falls only on a post whose step is down, or after "
                f"a `removed` or a `detained` between the two")
    return out


@lru_cache(maxsize=None)
def _war_word(word: str) -> tuple[str, re.Pattern | None]:
    """The language a war's name is in, and for an English name the pattern that finds it as whole words: made once a
    name (M327: person_errors made it anew for every entry of every career, ten million times a run)."""
    if re.search(r"[\u4e00-\u9fff]", word):
        return "zh", None
    return "en", re.compile(rf"(?<![A-Za-z]){re.escape(word)}(?![A-Za-z])", re.I)


def person_errors(atlas: _Atlas, p: dict) -> list[str]:
    out: list[str] = []
    say = out.append
    es = entries(p)
    if any(not e.ok for e in es):
        return [f"career[{e.i}].when is YYYY, YYYY.MM, or a span of them (–今 for ongoing)" for e in es if not e.ok]
    state, last = str(p.get("state")), last_year(p)
    born = str((p.get("born") or {}).get("date", ""))
    by = int(born[:4]) if re.match(r"\d{4}", born) else None
    posts_ = _posts(es)
    out += shape_errors(atlas, es)

    # 2. born first, died last
    borns = [e for e in es if e.kind == "born"]
    if len(borns) != 1 or es[0].kind != "born":
        say("the career has exactly one `born`, its first entry")
    elif not es[0].single or f"{es[0].a[0]}.{es[0].a[1] or 0:02d}" != born[:7].replace("-", "."):
        say(f"career[0]: `born` is dated the month of born.date ({born[:7].replace('-', '.')})")
    died = [e for e in es if e.kind == "died"]
    if bool(died) != bool(p.get("died")) or len(died) > 1 or (died and died[0] is not es[-1]):
        say("the career has a `died` exactly when the person has died, as its last entry")
    elif died and (d := str((p.get("died") or {}).get("date", ""))[:7].replace("-", ".")) != f"{died[0].a[0]}.{died[0].a[1] or 0:02d}":
        say(f"career[{died[0].i}]: `died` is dated the month of died.date ({d})")

    # 4, second half. an exile is war, persecution, expulsion: a child's is a war's, and says which
    for e in es:
        if e.kind == "exile" and by is not None and e.start - by < CHILD and not any(i in atlas.conflicts for lang in ("zh", "en") for i in LINK.findall(e.get(lang) or "")):
            say(f"career[{e.i}]: an exile at {e.start - by} links the conflict the child was carried out of ([[cfl_…]]); a family's move for a flood, a dam or a "
                f"closed plant is no exile: it is a clause of the schooling entry")

    # 5. a break shares no time with work, nor with another break
    for i, e in enumerate(es):
        if e.kind in BREAKS:
            for f in es:
                if e.kind == "detained" and f.kind in WORK and atlas.kind(f.get("body")) in KEEPS_ITS_OWN:
                    continue  # a party or an organisation keeps its leader while the state holds them
                if f is not e and (f.kind in WORK or (f.kind in BREAKS and f.i > e.i)) and overlap(e, f):
                    say(f"career[{e.i}] ({e.kind}, {e.get('when')}) shares time with career[{f.i}] ({f.kind}, {f.get('when')}): a break is not "
                        f"held beside work or another break (touching years are fine)")

    # 6. no hole: from the first job on, no two years in a row that no state covers
    work = [e for e in es if e.kind in ("early", "post")]
    if work:
        covered = set()
        for e in es:
            if _class(e.kind) == "state":
                covered.update(range(e.start, e.end + 1))
        run = []
        for y in range(min(e.start for e in work), last + 1):
            if y in covered:
                run = []
            else:
                run.append(y)
                if len(run) == HOLE:
                    say(f"{run[0]}–{y}: no entry covers these years: a gap is written as an entry with its years (idle, care, sick, sabbatical …), never left blank")

    # 7. a turn that ends a post falls where one ends; a worker is dismissed from an early job too (a contest is lost in none)
    seats = [e for e in es if e.kind in ("post", "side", "early")]
    for e in es:
        if e.kind in ENDING and not any((h.kind != "early" or e.kind != "defeated") and ((not h.open and abs(h.end - e.start) <= 1) or (e.kind == "defeated" and h.start <= e.start <= h.end)) for h in seats):
            say(f"career[{e.i}]: a {e.kind} in {e.start} ends no post: it falls on the year a post, side post or early job ends, give or take one"
                + (" (or, a contest lost in office, inside one)" if e.kind == "defeated" else ""))

    # 8. with an open post, no open break
    if any(e.open and atlas.kind(e.get("body")) not in KEEPS_ITS_OWN for e in posts_):
        for e in es:
            if e.open and e.kind in BREAKS:
                say(f"career[{e.i}]: {e.kind} to the present, and the person holds a post now: one of the two has ended")

    # 9. the posts on the card are in the career, once each; in a body that is one unit, no later full post than the one held now
    rows = [r for r in p.get("posts") or [] if isinstance(r, dict)]
    answers: dict[int, Entry] = {}
    for j, r in enumerate(rows):
        when = f"{r.get('since')}–{r['until'] if r.get('until') is not None else NOW_WORD}"
        mine = [e for e in seats if e.get("body") == r.get("body") and e.get("when") == when]
        if len(mine) != 1:
            say(f"posts[{j}] ({r.get('body')}, {when}) is answered by {len(mine)} entries: one entry of kind post or side has the same body and when "
                f"(two rows of one body and one start are answered by the same entry)")
            continue
        answers[j] = mine[0]
    answered = {e.i for e in answers.values()}
    # of the posts the card holds now the first is the main one (docs: 现任的排在前，第一条是主要职务) and is a `post`; the
    # others are `side` if taken up beside it, `post` if older than it. The card decides, not the writer.
    now_rows = [j for j, r in enumerate(rows) if r.get("until") is None]
    for n, j in enumerate(now_rows):
        if j not in answers or (n and answers[j] is answers.get(now_rows[0])):
            continue
        # held beside the main post from the day it was taken up: a side post. Held before the main post began (a
        # member of parliament since 2039 who became minister in 2047): it was their post then, and is one still.
        older = n and now_rows[0] in answers and _after(answers[now_rows[0]].a, answers[j].a)
        want = "post" if n == 0 or older else "side"
        if answers[j].kind != want:
            say(f"career[{answers[j].i}] answers posts[{j}], " + ("the first post the card holds now: it is the main one, kind post" if n == 0 else
                "a post the card holds now that began before its main post did: kind post (it was their post then)" if older else
                "a post the card holds now, taken up beside its main post: kind side (the first row of `posts` is the main post)"))
    for j, mine in answers.items():
        # a state, a province or a city is no one unit: a member of its parliament who is later its minister holds
        # both, and each row has its entry. A force, a party, a body is: a later full post there that the card does
        # not hold now would make the post held now the earlier one.
        if rows[j].get("until") is None and atlas.kind(rows[j].get("body")) != "division":
            for e in es:
                if e.kind == "post" and e.i not in answered and e.get("body") == rows[j].get("body") and _after(e.a, mine.a):
                    say(f"career[{e.i}] is a post in {rows[j].get('body')} that starts after the post held there now (career[{mine.i}]) and answers no row of `posts`")

    # 5, second half. two full posts share no more than a handover, unless the card itself holds both
    full = _posts(es)
    for i, e in enumerate(full):
        for f in full[i + 1:]:
            shared = min(e.end, f.end) - max(e.start, f.start)
            if shared > SHARED and not (e.i in answered or f.i in answered):
                say(f"career[{e.i}] ({e.get('when')}) and career[{f.i}] ({f.get('when')}) are both of kind post and share {shared} years: the one held beside "
                    f"the other is a `side` (a post that answers a row of `posts` may run beside another: a member of parliament who was a minister)")

    for e in es:
        if not e.open or e.i in answered:
            continue
        if e.kind in ("post", "side") and atlas.kind(e.get("body")) not in POST_BODIES:
            continue  # work to the present in a body that has no card of a kind a post is held in: `posts` cannot list it
        if e.kind not in MAY_STAY_OPEN:
            say(f"career[{e.i}] ({e.kind}) runs to the present and answers no post the card holds now (posts: same body, since {e.get('when').split('–')[0]})")

    # 12. the card's rank is the last the career states, and was reached from below
    ranked = [e for e in es if e.get("rank")]
    rank = (p.get("rank") or {}).get("zh") if isinstance(p.get("rank"), dict) else None
    standing = p.get("rank_standing")
    if rank and standing in (None, "former"):
        own = ranks.rung_of(rank, ranks.state_rungs(atlas.world, state, atlas.by_state)) if standing is None else \
            ranks.rung_of(rank, {z: rs[0][2] for z, rs in atlas.rungs.items()})
        if own is not None:
            if not ranked:
                say(f"the card's rank is {own['zh']} and no entry states a rank: the entry where it was reached says rank: {own['zh']}")
            elif ranked[-1].get("rank") != own["zh"]:
                say(f"career[{ranked[-1].i}].rank is {ranked[-1].get('rank')}, the last the career states; the card's rank is {own['zh']}")
            elif standing is None:
                places = [(lad, i) for lad, i, _ in atlas.rungs.get(own["zh"], [])]
                mine = [(lad, i) for lad, i in places if atlas.ladder_state.get(lad) == state]  # the rung on their own state's ladders: another state's may share its name
                senior = mine and min(i for _, i in mine) >= SENIOR_RUNG and any(lad in atlas.graded for lad, _ in mine)
                lower = any(la == lb and i < j for e in ranked[:-1] for la, i, _ in atlas.rungs.get(e.get("rank"), []) for lb, j in places)
                # a man who came over from another force of the same state (the army's nest leader put over a checkpoint
                # of the guard) rose on that force's ladder: its rung counts as lower by its place from the bottom
                crossed = bool(mine) and any(atlas.ladder_state.get(la) == state and i < max(j for _, j in mine)
                                             for e in ranked[:-1] for la, i, _ in atlas.rungs.get(e.get("rank"), []))
                direct = any(r.get("appointed") for lad, _, r in atlas.rungs.get(own["zh"], []) if atlas.ladder_state.get(lad) == state)
                if senior and not lower and not crossed and not direct:  # a rung people are also put straight into (schema: ranks[].appointed)
                    say(f"the card's rank is {own['zh']}, the third rung of its ladder or higher, and no earlier entry states a lower rank: a rank is reached from one below")

    # 13–14. bodies and hosts
    own_states = atlas.own(state)
    for e in es:
        for field in ("body", "abroad"):
            eid = e.get(field)
            if eid is None:
                continue
            if eid not in atlas.cards:
                say(f"career[{e.i}].{field} {eid} is no card")
            elif atlas.kind(eid) not in id_kinds(field):
                say(f"career[{e.i}].{field} {eid} is a {atlas.kind(eid)}: it names a {' or '.join(id_kinds(field))} (schema/types.json PersonFacts career)")
            elif eid in atlas.founded and e.start < atlas.founded[eid]:
                say(f"career[{e.i}] starts in {e.start}, and its {field} {eid} was founded in {atlas.founded[eid]}")
        eid = e.get("abroad")
        if eid in atlas.cards:
            k = atlas.kind(eid)
            if k == "division" and (eid not in atlas.level or eid in own_states):
                say(f"career[{e.i}].abroad {eid}: abroad is another state-level body: not the person's own state, what it lies under or what lies in it, and not a town or province")
            elif k == "organization" and (atlas.cards[eid].get("state") in own_states):
                say(f"career[{e.i}].abroad {eid} is an organisation of the person's own state: abroad is a host outside it")

    # every link of an entry is one the text can carry (the id grammar `loose` of schema/card.json, people.RULES["link"]) and is to a card: a party international
    # or a bloc has a card and no link in text, and is named in words like anything without a card
    # (the site would show the brackets; verify.py refuses them in the built text, this says so before a build)
    link_any = re.compile(r"\[\[([^\[\]]+)\]\]")
    for e in es:
        for target in sorted({t for lang in ("zh", "en") for t in link_any.findall(e.get(lang) or "")}):
            if target not in atlas.cards:
                say(f"career[{e.i}] links [[{target}]], which is no card: name it in words")
            elif target.startswith("ord_"):  # an order has a record and no page of its own on the site
                say(f"career[{e.i}] links [[{target}]], an order, which no text can link: name it in words")
            elif not re.fullmatch(schema.ids()["loose"], target):
                say(f"career[{e.i}] links [[{target}]], a card that text does not link: name it in words")

    # 15. a war is named by its link, in its years
    linked_wars: set[str] = set()
    for e in es:
        texts = {l: e.get(l) if isinstance(e.get(l), str) else "" for l in ("zh", "en")}
        for cid in {i for t in texts.values() for i in LINK.findall(t)} & set(atlas.conflicts):
            linked_wars.add(cid)
            a, b = atlas.war_years(cid)
            if not years_meet(e.start, e.end, a, b):
                say(f"career[{e.i}] ({e.get('when')}) links {cid}, which ran {a}–{b if atlas.conflicts[cid].get('end') is not None else NOW_WORD}: the entry's years do not meet the war's")
        bare = {l: LINK.sub("", t) for l, t in texts.items()}
        for word, cid in atlas.war_words:
            lang, whole = _war_word(word)
            if (word in bare[lang]) if lang == "zh" else whole.search(bare[lang]):
                say(f"career[{e.i}].{lang} names {cid} in words: a war is named by its link ([[{cid}]])")
                break
    for cid in sorted(atlas.commanders.get(p.get("id"), set()) - linked_wars):
        say(f"{cid} lists them among its commanders, and no entry of the career links it ([[{cid}]])")

    # 16. an entry that links another person and names a body: that person was there
    for e in es:
        if not e.get("body"):
            continue
        for other in {i for l in ("zh", "en") for i in LINK.findall(e.get(l) or "")}:
            q = atlas.by_id.get(other)
            if q is None or other == p.get("id") or not typed(q):
                continue
            there = any(f.get("body") == e.get("body") and years_meet(e.start, e.end, f.start, f.end) for f in entries(q))
            there = there or any(isinstance(r, dict) and r.get("body") == e.get("body") and re.match(r"\d{4}", str(r.get("since", "")))
                                 and years_meet(e.start, e.end, int(str(r["since"])[:4]), int(str(r["until"])[:4]) if r.get("until") is not None else last_year(q))
                                 for r in q.get("posts") or [])
            if not there:
                say(f"career[{e.i}] links {other} in {e.get('body')} ({e.get('when')}), and {other}'s career and posts place them in that body in none of those years")

    # 17–18. honours stand: the career is written around them
    started = min((e.start for e in work), default=None)
    for j, h in enumerate(p.get("honours") or []):
        if not isinstance(h, dict):
            continue
        years = [y for y in [*(h.get("years") or []), *(h.get("grade_years") or [])] if isinstance(y, int)]
        free = bool((atlas.orders.get(h.get("order")) or {}).get("before_work"))  # may be held before a first job (schema: order.before_work)
        for y in years:
            if not free and (started is None or y < started):
                say(f"honours[{j}] ({y}) is before the first job of the career" + (f" ({started})" if started is not None else ""))
            for e in es:
                if e.kind in ("detained", "idle") and e.start < y < e.end:
                    say(f"honours[{j}] ({y}) falls inside career[{e.i}] ({e.kind}, {e.get('when')}): an honour is not conferred on someone detained or without a post; the break is placed elsewhere")
        war = (atlas.orders.get(h.get("order")) or {}).get("conflict")
        if war in atlas.conflicts and war not in linked_wars:
            say(f"honours[{j}] ({h.get('order')}) is given for {war}, and no entry of the career links it ([[{war}]])")

    # 19–20. length and substance
    held_to = bands(atlas.world, state)
    a = age(p)
    if held_to and a is not None:
        ln = held_to["length"]
        least = ln["least"][_age_band(a, AGE_BANDS)]
        if not least <= len(es) <= ln["most"]:
            say(f"the career has {len(es)} entries; at {a} it has {least} to {ln['most']} ({REL} families.{held_to['family']}.length)")
    from . import people as P  # noqa: PLC0415
    plain = lambda e: P.render(e.get("zh") or "", atlas.cards, "zh")  # noqa: E731
    for e in es:
        least = ENTRY_ZH if _class(e.kind) == "state" else TURN_ZH
        if len(plain(e)) < least:
            say(f"career[{e.i}].zh is {len(plain(e))} characters: a {e.kind} says " + (f"where and what, in {least} or more" if least == ENTRY_ZH else f"what happened, in {least} or more"))
    if posts_ and median(len(plain(e)) for e in posts_) < POST_ZH:
        say(f"the posts' entries have a median of {median(len(plain(e)) for e in posts_):g} characters (zh): {POST_ZH} or more: the unit, and where it matters why they moved")
    return out


EXAMPLES = ("docs/people-research.md", "pipeline/tools/briefs/careers.md")
EXAMPLE = re.compile(r"^\s*- (\{when: .*\})\s*$")


def example_errors(world) -> list[str]:
    """The career entries the documents show a writer are entries the rules pass (M318 review S2: the documented
    example was refused by the check it documented). Every run of lines `- {when: …}` in EXAMPLES is read as
    entries and held to shape_errors: the fields each kind has, their order, the dates, ranks that are rungs of a
    ladder and fall only where a fall is said. A run that opens with `born` is a whole career. What an example
    cannot show (a body's card, its founding year, the person's posts) is not held: its ids may be placeholders."""
    atlas, out = _Atlas(world, {}), []
    for rel in EXAMPLES:
        path = ROOT / rel
        if not path.exists():
            out.append(f"{rel} is missing: it shows writers the entries of a career (atlas/careers.py EXAMPLES)")
            continue
        runs: list[list[tuple[int, str]]] = [[]]
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if m := EXAMPLE.match(line):
                runs[-1].append((n, m.group(1)))
            elif runs[-1]:
                runs.append([])
        if not any(runs):
            out.append(f"{rel} shows no entry of a career (a line `- {{when: …}}`): the document writers follow gives an example the rules pass")
        for run in filter(None, runs):
            try:
                raws = [yaml.safe_load(text) for _, text in run]
            except yaml.YAMLError:
                out.append(f"{rel}:{run[0][0]}: the example entries do not read as YAML")
                continue
            es = [Entry(i, raw, now()) for i, raw in enumerate(raws)]
            if bad := [e for e in es if not e.ok]:
                out.append(f"{rel}:{run[bad[0].i][0]}: an example entry's when is YYYY, YYYY.MM, or a span of them")
                continue
            out += [f"{rel}:{run[0][0]}: the example is refused by the rule it shows: {m}" for m in shape_errors(atlas, es, whole=es[0].kind == "born")]
    return out


def war_name_errors(world) -> list[str]:
    """A conflict's English name and aliases carry no article: the sentence that names the war has its own ("after the
    [[cfl_…]]"), so a name that begins with one reads "after The Great Sundering" wherever it is linked (M318
    review S6)."""
    out = []
    for cid, c in conflicts(world).items():
        for name in [(c.get("names") or {}).get("en"), *((c.get("aliases") or {}).get("en") or [])]:
            if isinstance(name, str) and re.match(r"(?:The|A|An) ", name):
                out.append(f"{cid}: its English name {name!r} begins with an article: a conflict's name has none; text writes \"the [[{cid}]]\" (docs/names.md)")
    return out


def commander_errors(world) -> list[str]:
    """A conflict's commanders were of age in its years: each person a side lists among its commanders was 18 or
    more before the war ended (it lists who commanded then, not who commands the same force today: rule 15 asks each
    of them for an entry that links the war in its years; M318 review note 10)."""
    born = {p.get("id"): int(str((p.get("born") or {}).get("date"))[:4]) for p in world.person_cards if re.match(r"\d{4}", str((p.get("born") or {}).get("date", "")))}
    out = []
    for cid, c in conflicts(world).items():
        end = int(str(c["end"])[:4]) if c.get("end") is not None else now()
        for side in c.get("sides") or []:
            for pid in (side.get("commanders") or []) if isinstance(side, dict) else []:
                if pid in born and born[pid] + P_FROM_AGE > end:
                    out.append(f"{cid}: {pid} is among its commanders and was {end - born[pid]} when it ended ({end}): a side lists who commanded in the war's "
                               f"years (who commands the force today is on the force's card)")
    return out


def award_errors(world) -> list[str]:
    """Rule 18's other half, on every person: an order that states the war it is given for (`conflict`) is the card of
    a conflict, and no award of it is dated before that war began."""
    wars, out = conflicts(world), []
    began = {}
    for o in world.orders:
        if "conflict" in o:
            if o["conflict"] not in wars:
                out.append(f"{o.get('id')}: conflict {o['conflict']!r} is no conflict card (world/conflicts.yaml)")
            else:
                began[o.get("id")] = int(str(wars[o["conflict"]].get("start"))[:4])
    for p in world.person_cards:
        for j, h in enumerate(p.get("honours") or []):
            if isinstance(h, dict) and h.get("order") in began:
                for y in [*(h.get("years") or []), *(h.get("grade_years") or [])]:
                    if isinstance(y, int) and y < began[h["order"]]:
                        out.append(f"{p.get('id')}: honours[{j}] ({h['order']}) is dated {y}; the war it is given for began in {began[h['order']]}")
    return out
