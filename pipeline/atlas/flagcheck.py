"""The flags' design records and the checks they must pass (M199–M201).

Every city, province, party and organisation flag (a city-style spec: layout, colours, charge) has a design record in
world/registry/flags/*.yaml saying which era and real-world pattern it follows, what it inherits and from whom, and
what each colour and charge stands for, with where that comes from. world/registry/flag-system.yaml gives each state's
and territory's family, palette and rules. The checks:

- every flag has a record, and every colour and charge of the flag is explained in it;
- a flag's colours come from its state's palette (parties and organisations: their own colour leads), unless the
  record says why not; no more than four colours;
- a charge stands out from what it is drawn on (contrast), unless it is outlined;
- letters on a flag only on seals and on logo flags of parties, organisations and California;
- the icon-like charges (src/lib/charges.tsx ICON_CHARGES) only on parties', organisations' and California's flags;
- an inherited element is there to see (a cross, a canton, the parent's colours or charge);
- in each state the old towns were founded before the middle ones, and those before the new;
- each meaning names an entity that exists or a phrase the card itself uses;
- no two flags of one state alike, and none like a well-known real flag;
- the flag's notes name no colour the flag does not have.
"""
from __future__ import annotations

import colorsys
import re
from pathlib import Path

import yaml

from . import figures
from .worldcheck import NATION_FLAGS  # the hand-drawn flags

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "world" / "registry"
CHARGES_TS = ROOT / "src" / "lib" / "charges.tsx"

ERAS = ("old", "middle", "new", "administrative", "founding", "revolution", "colonial", "occupation", "modern", "logo")
ERA_ORDER = {"old": 0, "middle": 1, "new": 2}
MAX_COLOURS = 4
MIN_CONTRAST = 1.7  # WCAG contrast ratio between a charge and what it is drawn on (a white charge on mid-blue is ~5)
PALETTE_DELTA = 0.13  # how far (in RGB, 0–1) a colour may sit from the palette colour it stands for
TEXT_LAYOUTS = {"seal", "badge", "initials", "wordmark"}
# A state whose flags may copy real fascist symbols, the Nazi flag's layout included (the owner's decision,
# 2026-12-18), says so in its flag system (world/registry/flag-system.yaml `real_models: true`, M315); a record of
# its flags opts in with real_model: <state id>. A state whose places' flags may carry letters and icon charges (a
# parody of the seal on a bedsheet) says `place_flags: {letters: true, icons: true}` there.
SYSTEM_KEYS = {"id", "family", "stance", "ratio", "palette", "city_rules", "party_rules", "real_models", "place_flags"}
PLACE_FLAGS = {"letters", "icons"}
# inheritance made visible: the element named and the layouts (or test) that show it
SHOWS = {
    "cross": {"nordic", "cross_canton", "greek_cross", "fimbriated", "quarterly_cross", "saltire"},
    "canton": {"ensign", "canton", "canton_stars", "cross_canton", "stripes", "sun_canton"},
    "stripe": {"bands", "stripes", "soviet_stripe", "wide_center", "spanish_fess", "chief", "chief_stars", "wavy_bars", "tricolour_arms", "bicolour_arms", "canton"},
    "disc": {"offset_disc", "bordure_disc", "ivuran", "split_disc", "lozenge", "rings", "per_saltire", "quarterly_cross", "paly"},
    "border": {"border", "bordure_disc", "banner"},
    "triangle": {"hoist", "triangle_stars", "pall", "serrated_hoist"},
    "shield": {"shield", "tricolour_arms", "bicolour_arms", "lozengy"},
    "aurora": {"aurora"},
}
# the colour each layout draws its charge on: index into colors, or "badge" layouts' own fields
CHARGE_ON = {
    "ensign": 1, "bordure_disc": 1, "rings": -1, "badge": 1, "split_disc": None, "lozenge": 2, "offset_disc": 1,
    "per_saltire": 2, "quarterly_cross": 3, "paly": 2, "tricolour_arms": 3, "shield": 2, "bicolour_arms": 2,
    "lozengy": 2, "canton": 1, "stripes": 2, "canton_stars": 2, "sun_canton": None, "hoist": 0, "triangle_stars": 0,
    "serrated_hoist": 0, "pale": 1, "spanish_fess": 1, "wide_center": 1, "chief_stars": 0, "soviet_stripe": 0, "aurora": 0,
}
def charge_ground(f: dict, on: int) -> str:
    """The colour the charge is painted on, following the layout functions in src/lib/cityFlags.tsx."""
    cols, lay = f["colors"], f["layout"]
    if lay == "bordure_disc":
        return cols[2] if len(cols) > 2 else cols[1]
    if lay == "seal":  # the charge sits on the inner disc (fourth colour, else the field)
        return cols[3] if len(cols) > 3 else cols[0]
    if lay == "ivuran":
        return cols[3] if len(cols) > 3 else "#FFFFFF"
    if lay == "bands":
        ratio = f.get("ratio") or [1] * len(cols)
        i = f.get("charge_band")
        if i is None:  # the middle of the flag: the band that covers the half-way point
            half, at = sum(ratio) / 2, 0
            for i, r in enumerate(ratio):
                if at + r > half:
                    break
                at += r
        return cols[min(i, len(cols) - 1)]
    return cols[on] if -len(cols) <= on < len(cols) else cols[0]


# zh colour words in flag notes, and the hue families they need on the flag
NOTE_COLOURS = {"红": "red", "蓝": "blue", "绿": "green", "黄": "yellow", "金": "yellow", "黑": "black", "紫": "purple", "橙": "orange", "白": "white", "银": "white"}
# well-known real flags: layout family and colour order (named colours), which no flag here may repeat
REAL = [
    ("v", "blue white red"), ("v", "green white red"), ("v", "green white orange"), ("v", "black yellow red"),
    ("v", "blue yellow red"), ("v", "red white red"), ("v", "green yellow red"), ("v", "red yellow green"),
    ("v", "orange white green"), ("v", "red white blue"), ("v", "green white green"), ("v", "blue white blue"),
    ("h", "black red yellow"), ("h", "white blue red"), ("h", "red white blue"), ("h", "white green red"),
    ("h", "red white green"), ("h", "yellow green red"), ("h", "red white"), ("h", "white red"), ("h", "blue yellow"),
    ("h", "red white red"), ("h", "blue black white"), ("h", "red yellow red"), ("h", "red blue red"),
    ("h", "orange white green"), ("h", "red white black"), ("h", "black white green"), ("h", "blue white blue"),
    ("h", "green white blue"), ("h", "white blue white"), ("h", "red yellow green"), ("h", "green yellow red"),
    ("h", "yellow blue red"), ("h", "blue white red"), ("h", "white red white"), ("h", "red black green"),
    ("h", "black red green"), ("h", "light_blue white light_blue"), ("h", "red green"), ("h", "green red"),
    ("nordic", "red white"), ("nordic", "blue yellow"), ("nordic", "red white blue"), ("nordic", "white blue"),
    ("nordic", "blue white red"), ("nordic", "blue red white"), ("disc", "white red"), ("disc", "green red"),
    ("disc", "light_blue yellow"), ("saltire", "blue white"), ("saltire", "white red"), ("greek_cross", "red white"),
]
NAMED = {
    "red": (0.80, 0.10, 0.15), "white": (1, 1, 1), "blue": (0.05, 0.25, 0.60), "navy": (0.05, 0.15, 0.35),
    "light_blue": (0.40, 0.65, 0.90), "yellow": (0.98, 0.80, 0.10), "green": (0.05, 0.50, 0.25),
    "black": (0.05, 0.05, 0.05), "orange": (0.95, 0.50, 0.10), "purple": (0.45, 0.15, 0.50), "maroon": (0.50, 0.08, 0.15),
}


def rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def dist(a: str, b: str) -> float:
    return sum((x - y) ** 2 for x, y in zip(rgb(a), rgb(b))) ** 0.5


def named(h: str) -> str:
    c = rgb(h)
    n = min(NAMED, key=lambda k: sum((x - y) ** 2 for x, y in zip(c, NAMED[k])))
    return {"navy": "blue", "maroon": "red"}.get(n, n)


def hue_family(h: str) -> str:
    r, g, b = rgb(h)
    hh, l, s = colorsys.rgb_to_hls(r, g, b)
    if l > 0.85 or (s < 0.12 and l > 0.6):
        return "white"
    if l < 0.16 or (s < 0.12 and l < 0.35):
        return "black"
    if s < 0.12:
        return "grey"
    deg = hh * 360
    if deg < 15 or deg >= 330:
        return "red"
    if deg < 40:
        return "orange" if l > 0.4 else "red"
    if deg < 70:
        return "yellow"
    if deg < 170:
        return "green"
    if deg < 260:
        return "blue"
    return "purple"


def luminance(h: str) -> float:
    def ch(v: float) -> float:
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def icon_charges() -> set[str]:
    m = re.search(r"ICON_CHARGES\s*=\s*new Set\(\[(.*?)\]\)", CHARGES_TS.read_text(encoding="utf-8"), re.S)
    return set(re.findall(r'"(\w+)"', m.group(1))) if m else set()


def load_records() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for p in sorted((REGISTRY / "flags").glob("*.yaml")) if (REGISTRY / "flags").exists() else []:
        for r in (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("flags", []) or []:
            r["_file"] = p.name
            out[r["id"]] = r
    return out


def load_system() -> dict[str, dict]:
    p = REGISTRY / "flag-system.yaml"
    doc = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {}
    return {s["id"]: s for s in (doc or {}).get("systems", [])}


def system_errors(world=None) -> list[str]:
    """Each flag system is that of a card that exists, and every state-level body has one; it holds only what a flag
    system has, and its two permissions are written as such (M315: they were lists of states in this module). A flag
    record that names a state as its real model (`real_model`) is held to that state's permission (`real_models`), so
    the permission cannot be struck off while a flag still leans on it."""
    out, system = [], load_system()
    if world is not None:
        from . import traits  # noqa: PLC0415
        for sid in system:
            if sid not in world.divisions and not world.off_map(sid) and sid not in world.blocs:
                out.append(f"world/registry/flag-system.yaml: {sid} is no state, division or bloc of the world")
        for sid in sorted(traits.state_level(world) - set(system)):
            out.append(f"{traits.name(world, sid)}: not in world/registry/flag-system.yaml: its flag family, palette and proportions, which its "
                       f"cities', parties' and organisations' flags are held to")
    for fid, r in load_records().items():
        if "real_model" in r and not (system.get(r["real_model"]) or {}).get("real_models"):
            out.append(f"world/registry/flags/{r.get('_file')}: {fid} names {r['real_model']} as its real model, and that state's flag system "
                       f"does not allow real models (world/registry/flag-system.yaml real_models: true)")
    for sid, s in system.items():
        where = f"world/registry/flag-system.yaml: {sid}"
        if extra := sorted(set(s) - SYSTEM_KEYS):
            out.append(f"{where}: unknown keys {', '.join(extra)} (a flag system has {', '.join(sorted(SYSTEM_KEYS))})")
        if "real_models" in s and s["real_models"] is not True:
            out.append(f"{where}: real_models: true lets its flags model real ones; a state that may not leaves it out")
        pf = s.get("place_flags")
        if pf is not None and not (isinstance(pf, dict) and pf and set(pf) <= PLACE_FLAGS and all(v is True for v in pf.values())):
            out.append(f"{where}: place_flags says what its places' flags may carry besides: {{letters: true, icons: true}}, either or both")
    return out


def spec_colours(f: dict) -> list[str]:
    cs = list(f.get("colors", []))
    if f.get("charge") and f.get("charge_color"):
        cs.append(f["charge_color"])
    cs += [x["color"] for x in f.get("extra", []) or []]
    return [c.upper() for c in cs]


def flags_of(world) -> dict[str, tuple[dict, dict]]:
    """Every city-style flag in the sources: id -> (spec, the entry carrying it)."""
    out = {}
    for did, d in world.divisions.items():
        if isinstance(d.get("flag"), dict):
            out[did] = (d["flag"], d)
    for p in world.politics.get("parties", []) + (world.politics.get("organizations") or []):
        if isinstance(p.get("flag"), dict):
            out[p["id"]] = (p["flag"], p)
    return out


def check(world, ents: dict, only: set[str] | None = None) -> dict[str, list[str]]:
    records, system, icons = load_records(), load_system(), icon_charges()
    flags = flags_of(world)
    res: dict[str, list[str]] = {k: [] for k in (
        "every flag has a design record (M201)", "record explains every colour and charge (M201)",
        "colours from the state's palette, at most four (M201)", "charges stand out (M201)",
        "letters and icon charges only where allowed (M201)", "inherited elements visible (M201)",
        "old towns older than new towns (M201)", "meanings sourced (M201)", "no two flags alike, none like a real flag (M201)",
        "flag notes name only the flag's colours (M201)")}
    R = list(res)

    def text_of(e: dict) -> str:
        return figures.worded(" ".join(str((e.get(k) or {}).get("zh", "")) for k in ("notes", "history", "flag_notes", "slogan", "names", "short_names")), "zh", world, e, ents)

    def state_of(eid: str) -> str | None:
        e = ents.get(eid, {})
        chain = [eid, *(e.get("ancestors") or [])]
        home = e.get("state") if e.get("kind") == "party" else e.get("based")
        if home:
            chain = [home, *(ents.get(home, {}).get("ancestors") or [])] + chain
        return next((a for a in chain if a in system), None)

    def place_flags(eid: str, what: str) -> bool:
        """Whether the flag system of the place's state lets its places' flags carry this (letters, icons)."""
        return bool((system.get(state_of(eid)) or {}).get("place_flags", {}).get(what))

    sigs: dict[tuple, str] = {}
    eras: dict[str, list[tuple[int, int, str]]] = {}
    for fid, (f, src) in sorted(flags.items()):
        if only and fid not in only:
            continue
        kind = "party" if fid.startswith("pty_") else "org" if fid.startswith("org_") else "place"
        r = records.get(fid)
        if not r:
            res[R[0]].append(fid)
            continue
        cols = spec_colours(f)
        # 1. the record explains every colour and charge
        els = r.get("elements") or []
        if r.get("era") not in ERAS:
            res[R[1]].append(f"{fid}: era is one of {', '.join(ERAS)}")
        if not all(isinstance(r.get("pattern"), dict) and r["pattern"].get(l) for l in ("zh", "en")):
            res[R[1]].append(f"{fid}: pattern (zh, en): the real-world kind of flag it follows")
        ecols = [str(x.get("color", "")).upper() for x in els if x.get("color")]
        for c in set(cols):
            if not any(dist(c, e) < 0.02 for e in ecols):
                res[R[1]].append(f"{fid}: colour {c} not explained in its record")
        charges = {f.get("charge")} | {x["charge"] for x in f.get("extra", []) or []}
        for ch in charges - {None}:
            if not any(x.get("charge") == ch for x in els):
                res[R[1]].append(f"{fid}: charge {ch} not explained in its record")
        for x in els:
            if not all((x.get("means") or {}).get(l) for l in ("zh", "en")):
                res[R[1]].append(f"{fid}: every element says what it means (zh, en)")
                break
        # 2. palette and number of colours
        distinct = []
        for c in cols:
            if not any(dist(c, d) < 0.02 for d in distinct):
                distinct.append(c)
        if len(distinct) > MAX_COLOURS:
            res[R[2]].append(f"{fid}: {len(distinct)} colours (at most {MAX_COLOURS})")
        st = state_of(fid)
        if kind == "place" and st and not r.get("exception"):
            pal = [p["hex"].upper() for p in system[st].get("palette", [])]
            off = [c for c in distinct if not any(dist(c, p) < PALETTE_DELTA for p in pal)]
            if off:
                res[R[2]].append(f"{fid}: {', '.join(off)} not in {st}'s palette (or say why in exception)")
        if kind != "place" and src.get("color"):
            own = str(src["color"]).upper()
            if not any(dist(own, c) < PALETTE_DELTA for c in distinct[:2]):
                res[R[2]].append(f"{fid}: its own colour {own} is not one of the flag's leading colours")
        # 3. contrast
        on = CHARGE_ON.get(f["layout"], 0)
        if f.get("charge") and on is not None and not f.get("outline"):
            under = charge_ground(f, on)
            fg = f.get("charge_color", "#FFFFFF")
            if contrast(fg, under) < MIN_CONTRAST:
                res[R[3]].append(f"{fid}: charge {f['charge']} {fg} on {under}: contrast {contrast(fg, under):.2f} < {MIN_CONTRAST}")
        # 4. letters and icon charges
        if f.get("text") and not (f["layout"] in TEXT_LAYOUTS and (kind != "place" or place_flags(fid, "letters"))) and not r.get("exception"):
            res[R[4]].append(f"{fid}: letters on a {f['layout']} flag")
        if kind == "place" and not place_flags(fid, "icons") and (bad := charges & icons):
            res[R[4]].append(f"{fid}: icon charge {', '.join(sorted(bad))} on a place's flag")
        # 5. inheritance visible
        inh = r.get("inherits")
        if inh:
            el, frm = inh.get("element"), inh.get("from")
            if el in SHOWS and f["layout"] not in SHOWS[el] and not any(x["charge"] in ("cross", "latin_cross", "greek_cross_charge") for x in f.get("extra", []) or [] if el == "cross"):
                res[R[5]].append(f"{fid}: inherits the {el} of {frm}, but a {f['layout']} flag does not show one")
            parent = flags.get(frm, (None,))[0] if frm else None
            if el == "colours":
                pcols = spec_colours(parent) if parent else ([p["hex"].upper() for p in system.get(frm, {}).get("palette", [])])
                if sum(1 for c in distinct if any(dist(c, p) < PALETTE_DELTA for p in pcols)) < 2:
                    res[R[5]].append(f"{fid}: inherits the colours of {frm} but shares fewer than two")
            if el == "charge" and parent and parent.get("charge") not in charges:
                res[R[5]].append(f"{fid}: inherits {frm}'s charge {parent.get('charge')} but does not carry it")
            if frm and frm not in ents and frm not in flags and frm not in system and not frm.startswith("family:"):
                res[R[5]].append(f"{fid}: inherits from {frm}, which does not exist")
        # 6. eras
        founded = ((src.get("traits") or {}).get("founded"))
        if r.get("era") in ERA_ORDER and kind == "place" and st:
            if founded is None:
                res[R[6]].append(f"{fid}: era {r['era']} but no traits.founded")
            else:
                eras.setdefault(st, []).append((ERA_ORDER[r["era"]], founded, fid))
        # 7. sources
        for x in els:
            s = x.get("source")
            if s is None:
                res[R[7]].append(f"{fid}: {x.get('part')}: no source")
            elif isinstance(s, str):
                if s not in ents and s not in flags and s not in system:
                    res[R[7]].append(f"{fid}: {x.get('part')}: source {s} is not an entity")
            elif isinstance(s, dict):
                phrase = s.get("zh", "")
                pool = text_of(src) + " " + text_of(ents.get(src.get("parent") or src.get("based") or "", {}))
                home = ents[fid].get("state") if ents.get(fid, {}).get("kind") == "party" else None
                pool += " " + text_of(ents.get(home or "", {}))
                if len(phrase) < 2 or phrase not in pool:
                    res[R[7]].append(f"{fid}: {x.get('part')}: '{phrase}' is not in its card")
        # 8. alike
        sig = (st or kind, f["layout"], tuple(sorted(named(c) for c in distinct)), f.get("charge"))
        if sig in sigs:
            res[R[8]].append(f"{fid} looks like {sigs[sig]}")
        sigs[sig] = fid
        lay = f["layout"]
        fam = ("v" if f.get("vertical") else "h") if lay == "bands" else "disc" if lay in ("offset_disc", "bordure_disc") else lay
        seq = " ".join(named(c) for c in f.get("colors", [])[: 3 if lay == "bands" else 2])
        # never the layout of the Nazi flag (a red field, a white disc, a black device), unless the record names one of
        # the states the owner allowed to copy real fascist symbols (2026-12-18) as its real_model
        disc_on = {"offset_disc": 1, "bordure_disc": 1, "rings": 1, "lozenge": 2, "per_saltire": 2, "paly": 2, "quarterly_cross": 3}
        if lay in disc_on and len(f["colors"]) > disc_on[lay] and named(f["colors"][0]) == "red" and named(f["colors"][disc_on[lay]]) == "white" \
                and named(f.get("charge_color", "#FFFFFF")) == "black" \
                and not (system.get(r.get("real_model"), {}).get("real_models") and r.get("real_model") == st):
            res[R[8]].append(f"{fid}: a black device on a white disc on red is the Nazi flag's layout")
        if (fam, seq) in REAL and not r.get("exception"):
            res[R[8]].append(f"{fid}: {lay} {seq} is a well-known real flag")
        # 9. notes name only the flag's colours
        note = (src.get("flag_notes") or {}).get("zh", "")
        fams = {hue_family(c) for c in distinct}
        for w, fam_ in NOTE_COLOURS.items():
            if re.search(w + r"(?!色调|旗手)", note) and fam_ not in fams and not (fam_ == "yellow" and "orange" in fams) and not (fam_ == "white" and "grey" in fams):
                res[R[9]].append(f"{fid}: flag notes name {w} but the flag has no {fam_}")
    for st, rows in eras.items():
        by = {}
        for order, year, fid in rows:
            by.setdefault(order, []).append((year, fid))
        for a, b in ((0, 1), (1, 2), (0, 2)):
            if a in by and b in by and max(by[a])[0] > min(by[b])[0]:
                res[R[6]].append(f"{st}: {max(by[a])[1]} ({max(by[a])[0]}, {'old' if a == 0 else 'middle'}) is younger than {min(by[b])[1]} ({min(by[b])[0]}, {'middle' if b == 1 else 'new'})")
    for rid, r in records.items():
        # a party's or organisation's flag drawn after a real model names its drawing in src/lib/nationFlags.tsx
        drawn = isinstance(r.get("flag"), str) and r["flag"] in NATION_FLAGS and rid.startswith(("pty_", "org_"))
        if rid not in flags and not drawn:
            res[R[0]].append(f"{r['_file']}: {rid} has a record but no city-style flag")
    return res
