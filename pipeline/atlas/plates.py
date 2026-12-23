"""Licence plates (M189): each state's rule from world/registry/plates.yaml onto its card, and every division's
plate prefix onto its own. A level-1 unit (a territory, a province, or a city where there are no provinces) has its
code; a city under a level-1 unit its parent's code and its own (NV·A, SVE·1). Where a state has one fixed code
(special) every city shows it; where it has none (level1: none) no division shows a plate."""
from __future__ import annotations

from .common import stable_seed
from .world import World, _load

SEP = "·"
LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"  # no I or O, as on the plates' own rules
STEMS = "甲乙丙丁戊己庚辛壬癸"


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


def serial_of(pattern: str, key: str) -> str:
    """A number in the state's pattern (see plates.yaml), the same for a card every time: drawn from its id."""
    import random  # noqa: PLC0415
    rng = random.Random(stable_seed("plate:" + key))
    if "|" in pattern:
        return rng.choice(pattern.split("|"))
    draw = {"N": lambda: rng.choice("0123456789"), "L": lambda: rng.choice(LETTERS), "H": lambda: rng.choice(STEMS),
            "X": lambda: rng.choice(LETTERS + "123456789")}
    return "".join(draw[c]() if c in draw else c for c in pattern)


def samples(world: World, states: dict, pre: dict[str, str]) -> dict[str, str]:
    """M274: a whole plate for every division that has a prefix or lies in one that has: its own prefix, a province's
    or territory's completed with its capital's (else its first city's), a district without one its city's."""
    out = {}
    for did, d in world.divisions.items():
        up = [did, *world.ancestors(did)]
        sid = next((a for a in up if a in states), None)
        if not sid or sid == did or not states[sid].get("style"):
            continue
        s = states[sid]
        p = next((pre[a] for a in up if a in pre), None)
        if p and s.get("level2", "none") != "none" and SEP not in p:
            kids = [c["id"] for c in world.children(did) if c["id"] in pre]
            p = pre[d["capital"]] if d.get("capital") in kids else pre[kids[0]] if kids else p
        if p:
            out[did] = f"{p} {serial_of(str(s['serial']), did)}"
    return out


def annotate(world: World, entities: dict) -> None:
    states = load(world)
    for e in entities.values():
        for k in ("plate", "plate_sample", "plates"):
            e.pop(k, None)
    pre = prefixes(world, states)
    for did, p in pre.items():
        if did in entities:
            entities[did]["plate"] = p
    for did, text in samples(world, states, pre).items():
        if did in entities:
            entities[did]["plate_sample"] = text
    for sid, s in states.items():
        if sid not in entities:
            continue
        codes = entities[sid].get("codes") or {}
        intl = s["intl"] if "intl" in s else (codes.get("alpha3") or (codes.get("iso3166_1") or {}).get("alpha3"))
        first = next((pre[d] for d in (s.get("codes") or {}) if d in pre and SEP in pre[d]), None) \
            or next((pre[d] for d in (s.get("codes") or {}) if d in pre), None) or s.get("special")
        serial = str(s.get("serial", ""))
        if serial not in ("", "—"):
            serial = serial_of(serial, sid)
        entities[sid]["plates"] = {
            "intl": intl, "rule": s["rule"], "notes": s["notes"], "level1": s["level1"],
            "sample": s["sample"] if "sample" in s else f"{first} {serial}" if first and serial not in ("", "—") else (None if serial in ("", "—") else serial),
            **{k: s[k] for k in ("style", "styles", "series") if s.get(k)},
        }
