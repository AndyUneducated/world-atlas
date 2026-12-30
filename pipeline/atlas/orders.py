"""Orders, decorations and honours (M221): an entity for each state honour in world/people/orders/, and on every person
card each honour line tied to its order and grade, so the order's card lists its holders and the person's card links the
order. The honour lines stay the one source: the order, grade and years are read from them, not stored twice."""
from __future__ import annotations

import re
from pathlib import Path

IMAGES = Path(__file__).resolve().parents[2] / "public" / "orders"
TYPES = ("order", "medal", "title", "commemorative", "court", "service")
# a year, not an amount or a count: not followed by 万, 元, 人, 名, 枚 …
YEAR = re.compile(r"(?<!\d)(1[7-9]\d\d|20[0-5]\d)(?!\d)(?!\s*[万亿元人名枚点米])")
TIMES = re.compile(r"^\D{0,4}?[×x](\d+)|^\D{0,4}?(\d+)\s*次")  # right after the order and grade: ×3, 3次


def _orders(world) -> list[dict]:
    return getattr(world, "orders", [])


def annotate(world, entities: dict) -> list[str]:
    """Add the order entities and tie the honour lines of person entities to them. Returns the problems found."""
    errors: list[str] = []
    seen: set[str] = set()
    for o in _orders(world):
        oid = o.get("id", "")
        if not re.fullmatch(r"ord_[0-9a-z]{6}", oid) or oid in seen:
            errors.append(f"order id {oid!r} malformed or used twice")
            continue
        seen.add(oid)
        st = entities.get(o.get("issuer") or "")  # who awards it: a state, a territory, a province, a union of states
        if not st:
            errors.append(f"{oid}: issuer {o.get('issuer')} does not exist")
            continue
        if o.get("type") not in TYPES:
            errors.append(f"{oid}: type {o.get('type')!r} is not one of {TYPES}")
        bad = [k for k in ("names", "awarded_for", "design", "notes") if not (isinstance(o.get(k), dict) and o[k].get("zh") and o[k].get("en"))]
        errors += [f"{oid}: {k} needs zh and en" for k in bad]
        if "names" in bad:
            continue
        rib = o.get("ribbon") or []
        if not rib or any(not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(s.get("color"))) or not isinstance(s.get("w"), (int, float)) or s["w"] <= 0
                          for s in rib):
            errors.append(f"{oid}: ribbon needs stripes of a #RRGGBB colour and a positive width")
        e = {"id": oid, "kind": "order", "subtype": o.get("type"), "status": "canon", "names": o["names"],
             "ancestors": [st["id"], *(st.get("ancestors") or [])],  # under who awards it, nearest first (M312)
             "notes": o.get("notes"),
             # issuer: who awards it (a state, a territory, a province, a union of states); the state it belongs to
             # is worked out from that as every card's is (belong.py)
             "order": {"issuer": st["id"],
                       **{k: o[k] for k in ("precedence", "established", "grades", "awarded_for", "design", "ribbon") if k in o}},
             "holders": []}
        if (IMAGES / f"{oid}.webp").exists():
            e["image"] = f"orders/{oid}.webp"
        entities[oid] = e

    # the honour lines: each to the longest order name it contains, the person's own state's orders first
    by_state: dict[str, list[dict]] = {}
    for e in entities.values():
        if e.get("kind") == "order":
            by_state.setdefault(e["order"]["issuer"], []).append(e)
    every = sorted((e for e in entities.values() if e.get("kind") == "order"), key=lambda e: -len(e["names"]["zh"]))
    # a person's honours, and the collective honours of a force (M229)
    for p in [e for e in entities.values() if e.get("kind") in ("person", "force")]:
        for h in (p.get("person") or p.get("force") or {}).get("honours") or []:
            zh = h.get("zh") or ""
            # the longest order name in the line; between equally long ones, the person's own state's
            hits = [o for o in every if o["names"]["zh"] in zh]
            if not hits:
                continue
            hit = max(hits, key=lambda o: (len(o["names"]["zh"]), o["order"]["issuer"] == p.get("state")))
            after = zh[zh.index(hit["names"]["zh"]) + len(hit["names"]["zh"]):]
            grades = hit["order"].get("grades") or []
            g = max((i for i, gr in enumerate(grades) if gr["zh"] in after), key=lambda i: len(grades[i]["zh"]), default=None)
            years = sorted({int(y) for y in YEAR.findall(zh)})
            rest = after[len(grades[g]["zh"]) + after.index(grades[g]["zh"]):] if g is not None else after
            times = next((int(a or b) for a, b in TIMES.findall(rest)), None)
            h["order"] = hit["id"]
            if g is not None:
                h["grade"] = g
            # one entry per person and grade: two lines for the same award join their years
            same = next((x for x in hit["holders"] if x["id"] == p["id"] and x.get("grade") == g), None)
            if same:
                same["years"] = sorted(set(same.get("years", [])) | set(years))
                if not same["years"]:
                    same.pop("years")
                same["times"] = max(same.get("times") or 1, times or 1) + 1 if not times else max(same.get("times") or 1, times)
                continue
            hit["holders"].append({"id": p["id"], **({"grade": g} if g is not None else {}),
                                   **({"years": years} if years else {}), **({"times": times} if times else {})})
    for e in entities.values():
        if e.get("kind") == "order":
            e["holders"].sort(key=lambda x: (x.get("grade", 99), (x.get("years") or [9999])[0], entities[x["id"]]["names"]["zh"]))
    return errors


def unmatched(entities: dict) -> list[tuple[str, str]]:
    """Honour lines of person and force cards that name no order: (person id, line). Foreign, academic and church honours may be
    among them; the state's own decorations must not."""
    out = []
    for p in entities.values():
        if p.get("kind") in ("person", "force"):
            for h in (p.get("person") or p.get("force") or {}).get("honours") or []:
                if not h.get("order"):
                    out.append((p["id"], h.get("zh") or ""))
    return out
