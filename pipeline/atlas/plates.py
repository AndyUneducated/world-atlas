"""Licence plates (M189): each state's rule from world/registry/plates.yaml onto its card, and every division's
plate prefix onto its own. A level-1 unit (a territory, a province, or a city where there are no provinces) has its
code; a city under a level-1 unit its parent's code and its own (NV·A, SVE·1). Where a state has one fixed code
(special) every city shows it; where it has none (level1: none) no division shows a plate."""
from __future__ import annotations

from .world import World, _load

SEP = "·"


def load(world: World) -> dict:
    path = world.root / "registry" / "plates.yaml"
    return (_load(path) or {}).get("states") or {} if path.exists() else {}


def prefixes(world: World, states: dict) -> dict[str, str]:
    """Every division's plate prefix, by id."""
    out = {}
    for sid, s in states.items():
        codes = s.get("codes") or {}
        if s.get("level1") == "special":
            for d in world.divisions.values():
                if d.get("parent") == sid:
                    out[d["id"]] = s["special"]
            continue
        for did, code in codes.items():
            parent = (world.divisions.get(did) or {}).get("parent")
            out[did] = f"{codes[parent]}{SEP}{code}" if parent in codes else str(code)
    return out


def annotate(world: World, entities: dict) -> None:
    states = load(world)
    for e in entities.values():
        e.pop("plate", None)
        e.pop("plates", None)
    pre = prefixes(world, states)
    for did, p in pre.items():
        if did in entities:
            entities[did]["plate"] = p
    for sid, s in states.items():
        if sid not in entities:
            continue
        codes = entities[sid].get("codes") or {}
        intl = s["intl"] if "intl" in s else (codes.get("alpha3") or (codes.get("iso3166_1") or {}).get("alpha3"))
        first = next((pre[d] for d in (s.get("codes") or {}) if d in pre and SEP in pre[d]), None) \
            or next((pre[d] for d in (s.get("codes") or {}) if d in pre), None) or s.get("special")
        serial = str(s.get("serial", ""))
        entities[sid]["plates"] = {
            "intl": intl, "rule": s["rule"], "notes": s["notes"], "level1": s["level1"],
            "sample": f"{first} {serial}" if first and serial not in ("", "—") else (None if serial in ("", "—") else serial),
            **({"series": s["series"]} if s.get("series") else {}),
        }
