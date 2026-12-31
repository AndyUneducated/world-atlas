"""Elections on the territory, city and district cards, from world/politics.yaml: each district's vote in
the territorial election, from the parties' target shares in the territory leaned by the district's
industries, languages, ages, income and density; the territorial legislature and every city council,
seated by their territory's electoral system; the government each forms, its cabinet, and the
officeholders (governor, premier, speaker, leader of the opposition, chief justice, mayors and council
speakers). A state's legislature is elected by its cities, each of which (having no districts) is its own
council's only ward; the cities of a state without one have appointed bodies (appointed_councils). Parties
become entities of their own, with who their voters are. Runs after economy.annotate, on the whole world's
entities."""
from __future__ import annotations

import json
import math
import os

import numpy as np
import yaml

from . import partyorg, schema
from .common import largest_remainder as _hamilton, stable_seed, warn
from .economy import rake
from .world import World


def level(v: float) -> float:
    """A share or a vote as two parties are compared by it (M316, docs/platforms.md): rounded to nine places. The
    model works them out with exp and pow, whose last digit differs between machines; two parties that the model gives
    the same share then differ in that digit alone, and came out in one order on Linux and the other on a Mac. Rounded,
    they are equal, and the sort (which is stable) leaves them in the order of the sources."""
    return round(float(v), 9)
SPLIT = 0.3  # a party with this share of a top-two race's vote stands two candidates
RUNOFF_NOISE = 0.04  # the general election's own swing, at most, either way (log share)


def _rng(key: str) -> np.random.Generator:
    return np.random.default_rng(stable_seed("politics:" + key))


def _langs(entities: dict, eid: str) -> dict[str, float]:
    """The first languages of a place's people (shares), or Chinese where it has no demographics."""
    return entities[eid].get("demographics", {}).get("languages", {"zh": 100})


def _divisor(votes: dict[str, float], seats: int, first: float, step: float) -> dict[str, int]:
    """Highest averages: D'Hondt (first 1, step 1) or Sainte-Laguë (first 1, step 2)."""
    out = {k: 0 for k in votes}
    for _ in range(seats):
        k = max(votes, key=lambda k: (votes[k] / (first + step * out[k]), votes[k]))
        out[k] += 1
    return out


def _features(world: World, did: str, e: dict, gdp_mean: float) -> dict[str, float]:
    d = world.divisions[did]
    parent = world.divisions.get(d.get("parent", ""), {})
    traits = {**parent.get("traits", {}), **d.get("traits", {})}
    f: dict[str, float] = {}
    for w, k in zip((1.0, 0.6, 0.4, 0.3), traits.get("industries", [])):
        k = "herding" if k == "pastoral" else k  # herders vote alike, whatever they herd
        f[k] = f.get(k, 0) + w
    dm = e.get("demographics", {})
    for lg, v in dm.get("languages", {}).items():
        f["lang:" + lg] = v / 100
    young, _, old = dm.get("age", (15, 66, 19))
    f["young"], f["old"] = young / 100, old / 100
    gdp = e.get("economy", {}).get("gdp_per_capita_usd", gdp_mean)
    f["income"] = math.log(max(gdp, 1) / gdp_mean)
    f["urban"] = math.log10(max(d["population"] / d["area_km2"], 0.1))
    f["lat"] = float(e["center"][1])
    f["city:" + d["parent"]] = 1.0
    if d.get("special_status"):
        f["status:" + d["special_status"]] = 1.0
    if parent.get("special_status"):
        f["status:" + parent["special_status"]] = 1.0
    return f


def _shares(lean: dict[str, dict[str, float]], feats: dict[str, float], mean: dict[str, float],
            base: dict[str, float], noise: dict[str, float]) -> dict[str, float]:
    score = {p: math.log(base[p]) + noise[p] + sum(c * (feats.get(k, 0) - mean.get(k, 0)) for k, c in lean[p].items())
             for p in base}
    top = max(score.values())
    ex = {p: math.exp(s - top) for p, s in score.items()}
    total = sum(ex.values())
    return {p: v / total for p, v in ex.items()}


class _Territory:
    """One territory's districts, their vote shares and turnout in the territorial election."""

    def __init__(self, world: World, entities: dict, tid: str, model: dict):
        self.tid, self.world, self.model = tid, world, model
        leg = model["legislatures"][tid]
        self.leg = leg
        self.parties = {p["id"]: p for p in model["parties"] if tid in p.get("targets", {})}
        self.lean = {pid: p.get("lean", {}) for pid, p in self.parties.items()}
        self.districts = [did for did in world.divisions if world.is_leaf(did) and tid in world.ancestors(did)]
        self.centers = {did: entities[did]["center"] for did in self.districts}
        pops = {did: world.divisions[did]["population"] for did in self.districts}
        gdp_mean = sum(entities[d].get("economy", {}).get("gdp_per_capita_usd", 0) * pops[d] for d in self.districts) / sum(pops.values())
        self.feats = {did: _features(world, did, entities[did], gdp_mean) for did in self.districts}
        keys = {k for f in self.feats.values() for k in f}
        self.mean = {k: sum(self.feats[d].get(k, 0) * pops[d] for d in self.districts) / sum(pops.values()) for k in keys}
        amp = model["perturbation"]
        self.noise = {did: {p: float(_rng(did + p).uniform(-1, 1)) * amp["vote"] for p in self.parties} for did in self.districts}
        t0 = leg["turnout"]
        self.turnout = {}
        for did in self.districts:
            f = self.feats[did]
            t = (t0 + 0.6 * (f["old"] - self.mean["old"]) + 0.03 * f["income"] + float(_rng("turnout" + did).uniform(-1, 1)) * amp["turnout"]
                 + leg.get("turnout_status", {}).get(next((k[7:] for k in f if k.startswith("status:")), ""), 0))
            self.turnout[did] = float(np.clip(t, 0.35, 0.97))
        self.voters = {did: pops[did] * model["electorate_share"] * self.turnout[did] for did in self.districts}
        # the targets are the territory's result: scale each party's base until the districts add up to them
        target = {p: self.parties[p]["targets"][tid] for p in self.parties}
        tsum = sum(target.values())
        target = {p: v / tsum for p, v in target.items()}
        base = dict(target)
        for _ in range(40):
            got = self._total(base)
            base = {p: base[p] * (target[p] / got[p]) ** 0.9 for p in base}
        self.base = base
        self.vote = {did: _shares(self.lean, self.feats[did], self.mean, base, self.noise[did]) for did in self.districts}

    def _total(self, base: dict[str, float]) -> dict[str, float]:
        tot = {p: 0.0 for p in base}
        for did in self.districts:
            s = _shares(self.lean, self.feats[did], self.mean, base, self.noise[did])
            for p, v in s.items():
                tot[p] += v * self.voters[did]
        total = sum(tot.values())
        return {p: v / total for p, v in tot.items()}

    def votes(self, dids: list[str], roll: str | None = None) -> dict[str, float]:
        """Votes cast for each party across these districts; with roll, only by speakers of that language,
        whose votes lean further by each party's `roll` term."""
        tot = {p: 0.0 for p in self.parties}
        for did in dids:
            share = self.vote[did]
            n = self.voters[did]
            if roll:
                n *= self.feats[did].get("lang:" + roll, 0)
                lean = {p: math.exp(self.parties[p].get("roll", 0)) for p in self.parties}
                z = sum(share[p] * lean[p] for p in share)
                share = {p: share[p] * lean[p] / z for p in share}
            for p, v in share.items():
                tot[p] += v * n
        return tot

    def wards(self, dids: list[str], seats: int, key: str) -> dict[str, int]:
        """First-past-the-post wards: `seats` shared out among the districts by population, each ward's vote
        its district's leaned a little either way; seats won by each party."""
        per = _hamilton({d: self.world.divisions[d]["population"] for d in dids}, seats, minimum=0)
        won = {p: 0 for p in self.parties}
        amp = self.model["perturbation"]["ward"]
        for did in dids:
            for w in range(per[did]):
                if per[did] == 1:
                    s = self.vote[did]
                else:
                    s = {p: v * math.exp(float(_rng(f"{key}:{did}:{w}:{p}").uniform(-1, 1)) * amp) for p, v in self.vote[did].items()}
                won[max(s, key=s.get)] += 1
        return won

    def runoff(self, share: dict[str, float], key: str) -> tuple[tuple[str, float], tuple[str, float]]:
        """A top-two race: every party stands a candidate, a party with SPLIT of the vote or more stands two
        who share it; the two leading candidates go on to the general election, where the other candidates'
        voters go to whichever finalist is nearer them on the spectrum (half each between two of one party).
        The winner and the runner-up, each with their party and share of the general election."""
        cands = []
        for p, v in share.items():
            if v >= SPLIT:
                f = float(_rng(f"{key}:split:{p}").uniform(0.5, 0.7))
                cands += [(p, v * f), (p, v * (1 - f))]
            elif v > 0:
                cands.append((p, v))
        cands.sort(key=lambda c: -level(c[1]))
        (a, va), (b, vb) = cands[0], cands[1] if len(cands) > 1 else (cands[0][0], 0.0)
        spec = {p: self.parties[p]["spectrum"] for p in share}
        for p, v in cands[2:]:
            wa, wb = math.exp(-abs(spec[p] - spec[a])), math.exp(-abs(spec[p] - spec[b]))
            va, vb = va + v * wa / (wa + wb), vb + v * wb / (wa + wb)
        va *= math.exp(float(_rng(key + ":general").uniform(-1, 1)) * RUNOFF_NOISE)
        top = sorted(((a, va), (b, vb)), key=lambda c: -level(c[1]))
        return (top[0][0], top[0][1] / (va + vb)), (top[1][0], top[1][1] / (va + vb))

    def top_two(self, dids: list[str], seats: int, key: str) -> tuple[dict[str, int], int]:
        """Single-member seats shared out among the districts by population, each elected by a top-two race on
        its district's vote leaned a little either way. A district too small for a seat votes with the
        nearest one that has seats (in its own city if it can); seats won by each party, and how many
        general elections were between two candidates of one party."""
        per = _hamilton({d: self.world.divisions[d]["population"] for d in dids}, seats, minimum=0)
        hosts = [d for d in dids if per[d]]
        voters = {d: [d] for d in hosts}
        for d in dids:
            if not per[d]:
                near = [h for h in hosts if self.world.divisions[h]["parent"] == self.world.divisions[d]["parent"]] or hosts
                voters[min(near, key=lambda h: math.dist(self.centers[h], self.centers[d]))].append(d)
        won = {p: 0 for p in self.parties}
        amp = self.model["perturbation"]["ward"]
        same = 0
        for did in hosts:
            n = sum(self.voters[d] for d in voters[did])
            vote = {p: sum(self.vote[d][p] * self.voters[d] for d in voters[did]) / n for p in self.parties}
            for w in range(per[did]):
                s = {p: v * math.exp(float(_rng(f"{key}:{did}:{w}:{p}").uniform(-1, 1)) * amp) for p, v in vote.items()}
                z = sum(s.values())
                (a, _), (b, _) = self.runoff({p: v / z for p, v in s.items()}, f"{key}:{did}:{w}")
                won[a] += 1
                same += a == b
        return won, same

    def seat(self, dids: list[str], seats: int, system: str, key: str) -> tuple[dict[str, int], dict[str, float], dict]:
        """Seats won by each party in a legislature elected by these districts, the votes behind them, and
        notes on the count (constituency and list seats, reserved seats)."""
        leg = self.leg
        votes = self.votes(dids)
        total = sum(votes.values())
        share = {p: v / total for p, v in votes.items()}
        extra: dict = {}
        if system == "mmp":
            const = self.wards(dids, len(dids) if key == self.tid else max(1, round(seats / 2)), key)
            ok = {p: votes[p] for p in votes if share[p] >= leg["threshold"] or const[p] > 0}
            prop = _divisor(ok, seats, 1, 2)
            won = {p: max(prop.get(p, 0), const[p]) for p in votes}
            extra = {"constituency": {p: n for p, n in const.items() if n}, "overhang": sum(won.values()) - seats}
        elif system == "fptp":
            won = self.wards(dids, seats, key)
        elif system == "pr_reserved":
            lang = leg["reserved_language"]
            speakers = sum(self.feats[d].get("lang:" + lang, 0) * self.world.divisions[d]["population"] for d in dids)
            pop = sum(self.world.divisions[d]["population"] for d in dids)
            reserved = leg["reserved"] if key == self.tid else (round(seats * speakers / pop * leg["reserved_city_share"]) if speakers / pop >= 0.1 else 0)
            ok = {p: votes[p] for p in votes if share[p] >= leg["threshold"]}
            won = {p: 0 for p in votes}
            for p, n in _divisor(ok, seats - reserved, 1, 1).items():
                won[p] += n
            if reserved:
                roll = self.votes(dids, roll=lang)
                for p, n in _divisor(roll, reserved, 1, 2).items():
                    won[p] += n
                extra = {"reserved": reserved, "reserved_won": {p: n for p, n in _divisor(roll, reserved, 1, 2).items() if n}}
        elif system == "pr_regional":
            if key == self.tid:
                groups: dict[str, list[str]] = {}
                for d in dids:
                    groups.setdefault(self.world.divisions[d]["parent"], []).append(d)
            else:
                groups = leg.get("councils", {}).get(key, {}).get("constituencies") or {key: dids}
            per = _hamilton({g: sum(self.world.divisions[d]["population"] for d in ds) for g, ds in groups.items()}, seats, minimum=2)
            won = {p: 0 for p in votes}
            for g, ds in groups.items():
                for p, n in _hamilton(self.votes(ds), per[g]).items():
                    won[p] += n
            extra = {"constituencies": len(groups)}
        elif system == "top_two":
            won, same = self.top_two(dids, seats, key)
            extra = {"same_party": same}
        else:
            raise ValueError(f"{self.tid}: unknown electoral system {system}")
        return won, share, extra


def _coalition(won: dict[str, int], share: dict[str, float], parties: dict[str, dict], cost: dict) -> list[str]:
    """The government, largest party first: of the winning coalitions with no member to spare, the one
    with the least cost: its left-right span, plus a cost for each partner beyond the first and another
    if the largest party is left out."""
    seated = [p for p in won if won[p]]
    need = sum(won.values()) // 2 + 1
    largest = max(seated, key=lambda p: (won[p], share[p]))
    best = None
    for mask in range(1, 1 << len(seated)):
        group = [p for k, p in enumerate(seated) if mask >> k & 1]
        if len(group) > 5:
            continue
        seats = sum(won[p] for p in group)
        if seats < need or any(seats - won[p] >= need for p in group):
            continue
        spec = [parties[p]["spectrum"] for p in group]
        score = max(spec) - min(spec) + cost["partner"] * (len(group) - 1) + (0 if largest in group else cost["without_largest"])
        rank = (round(score, 6), -seats)
        if best is None or rank < best[0]:
            best = (rank, group)
    group = best[1] if best else [largest]
    return sorted(group, key=lambda p: (-won[p], -level(share[p])))


def _full(lang: str, given: list, family: list) -> dict:
    return ({"zh": family[0] + given[0], "en": f"{family[1]} {given[1]}"} if lang == "zh"
            else {"zh": f"{given[1]}·{family[1]}", "en": f"{given[0]} {family[0]}"})


def _person(rng: np.random.Generator, pools: dict, lang: str, taken: set[str]) -> dict:
    """A name from the language's pools that no one else has yet. A pool's later names (more: one stage, or a list of
    stages) join a stage at a time, each only once every name before it is taken, so that adding them renames no one."""
    pool = pools[lang]
    given, family = pool["given"], pool["family"]
    stages = pool.get("more", [])
    stages = [stages] if isinstance(stages, dict) else list(stages)
    while True:
        name = _full(lang, given[int(rng.integers(len(given)))], family[int(rng.integers(len(family)))])
        if name["en"] not in taken:
            taken.add(name["en"])
            return name
        if all(_full(lang, g, f)["en"] in taken for g in given for f in family):
            if not stages:
                raise ValueError(f"politics: the {lang} names are used up; give the pool another stage (more: given, family)")
            stage = stages.pop(0)
            given, family = given + stage.get("given", []), family + stage.get("family", [])


def seats_held_in(seats_held: dict, at: str, chamber: dict, i: int) -> None:
    """A party's groups in a further chamber (chambers: of a legislature, M181) count among its seats there."""
    for g in chamber.get("groups", []):
        if (p := g.get("party")) in seats_held:
            seats_held[p].append({"at": at, "seats": g["seats"], "of": chamber["seats"], "chamber": i})


def _chamber(won: dict[str, int], share: dict[str, float], extra: dict, gov: list[str]) -> dict:
    parties = sorted((p for p in won if won[p] or share[p] >= 0.01), key=lambda p: (-won[p], -level(share[p])))
    return {
        "seats": sum(won.values()),
        "parties": [{"id": p, "seats": won[p], "vote": round(100 * share[p], 1)} for p in parties],
        "government": gov,
        **({"constituency": extra["constituency"]} if extra.get("constituency") else {}),
        **({"overhang": extra["overhang"]} if extra.get("overhang") else {}),
        **({"reserved": extra["reserved"], "reserved_won": extra["reserved_won"]} if extra.get("reserved") else {}),
        **({"same_party": extra["same_party"]} if "same_party" in extra else {}),
    }


def _lang(rng: np.random.Generator, langs: dict[str, float], pools: dict) -> str:
    """One of the place's first languages that has a name pool, drawn by its share."""
    pool = [lg for lg in langs if lg in pools] or ["zh"]
    weights = np.array([langs.get(lg, 1) for lg in pool], dtype=float)
    return pool[int(rng.choice(len(pool), p=weights / weights.sum()))]


def _body(key: str) -> str:
    """The body a draw key belongs to, its second part (office:div_x…:3 belongs to div_x…): the id the key names, read
    by the grammar of an id (schema.id_in), else the part as written (a key that names no card)."""
    return schema.id_in(key) or (key.split(":")[1] if ":" in key else key)


LANG_NAMES = {lang: (row["zh"], row["en"]) for lang, row in schema.names("name_lang").items()}  # one list: schema/enums.json
# features read the same both ways: a negative lean is a lean towards the other pole
BIPOLAR = {
    "urban": ({"zh": "城市选民", "en": "City dwellers"}, {"zh": "乡村选民", "en": "Rural voters"}),
    "income": ({"zh": "高收入者", "en": "Higher earners"}, {"zh": "低收入者", "en": "Lower earners"}),
    "lat": ({"zh": "北部选民", "en": "The north"}, {"zh": "南部选民", "en": "The south"}),
}
BASE_MIN = 0.05  # log-odds a party gains or loses across one spread of the feature, to be named


def _base_label(world: World, entities: dict, key: str) -> dict:
    if key == "young":
        return {"zh": "年轻选民", "en": "Young voters"}
    if key == "old":
        return {"zh": "年长选民", "en": "Older voters"}
    if key.startswith("lang:"):
        zh, en = LANG_NAMES[key[5:]]
        return {"zh": f"{zh}母语者", "en": f"{en} speakers"}
    if key.startswith("status:"):
        return {"zh": "公社居民", "en": "Commune residents"} if key == "status:commune" else {"zh": key[7:], "en": key[7:]}
    if key.startswith("city:"):
        n = entities[key[5:]]["names"]
        return {"zh": f"{n['zh']}的选民", "en": f"Voters in {n['en']}"}
    ind = world.economy.get("industries", {}).get(key, {"zh": key, "en": key})
    return {"zh": f"{ind['zh']}地区", "en": f"{ind['en']} areas"}


def _base(world: World, entities: dict, effect: dict[str, float]) -> dict:
    """Who a party's voters are: the features that lean its vote most, each its lean times the feature's
    spread among the districts (strongest first), and the groups where it does worst."""
    strong, weak = [], []
    for k, v in sorted(effect.items(), key=lambda kv: -abs(kv[1])):
        if abs(v) < BASE_MIN:
            continue
        if k in BIPOLAR:
            strong.append(BIPOLAR[k][0 if v > 0 else 1])
            weak.append(BIPOLAR[k][1 if v > 0 else 0])
        elif v > 0:
            strong.append(_base_label(world, entities, k))
        else:
            weak.append(_base_label(world, entities, k))
    return {"strong": strong[:5], "weak": weak[:3]}


class _People:
    """Officeholders' names, drawn once each and never twice."""

    def __init__(self, model: dict, entities: dict, registry: list[dict] | None = None):
        self.model, self.entities = model, entities
        # M203: a key in world/people/registry.yaml gives its person's name as it was frozen, so that nothing
        # drawn later renames anyone; a key not in it is drawn as before and listed, for people.py freeze
        self.registered = {k: {"zh": p["zh"], "en": p["en"]} for p in registry or [] for k in p.get("keys", [])}
        self.unregistered: list[str] = []
        self.pools = model["names"]
        self.local = model.get("local_names", {})
        self.taken = {p["leader"]["name"]["en"] for p in model["parties"]} | {leg["governor_name"]["en"] for leg in model["legislatures"].values() if "governor_name" in leg}
        self.memo: dict[str, dict] = {}
        # M132: within one body (a state's offices, a territory's government, a city, a party) no two drawn people
        # share a family name or a given name, so that none of them look related. The names written in the data
        # (party leaders, heads of state, named officeholders) belong to their bodies from the start.
        self.groups: dict[str, tuple[set[str], set[str]]] = {}
        self.seeds: dict[str, list[dict]] = {}
        for p in model["parties"]:
            self.seeds.setdefault(p["id"], []).append(p["leader"]["name"])
            if p.get("targets"):
                self.seeds.setdefault(max(p["targets"], key=p["targets"].get), []).append(p["leader"]["name"])
        for tid, leg in model["legislatures"].items():
            if "governor_name" in leg:
                self.seeds.setdefault(tid, []).append(leg["governor_name"])
        for eid, e in entities.items():
            n, ex = e.get("nation") or {}, (e.get("nation") or {}).get("executive") or {}
            for nm in (n.get("head", {}).get("name"), ex.get("head", {}).get("name"), ex.get("deputy", {}).get("name"),
                       *(o.get("name") for o in n.get("offices", []))):
                if isinstance(nm, dict) and nm.get("zh"):
                    self.seeds.setdefault(eid, []).append(nm)
        self.taken |= {n["en"] for ns in self.seeds.values() for n in ns}  # nobody drawn takes a written person's name
        self.taken |= {p["en"] for p in registry or []}  # nor a registered person's

    def _group(self, group: str) -> tuple[set[str], set[str]]:
        if group not in self.groups:
            seeds = self.seeds.get(group, [])
            self.groups[group] = ({_given(n) for n in seeds}, {_family(n) for n in seeds})
        return self.groups[group]

    def draw(self, key: str, langs: dict[str, float], avoid: set[str] | None = None, where: str = "") -> dict:
        """Redraw (a few times at most) a name whose given name is in `avoid` or already used in the key's body, or whose
        family name is used there (the body is the key's second part: office:div_x:3 belongs to div_x), and add the one
        kept. A territory's local_names (where) add to the pools there and nowhere else."""
        if key not in self.memo and key in self.registered:
            name = self.memo[key] = dict(self.registered[key])
            given_used, family_used = self._group(_body(key))
            given_used.add(_given(name))
            family_used.add(_family(name))
            if avoid is not None:
                avoid.add(_given(name))
        if key not in self.memo and (name := self._from_profiles(key, where)):
            self.unregistered.append(key)
            given_used, family_used = self._group(_body(key))
            self.memo[key] = name
            given_used.add(_given(name))
            family_used.add(_family(name))
            if avoid is not None:
                avoid.add(_given(name))
        if key not in self.memo:
            self.unregistered.append(key)
            pools = self.pools | self.local.get(where, {})
            given_used, family_used = self._group(_body(key))
            for i in range(AVOID_TRIES):
                rng = _rng(key if i == 0 else f"{key}~{i}")
                lang = _lang(rng, langs, pools)
                name = _person(rng, pools, lang, self.taken)
                clash = (_given(name) in given_used or avoid is not None and _given(name) in avoid
                         or len(pools[lang]["family"]) > 2 and _family(name) in family_used)  # 尊者 is everyone's
                if not clash or i == AVOID_TRIES - 1:
                    break
                self.taken.discard(name["en"])
            self.memo[key] = name
            given_used.add(_given(name))
            family_used.add(_family(name))
            if avoid is not None:
                avoid.add(_given(name))
        return self.memo[key]

    def _profile_state(self, key: str, where: str) -> str | None:
        """The state whose naming profile (world/names/profiles.yaml) names a newly drawn person: the territory the
        draw is for or the key's body, or the nearest of their ancestors that has a profile."""
        states = (self._namer().profiles.get("states") or {}) if self._namer() else {}
        parts = key.split(":")
        for eid in (where, ":".join(parts[1:3]), *parts[1:3]):
            e = self.entities.get(eid) or {}
            if eid in states:
                return eid
            for a in e.get("ancestors") or []:  # nearest first
                if a in states:
                    return a
            if (h := (e.get("state") if e.get("kind") == "party" else None) or e.get("hq_in")) and h in states:
                return h
        return None

    def _namer(self):
        """The M255 namer, loaded the first time a person not in the registry is drawn."""
        if not hasattr(self, "_namer_obj"):
            try:
                from .naming import Namer
                self._namer_obj = Namer()
            except (OSError, KeyError, ValueError, yaml.YAMLError):
                self._namer_obj = None
        return self._namer_obj

    def _from_profiles(self, key: str, where: str) -> dict | None:
        """M255: a person not yet in the registry is named from the new pools by their state's profile, with a sex
        and a birth year drawn for them (an officeholder born 1958–2002), avoiding the given and family names already
        used in their body (M132). None if no profile applies; then the old pools draw as before."""
        if key in self.registered or not (state := self._profile_state(key, where)):
            return None
        from .naming import build_profile
        given_used, family_used = self._group(_body(key))
        namer = self._namer()
        for i in range(AVOID_TRIES):
            rng = _rng(f"profile:{key}" if i == 0 else f"profile:{key}~{i}")
            sex, born = ("f" if rng.random() < 0.4 else "m"), int(rng.integers(1958, 2003))
            prof = build_profile(namer, rng, state, sex, born, where=where)
            try:
                got = namer.name(prof, rng, self.taken)
            except ValueError:
                continue
            name = {"zh": got["zh"], "en": got["en"]}
            if (_given(name) not in given_used and _family(name) not in family_used) or i == AVOID_TRIES - 1:
                self.taken.add(name["en"])
                return name
        return None

    def leader(self, p: dict, tid: str) -> dict:
        """The party's leader in a territory: its leader at home, where it is strongest; elsewhere the head
        of its territorial branch."""
        if tid == max(p["targets"], key=p["targets"].get):
            return p["leader"]["name"]
        return self.draw(f"leader:{p['id']}:{tid}", _langs(self.entities, tid), where=tid)


MAX_EXPERTS = 4  # non-partisan ministers in one cabinet
AVOID_TRIES = 60
TREND_ELECTIONS = 2  # earlier elections on a party's card
TREND_SWING = 0.12  # at most about this, as a log share, between one election and the one before


def _trend(tid: str, share: dict[str, float]) -> dict[str, list[float]]:
    """Each party's vote at the earlier elections and this one, oldest first: each election before swings
    every party's share by a draw, the shares scaled back to the same total."""
    rng, past, total = _rng("trend:" + tid), [share], sum(share.values())
    for _ in range(TREND_ELECTIONS):
        prev = {p: v * math.exp(float(np.clip(rng.normal(0, TREND_SWING / 2), -TREND_SWING, TREND_SWING))) for p, v in past[-1].items()}
        scale = total / sum(prev.values())
        past.append({p: v * scale for p, v in prev.items()})
    return {p: [round(100 * x[p], 1) for x in reversed(past)] for p in share}


OPPOSITION_TITLE = schema.seat("division", "legislature.opposition.name")["title_default"]


def _standing(world: World, entities: dict, pid: str, p: dict, home: str) -> str:
    """Where the party stands at home: it leads the government, sits in it, opposes it, or has no seats.
    A party of a fixed chamber leads if it is the largest group, unless it says otherwise."""
    if p.get("state") and not world.party_seated(p):
        return p["standing"]
    if seated := p.get("state"):
        groups = world.divisions[seated]["nation"]["legislature"]["groups"]
        return p.get("standing") or ("lead" if max(groups, key=lambda g: g["seats"]).get("party") == pid else "opposition")
    L = entities[home]["legislature"]
    if L["head"].get("party") == pid:
        return "lead"
    if pid in L["government"]:
        return "coalition"
    return "opposition" if any(x["id"] == pid and x["seats"] for x in L["parties"]) else "extra"


def _family(name: dict) -> str:
    """The family name: a transcribed name's after the dot, a Chinese name's spelling's first word (欧阳 is one surname)."""
    return name["zh"].split("·")[-1] if "·" in name["zh"] else "zh:" + name["en"].split(" ")[0]


def _given(name: dict) -> str:
    """The given name, in Chinese: a Chinese name's after its one-character surname, a transcribed one's before the dot."""
    return name["zh"].split("·")[0] if "·" in name["zh"] else name["zh"][1:]


def _cabinet(model: dict, tid: str, won: dict[str, int], gov: list[str], parties: dict) -> dict[str, str | None]:
    """Who holds each ministry: a non-partisan expert by the ministry's odds (the likeliest first, and never
    so many that a governing party goes without), the rest picked in D'Hondt order on the governing parties'
    seats. Each party takes the free ministry it wants most: its score (prestige, and the ministry's lean on
    the party's axes) plus how far that is above the keenest partner's, so a junior partner still gets its
    own field."""
    mins = model["ministries"]
    rng = _rng("cabinet:" + tid)
    cap = model["legislatures"][tid].get("experts", MAX_EXPERTS)  # a legislature may allow fewer (experts: 0, a one-party cabinet)
    experts = sorted((m for m in mins if rng.random() < m.get("nonpartisan", 0)), key=lambda m: -m["nonpartisan"])[:cap]
    while True:
        out = {p: 0 for p in gov}
        picks = []
        for _ in range(len(mins) - len(experts)):
            p = max(gov, key=lambda k: (won[k] / (1 + out[k]), won[k]))
            out[p] += 1
            picks.append(p)
        if all(out.values()) or not experts:
            break
        experts.pop()
    holder: dict[str, str | None] = {m["id"]: None for m in experts}
    free = [m for m in mins if m["id"] not in holder]

    def score(m: dict, p: str) -> float:
        return m.get("prestige", 0) + sum(c * (parties[p]["axes"][k] - 5) / 5 for k, c in m.get("lean", {}).items())

    def want(m: dict, p: str) -> float:
        rivals = [score(m, q) for q in gov if q != p]
        return score(m, p) + (score(m, p) - max(rivals) if rivals else 0)

    for p in picks:
        best = max(free, key=lambda m: want(m, p))
        holder[best["id"]] = p
        free.remove(best)
    return holder


def _judges(people: "_People", tid: str, court: dict, langs: dict[str, float], avoid: set[str]) -> list[dict]:
    """The court's other judges besides the chief justice; `tongues` sets how many at least speak a language."""
    fixed = [lg for lg, n in court.get("tongues", {}).items() for _ in range(n)]
    return [people.draw(f"judge:{tid}:{i}", {fixed[i]: 100} if i < len(fixed) else langs, avoid, tid) for i in range(court["judges"] - 1)]


def _appoint(model: dict, entities: dict, people: "_People", holders: dict[str, dict], parties: dict) -> None:
    """Ministers and judges, named after every other officeholder so that adding them renames no one, and
    with given names unlike those of their territory's other officeholders where the pools allow. A junior
    partner's leader takes the ministry the party picked first."""
    for tid, holder in holders.items():
        L = entities[tid]["legislature"]
        langs = _langs(entities, tid)
        firsts: dict[str, dict] = {}
        for mid, p in holder.items():
            if p and p != L["head"]["party"] and p not in firsts.values():
                firsts[mid] = p
        named = {mid: people.leader(parties[p], tid) for mid, p in firsts.items()}
        avoid = {_given(o["name"]) for o in (L["head"], L["speaker"], L["court"], L.get("opposition"), L.get("upper", {}).get("speaker")) if o} \
            | {_given(n) for n in named.values()}
        rename = model["legislatures"][tid].get("ministries", {})
        L["ministers"] = [{"id": m["id"], "ministry": rename.get(m["id"], m["names"]),
                           "name": named.get(m["id"]) or people.draw(f"minister:{tid}:{m['id']}", langs, avoid, tid),
                           **({"party": holder[m["id"]]} if holder[m["id"]] else {})} for m in model["ministries"]]
        L["court"]["judges"] = _judges(people, tid, model["legislatures"][tid]["court"], langs, avoid)


def _deputy_title(speaker: dict) -> dict:
    """The deputy speaker's title from the speaker's: 议长 to 副议长, Speaker to Deputy Speaker."""
    zh, en = speaker["zh"], speaker["en"]
    for a, b in (("议长", "副议长"), ("主席", "副主席")):
        if zh.endswith(a):
            zh = zh[: -len(a)] + b
            break
    else:
        zh = "副" + zh
    for a, b in (("Speaker", "Deputy Speaker"), ("President", "Vice-President")):
        if a in en:
            en = en.replace(a, b, 1)
            break
    else:
        en = "Deputy " + en
    return {"zh": zh, "en": en}


def _offices(world: World, model: dict, entities: dict, people: "_People") -> None:
    """Deputies, independent bodies and the governments of nations and countries without an elected parliament, named
    last of all so that adding them renames no one. A coalition's junior partner holds the deputy's post."""
    for tid, leg in model["legislatures"].items():
        L = entities[tid]["legislature"]
        langs = _langs(entities, tid)
        avoid = {_given(o["name"]) for o in (L["head"], L["speaker"], L["court"], *L["ministers"])}
        if "deputy" in leg:
            party = L["head"]["party"] if L.get("elected") or len(L["government"]) < 2 else L["government"][1]
            L["deputy"] = {"title": leg["deputy"], "name": people.draw("deputy:" + tid, langs, avoid, tid), "party": party}
        if "agencies" in leg:
            L["agencies"] = [{"names": a["names"], "title": a["title"], "name": people.draw(f"agency:{tid}:{i}", langs, avoid, tid)}
                             for i, a in enumerate(leg["agencies"])]
        if "deputy_mayor" in leg:
            for cid, c in world.divisions.items():
                if c.get("parent") == tid and (council := entities[cid].get("council")):
                    clangs = _langs(entities, cid)
                    title = leg.get("councils", {}).get(cid, {}).get("deputy_mayor", leg["deputy_mayor"])
                    council["deputy"] = {"title": title, "name": people.draw("deputy-mayor:" + cid, clangs, where=tid),
                                         "party": council["head"]["party"]}
    for nid, d in world.divisions.items():
        if (n := d.get("nation")) and nid not in model["legislatures"]:
            _government(entities, people, nid, n)
    # deputy speakers and the nations' key offices, drawn after everyone else
    for tid, leg in model["legislatures"].items():
        L = entities[tid]["legislature"]
        langs = _langs(entities, tid)
        avoid = {_given(o["name"]) for o in (L["head"], L["speaker"], L["court"], *L["ministers"])}
        sides = [L["government"][1] if len(L["government"]) > 1 else L["government"][0]]
        if (opp := L.get("opposition")) and L["seats"] >= 60:
            sides.append(opp["party"])
        titles = leg.get("deputy_speakers", [])
        L["deputy_speakers"] = [{"title": titles[i] if i < len(titles) else _deputy_title(leg["speaker"]),
                                 "name": people.draw(f"deputy-speaker:{tid}:{i}", langs, avoid, tid), "party": p} for i, p in enumerate(sides)]
    for nid, d in world.divisions.items():
        if d.get("nation", {}).get("offices"):
            _key_offices(entities, people, nid, d["nation"])
    # the states that are off the map last of all, so that naming them takes no one else's name
    for cid, c in world.off_map_states().items():
        if n := c.get("nation"):
            _government(entities, people, cid, n)
            if n.get("offices"):
                _key_offices(entities, people, cid, n)
    for bid, b in world.blocs.items():  # M278: a union with a government of its own
        if n := b.get("nation"):
            _government(entities, people, bid, n)
            if n.get("offices"):
                _key_offices(entities, people, bid, n)


def _name_langs(entities: dict, nid: str, n: dict) -> dict[str, float]:
    """The languages a state's officeholders are named in: its name_langs, else its people's first languages."""
    return n.get("name_langs") or _langs(entities, nid)


def _government(entities: dict, people: "_People", nid: str, n: dict) -> None:
    """The executive and the court of a state without an elected parliament, as its card block gives them, named."""
    langs, avoid = _name_langs(entities, nid, n), {_given(n["head"]["name"])}
    ex, ju = n.get("executive", {}), n.get("judiciary", {})
    entities[nid]["government"] = {
        "executive": {"none": ex["none"]} if "none" in ex else {
            "names": ex["names"], **({"notes": ex["notes"]} if "notes" in ex else {}),
            **{k: {"title": ex[k]["title"], "name": ex[k].get("name") or people.draw(f"{k}:{nid}", langs, avoid, nid)} for k in ("head", "deputy") if k in ex},
            "ministers": [{"ministry": m, "name": people.draw(f"minister:{nid}:{i}", langs, avoid, nid)} for i, m in enumerate(ex.get("ministries", []))],
        },
        "judiciary": {"none": ju["none"]} if "none" in ju else {
            "names": ju["names"], "title": ju["title"], "law": ju["law"], **({"notes": ju["notes"]} if "notes" in ju else {}),
            "name": people.draw("justice:" + nid, langs, avoid, nid),
            "judges": [people.draw(f"judge:{nid}:{i}", langs, avoid, nid) for i in range(ju["judges"] - 1)],
        },
    }



def _councils(world: World, model: dict, entities: dict, people: "_People") -> None:
    """City councils of states whose parliament is not modelled as an election (politics.yaml councils:, M154), keyed
    by a state or a province: the nearest key above a city applies. A body with appointed: true has only its head
    (and basis, how it is chosen, where not by the national government); otherwise the council's seats go to the
    parties by their shares (a province's local entry replaces them there), varied city by city and divided by
    d'Hondt; the government is the parties listed in order that hold seats, joined by the largest others until it has
    a majority, and the mayor and the speaker are of its first party. Named last, so that adding them renames no one."""
    spec = model.get("councils", {})
    for cid, c in world.divisions.items():
        up = [cid, *world.ancestors(cid)]
        if c.get("subtype") != "locality" or cid not in entities or any(a in model["legislatures"] or a in model.get("appointed_councils", {}) for a in up):
            continue
        if not (key := next((a for a in up if a in spec), None)):
            continue
        body, clangs = spec[key], _langs(entities, cid)
        where = next((a for a in up if a in people.local), key)
        head = {"title": body["mayor"], "name": people.draw("mayor:" + cid, clangs, where=where)}
        out = {"names": body["names"], **({"notes": body["notes"]} if "notes" in body else {})}
        if body.get("appointed"):
            entities[cid]["council"] = {**out, "appointed": True, **({"basis": body["basis"]} if "basis" in body else {}), "head": head}
            continue
        local = next((body["local"][a] for a in up if a in body.get("local", {})), {})
        shares, order = local.get("shares", body["shares"]), local.get("government", body.get("government", []))
        rng = _rng("council:" + cid)
        share = {p: v * float(np.exp(rng.normal(0, body.get("spread", 0.15)))) for p, v in shares.items()}
        tot = sum(share.values())
        share = {p: v / tot for p, v in share.items()}
        b0, b1, lo, hi = body.get("seats", (21, 6, 15, 61))
        seats = int(np.clip(round(b0 + b1 * math.log2(max(c.get("population", 100_000), 1) / 100_000)), lo, hi))
        if lo != hi:  # an odd number, unless the state fixes the council's size
            seats += 1 - seats % 2
        won = {p: 0 for p in share}
        for _ in range(seats):
            p = max(share, key=lambda q: share[q] / (won[q] + 1))
            won[p] += 1
        gov = [p for p in order if won.get(p)]
        for p in sorted(won, key=lambda q: (-won[q], -level(share[q]))):
            if sum(won[g] for g in gov) * 2 > seats:
                break
            if p not in gov and won[p]:
                gov.append(p)
        gov = gov or [max(won, key=won.get)]
        lead = max(gov, key=lambda g: won[g]) if not order else gov[0]
        entities[cid]["council"] = {
            **out,
            "turnout": round(float(np.clip(body.get("turnout", 55) + rng.uniform(-6, 6), 20, 95)), 1),
            "head": {**head, "party": lead},
            "speaker": {"title": body["speaker"], "party": lead,
                        "name": people.draw("council-speaker:" + cid, clangs, where=where)},
            **_chamber(won, share, {}, gov),
        }


def _ward_votes(world: World, model: dict, entities: dict) -> None:
    """M273: how each ward of a state's city voted in the election of the city's council. The council's result is the
    city's; each ward leans it by its industries, ages, income and density (by a party's `lean`, or where it has none
    by its place on the spectrum), and all are scaled together so that the wards' votes add up to the city's.
    The wards of a city whose council is appointed have no election: their card says who runs them."""
    parties = {p["id"]: p for p in model["parties"]}
    for cid, c in world.divisions.items():
        wards = [w["id"] for w in world.children(cid) if world.is_ward(w["id"]) and w["id"] in entities]
        council = entities.get(cid, {}).get("council") or {}
        votes = {p["id"]: p["vote"] for p in council.get("parties", []) if p.get("vote")}
        if not wards or not votes or "turnout" not in council:
            continue
        pops = np.array([world.divisions[w]["population"] for w in wards], float)
        gdp = np.array([entities[w].get("economy", {}).get("gdp_per_capita_usd", 1) for w in wards], float)
        mean_gdp = float((gdp * pops).sum() / pops.sum())
        feats = [_features(world, w, entities[w], mean_gdp) for w in wards]
        mean = {k: float(sum(f.get(k, 0) * n for f, n in zip(feats, pops)) / pops.sum()) for f0 in feats for k in f0}
        total = sum(votes.values())
        base = {p: v / total for p, v in votes.items()}
        lean = {p: parties.get(p, {}).get("lean") or {"income": 0.12 * (x := parties.get(p, {}).get("spectrum", 0)), "urban": -0.12 * x, "old": 0.8 * x,
                                                      "agriculture": 0.08 * x, "manufacturing": -0.08 * x} for p in base}
        amp = model["perturbation"]
        table = [_shares(lean, f, mean, base, {p: float(_rng(w + p).uniform(-1, 1)) * amp["vote"] for p in base}) for w, f in zip(wards, feats)]
        turnout = np.array([council["turnout"] + 60 * (f["old"] - mean["old"]) + 3 * f["income"]
                            + float(_rng("turnout" + w).uniform(-1, 1)) * 100 * amp["turnout"] for w, f in zip(wards, feats)])
        turnout = np.clip(turnout + council["turnout"] - (turnout * pops).sum() / pops.sum(), 15, 98)
        voters = pops * turnout
        cells = rake(np.array([[row[p] for p in base] for row in table]) * voters[:, None], voters,
                     np.array(list(base.values())) * voters.sum())
        for w, row, n, t in zip(wards, cells, voters, turnout):
            vote = dict(zip(base, row / n * 100))
            entities[w]["election"] = {"turnout": round(float(t), 1), "council": True,
                                       "vote": [{"id": p, "vote": round(float(v), 1)} for p, v in sorted(vote.items(), key=lambda x: -level(x[1])) if v >= 1]}


def _units(world: World, model: dict, entities: dict, people: "_People", seats_held: dict) -> None:
    """The governments and assemblies of a state's first-level units (politics.yaml units:, M182), keyed by state, a
    unit's local entry replacing what it names. An appointed unit has only its head and how the head is chosen;
    otherwise the assembly's seats go to the parties by their city councils' votes, weighted by the cities'
    people, by d'Hondt, and the government is formed as a city's is, from the state's council order (a unit's local
    one first). A chamber delegated by the units (quota:) is then filled: a unit's votes go to its government's
    parties by their seats, an appointed unit's to its delegation (vacant: those who send none)."""
    cspec = model.get("councils", {})
    for sid, spec in model.get("units", {}).items():
        state = world.divisions[sid]
        for u in sorted(world.children(sid), key=lambda d: d["id"]):
            if u.get("subtype") != "dependency":
                continue
            uid = u["id"]
            b = {**{k: v for k, v in spec.items() if k != "local"}, **spec.get("local", {}).get(uid, {})}
            langs = _langs(entities, uid)
            head = {"title": b["head"], "name": people.draw("unit-head:" + uid, langs, where=sid)}
            out = {"names": b["names"], **({"notes": b["notes"]} if "notes" in b else {})}
            if b.get("appointed"):
                entities[uid]["council"] = {**out, "appointed": True, **({"basis": b["basis"]} if "basis" in b else {}), "head": head}
                continue
            votes: dict[str, float] = {}
            weight = turnout = 0.0
            for c in world.children(uid):
                council = entities.get(c["id"], {}).get("council")
                if c.get("subtype") != "locality" or not council or council.get("appointed"):
                    continue
                w = float(c.get("population") or 0)
                weight += w
                turnout += w * council["turnout"]
                for p in council["parties"]:
                    votes[p["id"]] = votes.get(p["id"], 0.0) + w * p["vote"]
            tot = sum(votes.values())
            if not tot:  # no elected city council to count: the unit's assembly cannot be worked out
                warn(f"{u['names']['zh']}: no elected city council, so no provincial assembly")
                continue
            share = {p: v / tot for p, v in votes.items()}
            b0, b1, lo, hi = b.get("seats", (41, 8, 21, 101))
            seats = int(np.clip(round(b0 + b1 * math.log2(max(u.get("population", 1_000_000), 1) / 1_000_000)), lo, hi))
            seats += 1 - seats % 2
            won = {p: 0 for p in share}
            for _ in range(seats):
                p = max(share, key=lambda q: share[q] / (won[q] + 1))
                won[p] += 1
            cs = cspec.get(sid, {})
            order = b.get("government") or cs.get("local", {}).get(uid, {}).get("government") or cs.get("government", [])
            gov = [p for p in order if won.get(p)]
            for p in sorted(won, key=lambda q: (-won[q], -level(share[q]))):
                if sum(won[g] for g in gov) * 2 > seats:
                    break
                if p not in gov and won[p]:
                    gov.append(p)
            lead = gov[0]
            entities[uid]["council"] = {
                **out, "turnout": round(turnout / weight, 1),
                "head": {**head, "party": lead},
                "speaker": {"title": b["speaker"], "party": lead, "name": people.draw("unit-speaker:" + uid, langs, where=sid)},
                **_chamber(won, share, {}, gov),
            }
            for p, n in won.items():
                if n and p in seats_held:
                    seats_held[p].append({"at": uid, "seats": n, "of": seats})
    for sid, e in entities.items():
        leg = e.get("legislature") or (e.get("nation") or {}).get("legislature") or {}
        for i, ch in enumerate(leg.get("chambers", [])):
            if "quota" not in ch:
                continue
            held: dict[str, int] = {}
            for uid, n in ch["quota"].items():
                council = entities[uid]["council"]
                if council.get("appointed"):
                    key = "vacant" if uid in ch.get("vacant", []) else "appointed"
                    held[key] = held.get(key, 0) + n
                    continue
                gseats = {p["id"]: p["seats"] for p in council["parties"] if p["id"] in council["government"]}
                got = {p: 0 for p in gseats}
                for _ in range(n):
                    p = max(gseats, key=lambda q: gseats[q] / (got[q] + 1))
                    got[p] += 1
                for p, k in got.items():
                    held[p] = held.get(p, 0) + k
            groups = []
            for p, n in sorted(held.items(), key=lambda x: (x[0] in ("vacant", "appointed"), -x[1])):
                if p in ("vacant", "appointed"):
                    groups.append({"names": ch[p + "_group"]["names"], "seats": n, "color": ch[p + "_group"]["color"]})
                else:
                    groups.append({"names": model["_party_names"][p], "seats": n, "color": model["_party_colors"][p], "party": p})
            ch["groups"] = groups
            seats_held_in(seats_held, sid, ch, i)


def _key_offices(entities: dict, people: "_People", nid: str, n: dict) -> None:
    """A state's key offices, each holder drawn unless the card block names them."""
    langs, avoid = _name_langs(entities, nid, n), {_given(n["head"]["name"])}
    entities[nid]["offices"] = [{"names": o["names"], "title": o["title"],
                                 "name": o.get("name") or people.draw(f"office:{nid}:{i}", langs, avoid, nid)} for i, o in enumerate(n["offices"])]


def _group_leads() -> frozenset[str]:
    """The titles (en) of the posts that lead a party's group in a legislature, in any type's template: a party that
    writes its own office_titles leads its group by the same post. A title with a unit's word in it is read with each
    kind of unit's word (Leader in the State Legislature)."""
    out = set()
    for kind in PARTY_OFFICES.values():
        for c in kind["core"]:
            if c["leads"]:
                en = c["title"]["en"]
                # a kind of unit with no such word is refused by --check (traits.definition_errors), not here
                out |= {en.format(unit=w["en"]) for row in schema.names("unit_type").values() if (w := (row.get("words") or {}).get("adjective"))} if "{" in en else {en}
    return frozenset(out)


# Party offices by type (M131). "leader" is the leader's title where the party gives none; "second" the office drawn
# as secretary:<pid> before the rest were added, so adding them renames no one (a type without one gives that draw to
# its first post); "core" the rest: (zh, en, how many, when) with "seats" (the party sits in a legislature), "army"
# (it rules a state with an army) or "hidden" (the holder's name is not known). A party's own office_titles replace
# its type's core.
# `leads`: the post leads the party's group in the legislature (its leader holds it where he heads no government);
# `where_elected`: what the post is called for a party in or out of government where the legislature's head is
# elected apart from it (legislature.elected): the majority's and the minority's.
_P = lambda zh, en, n=1, when=None, leads=False, where_elected=None: {"title": {"zh": zh, "en": en}, "n": n, "when": when, "leads": leads, "where_elected": where_elected}  # noqa: E731
PARTY_OFFICES = {
    "leninist": {"leader": ("总书记", "General Secretary"), "second": ("书记处常务书记", "Standing Secretary of the Secretariat"), "core": [
        _P("政治局常委", "Member of the Politburo Standing Committee", (3, 5)), _P("书记处书记", "Secretary of the Secretariat", 2),
        _P("中央办公厅主任", "Director of the General Office"), _P("组织部部长", "Head of the Organisation Department"),
        _P("宣传部部长", "Head of the Propaganda Department"), _P("统战部部长", "Head of the United Front Work Department"),
        _P("对外联络部部长", "Head of the International Department"),
        _P("纪律检查委员会书记", "Secretary of the Discipline Inspection Commission"), _P("党校校长", "President of the Party School"),
        _P("中央军事委员会副主席", "Vice-Chairman of the Central Military Commission", 1, "army")]},
    "socialist": {"leader": ("主席", "Chair"), "second": ("总书记", "General Secretary"), "core": [
        _P("副主席", "Deputy Chair", 2), _P("副总书记", "Deputy General Secretary"), _P("议会党团主席", "Chair of the Parliamentary Group", 1, "seats", leads=True),
        _P("党鞭", "Chief Whip", 1, "seats"), _P("司库", "Treasurer"), _P("全国执行委员会主席", "Chair of the National Executive Committee"),
        _P("政策委员会主席", "Chair of the Policy Committee")]},
    "centre": {"leader": ("主席", "Chair"), "second": ("秘书长", "Secretary-General"), "core": [
        _P("副主席", "Deputy Chair", 2), _P("副秘书长", "Deputy Secretary-General"), _P("议会党团主席", "Chair of the Parliamentary Group", 1, "seats", leads=True),
        _P("党鞭", "Chief Whip", 1, "seats"), _P("司库", "Treasurer"), _P("竞选总干事", "Campaign Director"),
        _P("财务委员会主席", "Chair of the Finance Committee")]},
    "grassroots": {"leader": ("联合主席", "Co-Chair"), "second": ("总协调人", "National Coordinator"), "core": [
        _P("联合主席", "Co-Chair"), _P("议会党团联合主席", "Co-Chair of the Parliamentary Group", 2, "seats", leads=True), _P("司库", "Treasurer"),
        _P("政策委员会召集人", "Convenor of the Policy Committee"), _P("党员大会主持人", "Chair of the Members' Assembly"),
        _P("地方组织协调人", "Coordinator of the Local Groups")]},
    "community": {"leader": ("主席", "Chair"), "second": ("秘书长", "Secretary-General"), "core": [
        _P("副主席", "Deputy Chair", 2), _P("副秘书长", "Deputy Secretary-General"), _P("议会党团主席", "Chair of the Parliamentary Group", 1, "seats", leads=True),
        _P("司库", "Treasurer"), _P("地方支部联络人", "Liaison Officer for the Branches")]},
    "front": {"leader": ("主席", "Chair"), "second": ("秘书长", "Secretary-General"), "core": [
        _P("常务副主席", "Executive Vice-Chair"), _P("副主席", "Vice-Chair", (2, 3)), _P("副秘书长", "Deputy Secretary-General"),
        _P("办公厅主任", "Director of the General Office")]},
    "convention": {"leader": ("主席", "Chair"), "second": ("执行主任", "Executive Director"), "core": [
        _P("副主席", "Vice-Chair"), _P("秘书", "Secretary"), _P("财务主管", "Treasurer"), _P("法律顾问", "General Counsel"),
        _P("全国委员会男委员", "National Committeeman"), _P("全国委员会女委员", "National Committeewoman"),
        _P("{unit}议会党团领袖", "Leader in the {unit} Legislature", 1, "seats", leads=True,
           where_elected=({"zh": "{unit}议会多数党领袖", "en": "Majority Leader"}, {"zh": "{unit}议会少数党领袖", "en": "Minority Leader"})),
        _P("党鞭", "Whip", 1, "seats")]},
    "religious": {"leader": ("首座", "Head"), "core": [
        _P("副首座", "Deputy Head"), _P("总管事", "Steward"), _P("司库", "Treasurer"), _P("戒律长老", "Elder of Discipline"),
        _P("宣教主管", "Head of Mission"), _P("对外联络人", "Liaison Officer")]},
    "monarchist": {"leader": ("主席", "Chair"), "core": [
        _P("秘书长", "Secretary-General"), _P("礼仪长", "Master of Ceremonies"), _P("司库", "Treasurer"),
        _P("王室联络官", "Royal Liaison Officer"), _P("青年团团长", "Head of the Youth Corps"), _P("对外发言人", "Spokesperson")]},
    "traditional": {"leader": ("主席", "Chair"), "core": [
        _P("副首领", "Deputy Head"), _P("长老会召集人", "Convenor of the Council of Elders"), _P("典礼司仪", "Master of Rites"),
        _P("司库", "Treasurer"), _P("对外发言人", "Spokesperson")]},
    "armed": {"leader": ("首领", "Head"), "core": [
        _P("军事指挥官", "Military Commander"), _P("政治委员", "Political Commissar"), _P("情报主管", "Head of Intelligence", 1, "hidden"),
        _P("后勤主管", "Head of Logistics"), _P("筹款负责人", "Head of Finance"), _P("对外发言人", "Spokesperson")]},
    "regime": {"leader": ("主席", "Chair"), "second": ("秘书长", "Secretary-General"), "core": [
        _P("副主席", "Deputy Chair"), _P("组织部部长", "Head of Organisation"), _P("宣传部部长", "Head of Propaganda"),
        _P("安全部部长", "Head of Security"), _P("青年团团长", "Head of the Youth Corps"), _P("民兵总指挥", "Commander of the Militia")]},
}
HIDDEN_NAME = {"zh": "身份不详", "en": "Identity unknown"}
# the posts that lead the party in a legislature, which a leader outside government holds in person
# a ruling party's posts that its state's key offices already hold: (word in the office, generic post it stands for)
STATE_COVERS = (("组织", "组织部部长"), ("宣传", "宣传部部长"), ("军事委员会副主席", "中央军事委员会副主席"))
# the outer organisations' heads, one for each the party names
ORG_HEADS = {"newspaper": ("总编辑", "Editor-in-Chief"), "think_tank": ("主任", "Director"), "women": ("主任", "Chair"),
             "unions": ("主席", "President")}


GROUP_LEADS = _group_leads()


def _first_of(names: dict) -> dict:
    """The first of a list of organisations given as one text ("A、B" / "A, B"); the whole text where the two don't match."""
    zh, en = names["zh"].split("、"), names["en"].split(", ")
    return {"zh": zh[0], "en": en[0]} if len(zh) == len(en) > 1 else names


def _leadership(world: World, model: dict, entities: dict, people: "_People", parties: dict, seats_held: dict) -> None:
    """Every party's leadership past its leader and second office (M131), drawn after everyone else so that adding them
    renames no one. A ruling party's posts that are among its state's key offices keep those holders."""
    for pid, p in parties.items():
        e = entities[pid]
        kind = PARTY_OFFICES[p["party_type"]]
        home = e["state"]
        langs = _langs(entities, home)
        first = e.pop("_first")  # drawn as secretary:<pid>
        avoid = {_given(p["leader"]["name"]), _given(first)}
        sits = any(entities[s["at"]].get("subtype") != "locality" for s in seats_held[pid])
        state = p["state"] if world.party_seated(p) else None  # the state whose fixed chamber it sits in
        army = bool(state and world.divisions[state]["nation"].get("military"))
        posts: list[dict] = []
        # the state's key offices that are the party's own (马索沃利劳动党: 组织指导部部长 …), under their own names
        prefix = p["short_names"]["zh"]
        own = [o for o in entities.get(state, {}).get("offices", []) if state and o["names"]["zh"].startswith(prefix)
               and o["name"] != p["leader"]["name"]]
        covered = set()
        for o in own:
            unit = o["names"]["zh"][len(prefix):] + o["title"]["zh"]
            posts.append({"title": {"zh": unit, "en": f"{o['title']['en']}, {o['names']['en']}"}, "name": o["name"]})
            covered |= {generic for key, generic in STATE_COVERS if key in unit}
        if "office_titles" in p:  # a party's own titles, a title given twice being two posts
            core = []
            for t in p["office_titles"]:
                if core and core[-1]["title"] == t:
                    core[-1]["n"] += 1
                else:
                    core.append(_P(t["zh"], t["en"], leads=t["en"] in GROUP_LEADS))
        else:
            core = partyorg.worded(kind["core"], entities[home], pid)
        if "党校" in p.get("organisation", {}).get("think_tank", {}).get("zh", ""):  # its think tank is the party school
            covered.add("党校校长")
        wanted = []
        for c in core:
            if c["when"] == "seats" and not sits or c["when"] == "army" and not army or c["title"]["zh"] in covered:
                continue
            n = c["n"]
            if isinstance(n, tuple):
                n = n[0] + stable_seed(f"posts:{pid}:{c['title']['en']}") % (n[1] - n[0] + 1)
            title = c["title"]
            if c.get("where_elected") and entities[home].get("legislature", {}).get("elected"):
                # the head of the legislature's government is elected apart: the group's leader is the majority's or the minority's
                title = c["where_elected"][0 if pid in entities[home]["legislature"].get("government", []) else 1]
            wanted += [(title, c["when"], k, bool(c.get("leads"))) for k in range(n)]
        # a leader who does not head the government leads the party in the legislature too
        head = entities[home].get("legislature", {}).get("head", {}).get("name")
        leads_group = sits and not state and head != p["leader"]["name"]
        for i, (title, when, k, leads) in enumerate(wanted):
            if leads_group and k == 0 and leads:
                name = p["leader"]["name"]
            elif i == 0 and "second" not in e:
                name = first
            elif when == "hidden":
                name = HIDDEN_NAME
            else:
                name = people.draw(f"party:{pid}:{title['en']}:{k}", langs, avoid, home)
            posts.append({"title": title, "name": name})
        youth_title = ("第一书记", "First Secretary") if p["party_type"] in ("leninist", "front") else ("主席", "Chair")
        orgs = [("youth_wing", p["youth_wing"], youth_title)] + [(k, _first_of(v) if k == "unions" else v, ORG_HEADS[k])
                                                                  for k, v in p.get("organisation", {}).items()]
        # an organisation that is also one of its state's key offices keeps that office's title and holder
        held = {o["names"]["zh"]: o for o in entities.get(state, {}).get("offices", [])} if state else {}
        # and one that is a party in its own right (马索沃利劳动党's 社会主义青年同盟) is headed by that party's leader
        held |= {q["names"]["zh"]: {"title": entities[qid]["leader"]["title"], "name": q["leader"]["name"]} for qid, q in parties.items() if qid != pid}
        heads = [{"title": held[org["zh"]]["title"], "org": org, "name": held[org["zh"]]["name"]} if org["zh"] in held else
                 {"title": {"zh": zh, "en": en}, "org": org, "name": people.draw(f"party:{pid}:org:{k}", langs, avoid, home)}
                 for k, org, (zh, en) in orgs]
        e["leadership"] = {"core": posts, "orgs": heads}


def _organizations(world: World, model: dict, entities: dict, people: "_People") -> None:
    """An entity for every organisation other than a party (M149): its kind, where it works, its leader (drawn from
    the place's names unless given) and the parties it stands with. Drawn after every officeholder, so adding one
    renames no one."""
    for o in model.get("organizations", []) or []:
        oid, based = o["id"], o["based"]
        lead = o.get("head")
        name = (lead or {}).get("name") or (people.draw("org:" + oid, _langs(entities, based), where=based) if lead else None)
        entities[oid] = {
            "id": oid, "kind": "organization", "subtype": o["org_type"], "status": o.get("status", "generated"),
            **{k: o[k] for k in ("names", "short_names", "notes", "history", "color", "parties", "hq", "founded", "flag", "flag_notes") if k in o},
            "based": based, "ancestors": [based, *world.ancestors(based)],
            **({"head": {"title": lead["title"], "name": name}} if lead else {}),
        }


def annotate(world: World, entities: dict) -> None:
    """Add elections and officeholders to territories, cities and districts, and an entity for every party."""
    model = world.politics
    if not model:
        return
    parties = {p["id"]: p for p in model["parties"]}
    model["_party_names"] = {pid: p["names"] for pid, p in parties.items()}
    model["_party_colors"] = {pid: p["color"] for pid, p in parties.items()}
    seats_held: dict[str, list[dict]] = {pid: [] for pid in parties}
    people = _People(model, entities, world.people)
    holders: dict[str, dict] = {}
    effect: dict[str, dict[str, float]] = {pid: {} for pid in parties}
    weight: dict[str, float] = {pid: 0.0 for pid in parties}
    trends: dict[str, dict[str, list[float]]] = {}
    late: list[tuple[str, str]] = []
    for tid, leg in model["legislatures"].items():
        terr = _Territory(world, entities, tid, model)
        won, share, extra = terr.seat(terr.districts, leg["seats"], leg["system"], tid)
        trends[tid] = _trend(tid, share)
        gov = _coalition(won, share, parties, model["coalition_cost"])
        langs = _langs(entities, tid)
        t_turnout = sum(terr.voters.values()) / sum(world.divisions[d]["population"] * model["electorate_share"] for d in terr.districts)
        opposition = next((p for p in sorted(won, key=lambda p: (-won[p], -level(share[p]))) if won[p] and p not in gov), None)
        elected = leg.get("executive") == "elected"
        if elected:
            (gp, gv), (rp, rv) = terr.runoff(share, tid + ":governor")
            runner = people.leader(parties[rp], tid) if rp != gp else people.draw("candidate:" + tid, langs, where=tid)
            head = {"title": leg["governor"], "name": people.leader(parties[gp], tid), "party": gp, "vote": round(100 * gv, 1),
                    "runner_up": {"name": runner, "party": rp, "vote": round(100 * rv, 1)}}
        else:
            gp, head = gov[0], {"title": leg["premier"], "name": people.leader(parties[gov[0]], tid), "party": gov[0]}
        holder = holders[tid] = _cabinet(model, tid, won, [gp] if elected else gov, parties)
        entities[tid]["legislature"] = {
            "names": leg["names"], "system": leg["system"], "turnout": round(100 * t_turnout, 1),
            **({"threshold": leg["threshold"]} if "threshold" in leg else {}),
            **({"elected": True} if elected else {}),
            **({"notes": leg["notes"]} if "notes" in leg else {}),
            **({"system_notes": leg["system_notes"]} if "system_notes" in leg else {}),
            **{k: leg[k] for k in ("chambers", "relations") if k in leg},
            "head": head,
            **({} if elected or "governor_name" not in leg else {"governor": {"title": leg["governor"], "name": leg["governor_name"],
                                                **({"note": leg["governor_note"]} if "governor_note" in leg else {})}}),
            "speaker": {"title": leg["speaker"], "name": people.draw("speaker:" + tid, langs, where=tid), "party": gov[0]},
            # the seat's title: the territory's own word under an elected executive (its minority leader), else the
            # seat's usual one, which its definition gives (schema/kinds/division.json seats: title_default)
            **({"opposition": {"title": leg["minority"] if elected else dict(OPPOSITION_TITLE),
                               "name": people.leader(parties[opposition], tid), "party": opposition}} if opposition else {}),
            "cabinet": [{"id": p, "seats": n} for p in ([gp] if elected else gov) if (n := sum(h == p for h in holder.values()))],
            "ministers": [],
            "court": {"names": leg["court"]["names"], "title": leg["court"]["title"], "name": people.draw("justice:" + tid, langs, where=tid), "judges": [],
                      **({"law": leg["court"]["law"]} if "law" in leg["court"] else {})},
            **_chamber(won, share, extra, gov),
        }
        if up := leg.get("upper"):
            uw, us, ux = terr.seat(terr.districts, up["seats"], leg["system"], tid + ":upper")
            ugov = _coalition(uw, us, parties, model["coalition_cost"])
            entities[tid]["legislature"]["upper"] = {
                "names": up["names"],
                "speaker": {"title": up["speaker"], "name": people.draw("upper-speaker:" + tid, langs, where=tid), "party": ugov[0]},
                **_chamber(uw, us, ux, ugov),
            }
            for p, n in uw.items():
                if n:
                    seats_held[p].append({"at": tid, "seats": n, "of": up["seats"], "upper": True})
        for p, n in won.items():
            if n:
                seats_held[p].append({"at": tid, "seats": n, "of": sum(won.values())})
        for i, ch in enumerate(leg.get("chambers", [])):
            seats_held_in(seats_held, tid, ch, i)
        pops = {d: world.divisions[d]["population"] for d in terr.districts}
        total_pop = sum(pops.values())
        votes = terr.votes(terr.districts)
        for pid in terr.parties:
            for k, c in terr.lean[pid].items():
                spread = math.sqrt(sum(pops[d] * (terr.feats[d].get(k, 0) - terr.mean.get(k, 0)) ** 2 for d in terr.districts) / total_pop)
                effect[pid][k] = effect[pid].get(k, 0) + c * spread * votes[pid]
            weight[pid] += votes[pid]
        for did in terr.districts:
            vote = terr.vote[did]
            top = sorted(vote, key=lambda p: -level(vote[p]))
            entities[did]["election"] = {
                "turnout": round(100 * terr.turnout[did], 1),
                "vote": [{"id": p, "vote": round(100 * vote[p], 1)} for p in top if vote[p] >= 0.02],
            }
        cities: dict[str, list[str]] = {}
        for d in terr.districts:
            parent = world.divisions[d]["parent"]
            cities.setdefault(d if parent == tid else parent, []).append(d)
        for cid, dids in cities.items():
            own = dids == [cid]  # a state's city, named last (below) so that its council renames no one
            if own:
                late.append((cid, tid))
            c = world.divisions[cid]
            override = leg.get("councils", {}).get(cid, {})
            kind = model["council_types"][override.get("type", "council")]
            pop = c.get("population") or sum(world.divisions[d]["population"] for d in dids)
            seats = override.get("seats") or int(np.clip(round(leg["council_seats"][0] + leg["council_seats"][1] * math.log2(pop / 100_000)), *leg["council_range"]))
            seats += 1 - seats % 2
            cw, cs, cx = terr.seat(dids, seats, leg["system"], cid)
            cgov = _coalition(cw, cs, parties, model["coalition_cost"])
            if (lead := override.get("lead")) in cgov:
                cgov = [lead] + [p for p in cgov if p != lead]
            clangs = _langs(entities, cid)
            v = sum(terr.voters[d] for d in dids) / sum(world.divisions[d]["population"] * model["electorate_share"] for d in dids)
            mayor = {"title": override.get("mayor", leg["mayor"]), "name": None if own else people.draw("mayor:" + cid, clangs, where=tid), "party": cgov[0]}
            if elected:
                (mp, mv), (rp, rv) = terr.runoff(cs, cid + ":mayor")
                mayor |= {"party": mp, "vote": round(100 * mv, 1), "runner_up": {"party": rp, "vote": round(100 * rv, 1)}}
            entities[cid]["council"] = {
                "names": override.get("names", kind["names"]),
                **({"notes": override["notes"]} if "notes" in override else {}),
                **({"elected": True} if elected else {}),
                "turnout": round(100 * v, 1),
                "head": mayor,
                "speaker": {"title": override.get("speaker", kind["speaker"]), "party": cgov[0],
                            "name": None if own else people.draw("council-speaker:" + cid, clangs, where=tid)},
                **_chamber(cw, cs, cx, cgov),
            }
            for p, n in cw.items():
                if n:
                    seats_held[p].append({"at": cid, "seats": n, "of": sum(cw.values())})
    for pid, p in parties.items():
        if seated := (p["state"] if world.party_seated(p) else None):
            leg = world.divisions[seated]["nation"]["legislature"]
            seats_held[pid] += [{"at": seated, "seats": g["seats"], "of": leg["seats"]} for g in leg["groups"] if g.get("party") == pid]
            for i, ch in enumerate(leg.get("chambers", [])):
                seats_held[pid] += [{"at": seated, "seats": g["seats"], "of": ch["seats"], "chamber": i} for g in ch.get("groups", []) if g.get("party") == pid]
        state = p.get("state")  # written by a party that stands in no election
        home = state or max(p["targets"], key=p["targets"].get)
        hq = p.get("hq_in") or world.divisions[home].get("capital")
        entities[pid] = {
            "id": pid, "kind": "party", "subtype": "party", "status": "generated",
            **{k: p[k] for k in ("names", "short_names", "color", "flag", "flag_notes", "spectrum", "family", "ideology", "axes",
                                 "members", "youth_wing", "slogan", "policies", "allies", "factions", "organisation", "notes",
                                 "history", "founded", "legal_status", "reunification", "secession", "backers") if k in p},
            "state": home,  # its state: the one it names, or where its vote is largest
            "standing": _standing(world, entities, pid, p, home),
            **({"hq_in": hq} if hq else {}),
            **({"trend": trends[home][pid]} if pid in trends.get(home, {}) else {}),
            "_first": people.draw("secretary:" + pid, _langs(entities, home), where=home),
            "branches": [] if state else [{"at": t, "name": people.leader(p, t)} for t in model["legislatures"] if t in p["targets"]],
            "base": _base(world, entities, {k: v / weight[pid] for k, v in effect[pid].items()} if weight[pid] else {}),
            "territories": [state] if state else [t for t in model["legislatures"] if t in p["targets"]],
            "seats": seats_held[pid],
        }
        kind = PARTY_OFFICES[p["party_type"]]
        # the party's leader, in the one shape of a seat; the party's kind gives the title where the party writes none
        entities[pid]["leader"] = {"title": p["leader"].get("title") or dict(zip(("zh", "en"), kind["leader"])), "name": p["leader"]["name"]}
        if second := p.get("second_office") or (kind.get("second") and dict(zip(("zh", "en"), kind["second"]))):
            entities[pid]["second"] = {"title": second, "name": entities[pid]["_first"]}
    _appoint(model, entities, people, holders, parties)
    _offices(world, model, entities, people)
    for cid, tid in late:
        council, clangs = entities[cid]["council"], _langs(entities, cid)
        council["head"]["name"] = people.draw("mayor:" + cid, clangs, where=tid)
        council["speaker"]["name"] = people.draw("council-speaker:" + cid, clangs, where=tid)
    for nid, body in model.get("appointed_councils", {}).items():
        for c in world.children(nid):
            clangs = _langs(entities, c["id"])
            entities[c["id"]]["council"] = {"names": body["names"], **({"notes": body["notes"]} if "notes" in body else {}), "appointed": True,
                                            "head": {"title": body["mayor"], "name": people.draw("mayor:" + c["id"], clangs, where=nid)}}
    _leadership(world, model, entities, people, parties, seats_held)
    _organizations(world, model, entities, people)
    _councils(world, model, entities, people)
    _units(world, model, entities, people, seats_held)
    _ward_votes(world, model, entities)
    # M195–M197: organs, departments, offices held, internationals and organisations' structure, drawn last of all
    partyorg.structure(entities, people, parties, _langs)
    partyorg.nation_parties(world, entities, parties)
    partyorg.offices_held(entities, parties)
    partyorg.internationals(world, entities, parties)
    partyorg.organizations(model, entities, people, _langs)
    # a state's executive and court as its card block writes them are inputs: the built, named ones are under government
    for nid in (*world.divisions, *world.blocs):
        n = entities.get(nid, {}).get("nation")
        if isinstance(n, dict):
            n.pop("executive", None)
            n.pop("judiciary", None)
    if people.unregistered:
        warn(f"politics: {len(people.unregistered)} drawn people are not in world/people/registry.yaml "
             f"(first: {people.unregistered[0]}); run python pipeline/tools/people.py freeze")
    if dump := os.environ.get("ATLAS_DUMP_NAMES"):  # every drawn name by its key, to carry renames into the texts
        with open(dump, "w", encoding="utf-8") as f:
            json.dump(people.memo, f, ensure_ascii=False)
