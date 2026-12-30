"""Wars and conflicts (M268): a card for each conflict in world/conflicts.yaml (kind conflict).

A conflict names its sides (the states, their forces and the commanders on each), its status and years, the ground it
is fought over, and says in prose what started it, what it cost, how it stands (the result, or the terms of a
ceasefire) and what it is. Each state's card already lists its wars (nation.wars); the build ties every such entry to
its conflict by name, so the two can never drift apart: a war a state lists has a conflict card, and the states a
conflict names are exactly those that list it. The picture, an oil painting, is public/conflicts/<id>.webp, drawn on
this machine (pipeline/tools/paintings.py)."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "world" / "conflicts.yaml"
IMAGES = ROOT / "public" / "conflicts"
ID = re.compile(r"^cfl_[0-9a-hjkmnp-tv-z]{6}$")
STATUS = ("active", "ceasefire", "frozen", "dispute", "ended")  # dispute: a quarrel between states without war
YEAR = re.compile(r"^\d{4}(\.(0[1-9]|1[0-2]))?$")
TEXTS = ("notes", "cause", "result", "casualties")  # required
OPTIONAL = ("refugees", "terms")
KEYS = ("id", "names", "aliases", "status", "start", "end", "places", "sides", "painting", *TEXTS, *OPTIONAL)
SIDE_KEYS = ("names", "states", "forces", "commanders", "role")


def _both(t) -> bool:
    return isinstance(t, dict) and all(isinstance(t.get(k), str) and t[k].strip() for k in ("zh", "en"))


def load() -> list[dict]:
    if not SOURCE.exists():
        return []
    return (yaml.safe_load(SOURCE.read_text(encoding="utf-8")) or {}).get("conflicts") or []


def _wars(e: dict) -> list[dict]:
    return ((e.get("nation") or {}).get("wars") or []) if e.get("subtype") == "country" else []


def annotate(entities: dict) -> list[str]:
    """Add the conflict entities and tie each state's war entries to them. Returns the problems found."""
    from .people import NOW  # noqa: PLC0415

    errors: list[str] = []
    items = load()
    by_name: dict[str, str] = {}
    seen: set[str] = set()
    for c in items:
        cid = c.get("id", "")
        say = lambda m, cid=cid, c=c: errors.append(f"{cid} {(c.get('names') or {}).get('zh', '')}: {m}")  # noqa: E731
        if not ID.match(str(cid)) or cid in seen:
            errors.append(f"conflict id {cid!r} malformed or used twice")
            continue
        seen.add(cid)
        if extra := set(c) - set(KEYS):
            say(f"unknown keys {sorted(extra)}")
        if not _both(c.get("names")):
            say("names need zh and en")
            continue
        al = (c.get("aliases") or {}).get("zh") or []
        if isinstance(al, str):
            al = [al]
        for n in [c["names"]["zh"], *al]:
            if by_name.get(n, cid) != cid:
                say(f"name {n} is also {by_name[n]}'s")
            by_name[n] = cid
        for k in TEXTS:
            if not _both(c.get(k)):
                say(f"{k} needs zh and en")
        for k in OPTIONAL:
            if k in c and not _both(c[k]):
                say(f"{k} needs zh and en")
        if c.get("status") not in STATUS:
            say(f"status is one of {', '.join(STATUS)}")
        for k in ("start", "end"):
            v = c.get(k)
            if v is None:
                if k == "start":
                    say("start is required")
                continue
            if not YEAR.match(str(v)):
                say(f"{k} is YYYY or 'YYYY.MM'")
            elif int(str(v)[:4]) > NOW:
                say(f"{k} {v} is after the present year")
        if c.get("end") and c.get("status") in ("active",):
            say("an active conflict has no end")
        if c.get("status") == "ended" and not c.get("end"):
            say("an ended conflict gives its end")
        if c.get("end") and c.get("start") and str(c["end"]) < str(c["start"]):
            say("ends before it starts")
        for d in c.get("places") or []:
            if (entities.get(d) or {}).get("kind") != "division":
                say(f"place {d} is not a division")
        sides = c.get("sides") or []
        if not sides:
            say("needs its sides")
        for i, s in enumerate(sides):
            if extra := set(s) - set(SIDE_KEYS):
                say(f"side {i + 1}: unknown keys {sorted(extra)}")
            if not _both(s.get("names")):
                say(f"side {i + 1}: names need zh and en")
            sts = s.get("states") or []  # a side may be no state at all (a breakaway regime, a cartel, insurgents)
            for st in sts:
                if (entities.get(st) or {}).get("subtype") != "country":
                    say(f"side {i + 1}: {st} is not a state")
            for f in s.get("forces") or []:
                e = entities.get(f) or {}
                if e.get("kind") != "force":
                    say(f"side {i + 1}: {f} is not a force")
                elif e.get("state") not in sts:
                    say(f"side {i + 1}: force {f} serves a state not on this side")
            for p in s.get("commanders") or []:
                e = entities.get(p) or {}
                if e.get("kind") != "person":
                    say(f"side {i + 1}: commander {p} has no person card")
            if "role" in s and not _both(s["role"]):
                say(f"side {i + 1}: role needs zh and en")
        pt = c.get("painting")
        if pt is not None and not (isinstance(pt, str) and pt.strip()):
            say("painting is the English prompt for its picture")

        states = [st for s in sides for st in s.get("states") or []]
        boxes = [entities[x]["bbox"] for x in [*(c.get("places") or []), *states] if (entities.get(x) or {}).get("bbox")]
        e = {"id": cid, "kind": "conflict", "subtype": c.get("status"), "status": "canon", "names": c["names"],
             "notes": c.get("notes"),
             "conflict": {k: c[k] for k in ("status", "start", "end", "places", "sides", "cause", "result", "casualties", "refugees", "terms", "aliases") if k in c}}
        if boxes:
            e["bbox"] = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
            e["center"] = [(e["bbox"][0] + e["bbox"][2]) / 2, (e["bbox"][1] + e["bbox"][3]) / 2]
        if (IMAGES / f"{cid}.webp").exists():
            e["image"] = f"conflicts/{cid}.webp"
        entities[cid] = e

    # each state's wars name a conflict, and each conflict's states are those whose card lists it
    listed: dict[str, set[str]] = {}
    for sid, st in entities.items():
        for w in _wars(st):
            cid = by_name.get((w.get("names") or {}).get("zh", ""))
            if not cid:
                if items:
                    errors.append(f"{sid}: its war {(w.get('names') or {}).get('zh')} has no conflict card in world/conflicts.yaml")
                continue
            w["conflict"] = cid
            listed.setdefault(cid, set()).add(sid)
            if w.get("status") != entities[cid]["conflict"].get("status"):
                errors.append(f"{sid}: its war {w['names']['zh']} is {w.get('status')}, the conflict card says {entities[cid]['conflict'].get('status')}")
    for c in items:
        cid = c.get("id")
        if cid not in entities or entities[cid].get("kind") != "conflict":
            continue
        named = {st for s in c.get("sides") or [] for st in s.get("states") or []}
        for st in sorted(named - listed.get(cid, set())):
            errors.append(f"{cid} {c['names']['zh']}: {st} is on a side but its card does not list the war")
        for st in sorted(listed.get(cid, set()) - named):
            errors.append(f"{cid} {c['names']['zh']}: {st} lists the war but is on no side")
    return errors


WONDER_IMAGES = IMAGES.parent / "wonders"


def wonder_pictures(entities: dict) -> None:
    """M308: a wonder's oil painting, public/wonders/<id>.webp (pipeline/tools/paintings.py, scenes in
    world/wonders.yaml), is put on its card as `image` when the file is there."""
    for eid, e in entities.items():
        if e.get("wonder") and e.get("kind") != "force" and (WONDER_IMAGES / f"{eid}.webp").exists():
            e["image"] = f"wonders/{eid}.webp"
        elif str(e.get("image", "")).startswith("wonders/"):  # no longer a wonder, or its file is gone
            del e["image"]
