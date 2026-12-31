"""Economy and population on the city and district cards, from the traits in world/divisions and the
model in world/economy.yaml: GDP, GDP per head, the three-sector mix and leading industries; the age
structure and first languages; and, where the territory sets them, median income and ethnic origin; then
life expectancy, literacy and the development index from GDP per head, and a nation's own figures.
The last level (districts, and the cities of a state with no districts) is computed, and the levels above
add it up; China and the United States are computed from their own traits, population and area, as a district
is, and not from their territories.
Runs after merge_crossings, on the whole world's entities."""
from __future__ import annotations

import numpy as np

from .common import largest_remainder, round_sig, stable_seed
from .world import World

SECTORS = ("primary", "secondary", "tertiary")


def _rng(eid: str) -> np.random.Generator:
    return np.random.default_rng(stable_seed("economy:" + eid))


def _percent(values: list[float]) -> list[int]:
    """Whole percentages summing to 100 (largest remainder)."""
    return list(largest_remainder(dict(enumerate(values)), 100).values())


def _traits(world: World, did: str) -> dict:
    d = world.entities[did]
    parent = world.divisions.get(d.get("parent", ""), {})
    return {**parent.get("traits", {}), **d.get("traits", {})}


def _district(world: World, did: str, model: dict) -> dict:
    d, t, rng = world.entities[did], _traits(world, did), _rng(did)
    ind = model["industries"]
    lead = t["industries"][: len(model["rank_weights"])]
    w = model["rank_weights"][: len(lead)]
    noise = model["perturbation"]
    base = next(model["base_gdp_per_capita"][a] for a in (did, *world.ancestors(did)) if a in model["base_gdp_per_capita"])
    productivity = sum(wi * ind[k]["productivity"] for wi, k in zip(w, lead)) / sum(w)
    density = d["population"] / d["area_km2"]
    per_head = (base * productivity * t.get("income", 1.0) * (density / 100) ** model["density_elasticity"]
                * float(np.exp(rng.normal(0, noise["gdp_per_capita"]))))
    sectors = [model["base_sectors"].get(s, 0) + sum(wi * ind[k]["sectors"].get(s, 0) for wi, k in zip(w, lead)) for s in SECTORS]
    sectors = [max(v * (1 + rng.normal(0, noise["sectors"])), 0.3) for v in sectors]
    age = [p + sum(wi * ind[k].get("age", (0, 0, 0))[i] for wi, k in zip(w, lead)) + rng.normal(0, noise["age"])
           for i, p in enumerate(model["age"][t["age"]])]
    langs = [model["heritage"][t["heritage"]].get(lg, 0) * float(np.exp(rng.normal(0, noise["languages"]))) for lg in model["languages"]]
    out = {"population": d["population"], "gdp": per_head * d["population"], "sectors": sectors,
           "age": [max(a, 3.0) for a in age], "languages": langs, "lead": lead}
    terr = next((a for a in (did, *world.ancestors(did)) if a in model.get("median_income", {})), None)
    if terr:
        mi = model["median_income"][terr]
        out["median"] = (mi["base"] * (per_head / model["base_gdp_per_capita"][terr]) ** mi["elasticity"]
                         * float(np.exp(rng.normal(0, noise["gdp_per_capita"]))))
    eth = model.get("ethnicity", {})
    profile = eth.get("profiles", {}).get(t.get("ethnicity", t["heritage"]))
    if profile:
        out["ethnicity"] = [profile.get(g, 0) * float(np.exp(rng.normal(0, noise["languages"]))) for g in eth["groups"]]
    # languages added later draw last, so the figures of districts that do not speak them stay as they were
    out["languages"] += [model["heritage"][t["heritage"]].get(lg, 0) * float(np.exp(rng.normal(0, noise["languages"])))
                         for lg in model.get("languages_more", [])]
    return out


def rake(table: np.ndarray, rows: np.ndarray, cols: np.ndarray, rounds: int = 60) -> np.ndarray:
    """The table scaled by rows and columns in turn until its rows add up to `rows` and its columns to `cols`
    (which have the same total): each cell keeps its lean, and the whole adds up."""
    t = np.maximum(np.asarray(table, float), 1e-12)
    for _ in range(rounds):
        t *= (cols / np.maximum(t.sum(axis=0), 1e-300))[None, :]
        t *= (rows / np.maximum(t.sum(axis=1), 1e-300))[:, None]
    return t


def _wards(world: World, city: dict, dids: list[str], model: dict) -> dict[str, dict]:
    """M273: the figures of a state's city shared out among its wards. Each ward is computed from its own traits as
    a district is, then all are scaled together so that they add up to the city, whose own figures do not move."""
    raw = {did: _district(world, did, model) for did in dids}
    k = city["gdp"] / sum(p["gdp"] for p in raw.values())
    for p in raw.values():
        p["gdp"] *= k
    for key, by in (("sectors", "gdp"), ("age", "population"), ("languages", "population")):
        size = np.array([p[by] for p in raw.values()], float)
        want = np.array(city[key], float)
        cells = np.array([np.array(p[key], float) / sum(p[key]) for p in raw.values()]) * size[:, None]
        cells = rake(cells, size, want / want.sum() * size.sum())
        for p, row in zip(raw.values(), cells):
            p[key] = [float(v) for v in row]
    return raw


def _sum(parts: list[dict]) -> dict:
    pop = sum(p["population"] for p in parts)
    gdp = sum(p["gdp"] for p in parts)
    # shares weighted by each district's GDP (sectors) or population (age, languages)
    mix = lambda key, by: [sum(p[by] * p[key][i] / sum(p[key]) for p in parts) for i in range(len(parts[0][key]))]
    out = {"population": pop, "gdp": gdp, "sectors": mix("sectors", "gdp"), "age": mix("age", "population"),
           "languages": mix("languages", "population")}
    if all("ethnicity" in p for p in parts):
        out["ethnicity"] = mix("ethnicity", "population")
    if all("median" in p for p in parts):
        # the medians of the parts, averaged by population on a log scale
        out["median"] = float(np.exp(sum(p["population"] * np.log(p["median"]) for p in parts) / pop))
    return out


def _card(v: dict, lead: list[str], model: dict) -> tuple[dict, dict]:
    ind = model["industries"]
    economy = {
        "gdp_usd": round_sig(v["gdp"], 3),
        "gdp_per_capita_usd": round_sig(v["gdp"] / v["population"], 3),
        "sectors": dict(zip(SECTORS, _percent(v["sectors"]))),
        "industries": [{"zh": ind[k]["zh"], "en": ind[k]["en"]} for k in lead],
    }
    if "median" in v:
        economy["median_income_usd"] = round_sig(v["median"], 2)
    langs = {lg: p for lg, p in zip([*model["languages"], *model.get("languages_more", [])], _percent(v["languages"])) if p}
    demographics = {"age": _percent(v["age"]), "languages": langs}
    if "ethnicity" in v:
        demographics["ethnicity"] = {g: p for g, p in zip(model["ethnicity"]["groups"], _percent(v["ethnicity"])) if p}
    return economy, demographics


def _leading(parts: list[dict], model: dict, n: int = 4) -> list[str]:
    """The industries with the most GDP behind them across these districts, by rank weight."""
    score: dict[str, float] = {}
    for p in parts:
        w = model["rank_weights"][: len(p["lead"])]
        for wi, k in zip(w, p["lead"]):
            score[k] = score.get(k, 0) + p["gdp"] * wi / sum(w)
    return sorted(score, key=score.get, reverse=True)[:n]


def _indicators(world: World, entities: dict, model: dict) -> None:
    """Life expectancy, literacy and the development index on every card with an economy, and a nation's own
    figures (Gini, unemployment, inflation, literacy) where its facts give them."""
    m = model.get("indicators")
    if not m:
        return
    for did, e in entities.items():
        ec, dm = e.get("economy"), e.get("demographics")
        if not ec or not dm or not (did in world.divisions or did in world.countries or did in world.blocs):
            continue
        g = ec["gdp_per_capita_usd"]
        nations = [world.states[a]["nation"] for a in (did, *world.ancestors(did)) if a in world.states]
        nations += [world.blocs[did]["nation"]] if did in world.blocs else []
        toll = max((m["war_toll"][w["status"]] for n in nations for w in n.get("wars", [])), default=0)
        own = world.entities[did].get("nation", {}).get("facts", {})
        rng = _rng("indicators:" + did)
        curve = lambda c: c["max"] - c["gap"] * float(np.exp(-g / c["scale"])) + rng.normal(0, c["noise"])
        life = float(np.clip(curve(m["life"]) - toll, 45, 86))
        lit = float(np.clip(own.get("literacy", curve(m["literacy"]) - 2 * toll), 15, 99.5))
        health = (life - 20) / 65
        schooling = lit / 100 * (0.5 + 0.42 * min(1.0, max(0.0, float(np.log(g / 500) / np.log(80000 / 500)))))
        income = min(1.0, max(0.05, float(np.log(g / 100) / np.log(75000 / 100))))
        dm |= {"life_expectancy": round(life, 1), "literacy": round(lit, 1), "hdi": round((health * schooling * income) ** (1 / 3), 3)}
        ec |= {k: own[k] for k in ("gini", "unemployment", "inflation") if k in own}


def annotate(world: World, entities: dict) -> None:
    """Add economy and demographics to every district, city and territory that has traits, and to every country."""
    model = world.economy
    for e in entities.values():
        e.pop("traits", None)
    if not model:
        return
    # a state's city's wards (M238) are not added up: the city's economy is its own, and is shared out among them below
    has = {did for did, d in world.divisions.items() if d.get("traits") and not world.is_ward(did)}
    # a district without traits of its own takes its city's
    has |= {did for did, d in world.divisions.items() if d["subtype"] == "borough" and d.get("parent") in has and not world.is_ward(did)}
    leaves = {did for did in has if not any(c["id"] in has for c in world.children(did))}
    parts = {did: _district(world, did, model) for did in sorted(leaves)}
    for did, p in parts.items():
        if did in entities:
            entities[did]["economy"], entities[did]["demographics"] = _card(p, p["lead"], model)
    for did, p in parts.items():
        if wards := [c["id"] for c in world.children(did) if world.is_ward(c["id"]) and c["id"] in entities]:
            for wid, w in _wards(world, p, wards, model).items():
                entities[wid]["economy"], entities[wid]["demographics"] = _card(w, w["lead"], model)
    for did in world.divisions:
        if did in leaves:
            continue
        below = [p for leaf, p in parts.items() if did in world.ancestors(leaf)]
        if not below or did not in entities:
            continue
        own = world.divisions[did].get("traits", {}).get("industries")
        lead = own[: len(model["rank_weights"])] if own else _leading(below, model)
        total = _sum(below)
        entities[did]["economy"], entities[did]["demographics"] = _card(total, lead, model)
        entities[did].setdefault("population", total["population"])  # territories give none of their own
    for cid in world.off_map_states():  # their figures are national ones, not sums over what the map draws
        if cid in entities:
            p = _district(world, cid, model)
            entities[cid]["economy"], entities[cid]["demographics"] = _card(p, p["lead"], model)
    for bid, b in world.blocs.items():  # M278: a union as close as a state: its members' figures added up
        members = {did for did, d in world.divisions.items() if (d.get("nation") or {}).get("bloc") == bid}
        if "nation" in b and (below := [p for leaf, p in parts.items() if members & {leaf, *world.ancestors(leaf)}]):
            entities[bid]["economy"], entities[bid]["demographics"] = _card(_sum(below), _leading(below, model), model)
    _indicators(world, entities, model)
