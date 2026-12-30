"""Companies (M300): the large enterprises of each state and territory, and the few that work across borders.

A company is an organisation (politics.yaml's kind of entity) of org_type "company", written in world/companies/*.yaml
and merged into the politics model on load, so that everything an organisation has applies: names, notes (200
characters and more), history, colour, the parties it stands with, a building as hq, and for the largest a leader with
a person card. What only a company has sits in its `company` block:

    company:
      tier: giant | large | pillar      # world-scale; a state's leader in its trade; a small state's mainstay
      sector: {zh, en}
      form: {zh, en}                    # who owns it and how: listed, state-owned, a co-operative, a royal monopoly …
      employees: 46000
      owner: {zh, en}                   # optional, plain text
      parent: org_xxxxxx                # optional: the company it is a subsidiary of
      sites: [poi_…, bld_…, rte_…]      # optional: places and lines that are its (a site has one company)
      operates_in: [div_…]              # optional: the other states and territories it works in
      hq_city: div_…                    # optional: the city its head office is in
      chief: {title: {zh, en}, holder: {zh, en}} # optional: its head by name only, no person card (a `leader` has one);
                                        # `holder`, not `name`: every `name` on a card is a person with a card
      products: {zh, en}                # optional: what it makes or sells

annotate() puts the block on the card and writes the links back: `subsidiaries` on the parent, `operated_by` on each
site, `companies` on the state or territory (its own, then those from elsewhere working there) and on the hq city.
Its logo (M309), when pipeline/tools/logos.py has drawn it, goes on the card as `logo` (the whole) and `logo_mark`.
"""
from __future__ import annotations

from pathlib import Path

LOGOS = Path(__file__).resolve().parents[2] / "public" / "logos"  # <id>.svg and <id>-mark.svg, by pipeline/tools/logos.py (M309)
TIERS = ("giant", "large", "pillar")
KEYS = ("tier", "sector", "form", "employees", "owner", "parent", "sites", "operates_in", "hq_city", "chief", "products")
# A name that opens with one of these says nothing about whose it is: it needs the state's or place's name in front
# (user's rule, 2026-12-29). 联盟 (the Ilmaran Union's own word) is no such opening.
GENERIC = ("联合", "国家", "人民", "中央", "通用", "第一", "国际", "共和国", "王国", "大公国", "联邦", "国营", "国有", "全国")
MAX_SHARE = 0.12  # of the home unit's people, for a company that works at home only


def _both(x) -> bool:
    return isinstance(x, dict) and all(isinstance(x.get(k), str) and x[k].strip() for k in ("zh", "en"))


def unit_of(world, did: str) -> str | None:
    """The state or territory a division lies in (itself, if it is one)."""
    for d in (did, *world.ancestors(did)):
        dv = world.divisions.get(d) or {}
        if dv.get("subtype") == "country" and not d.startswith("country:"):
            return d
        if dv.get("subtype") == "dependency" and dv.get("parent", "").startswith("country:"):
            return d
    return None


def errors(world, orgs: list[dict]) -> list[str]:
    """What is wrong with the companies among the organisations."""
    out: list[str] = []
    comps = {o["id"]: o for o in orgs if o.get("org_type") == "company" and o.get("id")}
    lines = {**world.routes, **world.railways}
    names: dict[str, list[str]] = {}
    for o in orgs:  # a company shares its name with no other organisation, in either language, whichever is written first
        for lang in ("zh", "en"):
            n = (o.get("names") or {}).get(lang) if isinstance(o.get("names"), dict) else None
            if isinstance(n, str) and n.strip():
                names.setdefault(f"{lang}:{n.strip().casefold()}", []).append(o.get("id"))
    for key, ids in names.items():
        if len(ids) > 1 and any(i in comps for i in ids):
            out.append(f"companies: {' and '.join(map(str, ids))} are both called {key[3:]!r}")
    sited: dict[str, str] = {}
    for oid, o in comps.items():
        say = lambda m: out.append(f"companies: {oid} {(o.get('names') or {}).get('zh', '')}: {m}")
        c = o.get("company")
        if not isinstance(c, dict):
            say("needs a company block (tier, sector, form, employees)")
            continue
        shape = [f"{k} is {what}" for k, ok, what in (
            ("sites", isinstance(c.get("sites", []), list) and all(isinstance(s, str) for s in c.get("sites", [])), "a list of ids"),
            ("operates_in", isinstance(c.get("operates_in", []), list) and all(isinstance(s, str) for s in c.get("operates_in", [])), "a list of ids"),
            ("parent", "parent" not in c or isinstance(c["parent"], str), "a company's id"),
            ("hq_city", "hq_city" not in c or isinstance(c["hq_city"], str), "a division's id"),
        ) if not ok]
        if shape or not isinstance(o.get("based"), str) or not isinstance((o.get("names") or {}).get("zh") if isinstance(o.get("names"), dict) else None, str):
            for m in shape or ["names and based are as for every organisation"]:
                say(m)
            continue
        if bad := [k for k in c if k not in KEYS]:
            say(f"unknown keys in company: {', '.join(bad)}")
        if c.get("tier") not in TIERS:
            say(f"tier is one of {', '.join(TIERS)}")
        for k in ("sector", "form"):
            if not _both(c.get(k)):
                say(f"{k} needs zh and en")
        for k in ("owner", "products"):
            if k in c and not _both(c[k]):
                say(f"{k} needs zh and en")
        n = c.get("employees")
        if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
            say("employees is a whole number above zero")
        zh = (o.get("names") or {}).get("zh", "")
        if zh.startswith(GENERIC):
            say(f"a name that opens with a general word ({next(g for g in GENERIC if zh.startswith(g))}) needs the state's or place's name in front")
        unit = unit_of(world, o.get("based", "")) if o.get("based") in world.divisions else None
        if unit is None:
            say("based is a state, a territory or a division inside one")
        elif isinstance(n, int):
            pop = sum(world.divisions[d].get("population") or 0 for d in {unit, *(d for d in c.get("operates_in") or [] if d in world.divisions)})
            if pop and n > MAX_SHARE * pop:
                say(f"{n:,} employees is more than {MAX_SHARE:.0%} of the {pop:,} people where it works: "
                    "fewer, or list where else it works (operates_in)")
        if "parent" in c:
            seen, p = {oid}, c["parent"] or ""
            while p is not None:
                if p not in comps or not isinstance(comps[p].get("company"), dict):
                    say(f"parent {p} is not a company")
                    break
                if p in seen:
                    say("a company is not its own parent, directly or through others")
                    break
                seen.add(p)
                p = (comps[p].get("company") or {}).get("parent")
        for s in c.get("sites") or []:
            if s not in world.places and s not in lines:
                say(f"site {s} is not a place or a line")
            elif sited.setdefault(s, oid) != oid:
                say(f"site {s} already belongs to {sited[s]}")
        if len(set(c.get("sites") or [])) != len(c.get("sites") or []):
            say("sites lists each place once")
        for d in c.get("operates_in") or []:
            if d not in world.divisions or unit_of(world, d) != d:
                say(f"operates_in {d} is not a state or a territory")
            elif d == unit:
                say("operates_in lists the other states and territories, not its own")
        if "hq_city" in c and (world.divisions.get(c["hq_city"]) or {}).get("subtype") not in ("locality", "borough"):
            say("hq_city is a city or a district")
        elif "hq_city" in c and unit is not None and unit_of(world, c["hq_city"]) != unit:
            say("hq_city lies in the state or territory the company is based in")
        if "chief" in c:
            ch = c["chief"]
            if not (isinstance(ch, dict) and _both(ch.get("title")) and _both(ch.get("holder")) and "name" not in ch):
                say("chief gives a title and a holder, each in zh and en")
            if "leader" in o:
                say("a company has a leader (with a person card) or a chief (a name only), not both")
        if "[[" in str({k: c.get(k) for k in ("sector", "form", "owner", "products", "chief")}):
            say("sector, form, owner, products and chief are plain text: links go in notes and history")
    return out


def annotate(world, entities: dict) -> list[str]:
    """Put each company's block on its card and the links back on the cards it names. Returns what could not be linked."""
    out: list[str] = []
    comps = {o["id"]: o for o in world.politics.get("organizations", []) or [] if o.get("org_type") == "company" and o["id"] in entities}
    if not comps:
        return out
    size = lambda oid: (TIERS.index(comps[oid]["company"]["tier"]), -comps[oid]["company"]["employees"], oid)
    kids: dict[str, list[str]] = {}
    home: dict[str, list[str]] = {}
    guest: dict[str, list[str]] = {}
    cities: dict[str, list[str]] = {}
    for oid, o in comps.items():
        c, e = o["company"], entities[oid]
        block = {k: c[k] for k in KEYS if k in c and k != "sites"}
        sites = [s for s in c.get("sites") or [] if s in entities]
        out += [f"companies: {oid}: site {s} is not in the built data" for s in c.get("sites") or [] if s not in entities]
        if sites:
            block["sites"] = sites
        for s in sites:
            entities[s]["operated_by"] = oid
        if c.get("parent") in comps:
            kids.setdefault(c["parent"], []).append(oid)
        unit = unit_of(world, o["based"])
        if unit in entities:
            block["unit"] = unit
            home.setdefault(unit, []).append(oid)
        for d in c.get("operates_in") or []:
            if d in entities:
                guest.setdefault(d, []).append(oid)
        if c.get("hq_city") in entities:
            cities.setdefault(c["hq_city"], []).append(oid)
        e["company"] = block
        if (LOGOS / f"{oid}.svg").exists() and (LOGOS / f"{oid}-mark.svg").exists():
            e["logo"], e["logo_mark"] = f"logos/{oid}.svg", f"logos/{oid}-mark.svg"
    for oid, ks in kids.items():
        entities[oid]["company"]["subsidiaries"] = sorted(ks, key=size)
    for unit in home.keys() | guest.keys():
        entities[unit]["companies"] = {k: sorted(v, key=size) for k, v in (("home", home.get(unit)), ("guest", guest.get(unit))) if v}
    for city, ids in cities.items():
        entities[city]["companies"] = {"home": sorted(ids, key=size)}
    return out
