"""People (M203–): the person registry and the people the built cards name."""
from __future__ import annotations


def named_people(entities: dict, every_zh: dict[str, set[str]] | None = None) -> dict[str, dict]:
    """Every person named in the built cards, by English name: each `name` of zh and en under a division, party,
    organisation or international, each party's leader and each court's judges. Placeholders for withheld names
    (Unknown …) are left out. every_zh, when given, collects each Chinese name a card gives an English name."""
    out: dict[str, dict] = {}

    def add(n):
        if isinstance(n, dict) and isinstance(n.get("zh"), str) and isinstance(n.get("en"), str) and not n["en"].startswith("Unknown"):
            out.setdefault(n["en"], {"zh": n["zh"], "en": n["en"]})
            if every_zh is not None:
                every_zh.setdefault(n["en"], set()).add(n["zh"])

    def walk(x):
        if isinstance(x, dict):
            add(x.get("name"))
            for k, v in x.items():
                if k == "judges" and isinstance(v, list):
                    for j in v:
                        add(j)
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    for e in entities.values():
        if e.get("kind") in ("division", "party", "organization", "bloc"):
            if e.get("kind") == "party":
                add(e.get("leader"))
            walk(e)
    return out


def registry_errors(registry: list[dict], entities: dict) -> list[str]:
    """The registry holds every person the cards name, once: ids well formed and unique, no two people with the same
    English or Chinese name, no draw key under two people."""
    out, ids, ens, zhs, keys = [], set(), set(), {}, set()
    for p in registry:
        if p["id"] in ids or not p["id"].startswith("per_"):
            out.append(f"{p['id']}: id is not a unique per_ id")
        ids.add(p["id"])
        if p["en"] in ens:
            out.append(f"{p['id']}: two people are called {p['en']}")
        ens.add(p["en"])
        if p["zh"] in zhs:
            out.append(f"{p['id']}: {p['zh']} is also {zhs[p['zh']]}")
        zhs[p["zh"]] = p["id"]
        for k in p.get("keys", []):
            if k in keys:
                out.append(f"{p['id']}: draw key {k} is under two people")
            keys.add(k)
    by_en = {p["en"]: p for p in registry}
    every_zh: dict[str, set[str]] = {}
    for en, n in named_people(entities, every_zh).items():
        if en not in by_en:
            out.append(f"{n['zh']} ({en}) is not in world/people/registry.yaml: run python pipeline/tools/people.py freeze")
        elif other := every_zh[en] - {by_en[en]["zh"]}:
            out.append(f"{en}: the cards call them {'/'.join(sorted(other))}, the registry {by_en[en]['zh']}")
    return out
