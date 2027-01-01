"""Orders, decorations and honours (M221; M314): a card for each state honour in world/people/orders/, and the honours
people and forces hold.

An honour is a record on its holder's card (schema/types.json Honour): the order by id, or for an honour that has no
card (a learned society's prize, a foreign state's medal the atlas has not drawn) its name; the grade, by the key the
order gives it; the year of each conferral; and what the card says of how and why (`manner`, `note`). Nothing is read
out of a sentence. The build writes the sentence the site shows (`written`: docs/names.md 第九节 is the notation) and
lists every order's holders from the same records, and `honour_errors` holds the records to their orders."""
from __future__ import annotations

import re
from pathlib import Path

from . import debt, schema

IMAGES = Path(__file__).resolve().parents[2] / "public" / "orders"
TYPES = schema.values("order_type")  # schema/enums.json, with their names
LANGS = ("zh", "en")
HOLDERS = ("person", "force")  # the kinds of card that hold honours, each in the block named after its kind
# of a record, what its holder's card carries beside the sentence: all of it (schema/types.json HonourRecord)
FACTS = tuple(k for k in schema.shape_keys("HonourRecord"))
# the notation (docs/names.md 第九节): what joins the parts in the brackets, the years, and how a card says an order
# is another state's
SEP = {"zh": "，", "en": ", "}
YEARS = {"zh": "、", "en": ", "}
OPEN = {"zh": "（{}）", "en": "({})"}
FOREIGN = {"zh": "外国勋章", "en": "foreign"}
POSTHUMOUS = {"zh": "追授", "en": "posthumous"}
QUOTED = {"zh": "「{}」", "en": " '{}'"}  # the words an award bears (an inscribed plaque), after the order's name
GRADED = {  # how an order writes a grade with its name (enums.json grade_style)
    "class": {"zh": "{name}{grade}", "en": "{name}, {grade}"},
    "in": {"zh": "{name}{grade}", "en": "{name} in {grade}"},
}
DEVICE = "device"  # the grades are bars added to the plain medal: written in the brackets, with the year each was added


def _orders(world) -> list[dict]:
    return getattr(world, "orders", [])


def grades(order: dict) -> dict[str, dict]:
    """An order card's grades by key, highest first."""
    return {g["key"]: g for g in order["order"].get("grades") or []}


def at_home(entities: dict, issuer: str, state: str) -> bool:
    """Whether an order is the holder's own state's to give: its issuer is that state, something the state lies
    under (a territory's country), a part of the state (a province that has its own decorations), or a union of
    states the state is a member of. Any other issuer is a foreign one."""
    st, by = entities.get(state) or {}, entities.get(issuer) or {}
    return (issuer == state or issuer in (st.get("ancestors") or []) or state in (by.get("ancestors") or [])
            or (by.get("kind") == "bloc" and state in (by.get("member_nations") or [])))


# `ungraded.holders` (schema/enums.json ungraded_holders) → the kinds of holder it lets go without a grade, and whether
# only those for whom the order is their own state's to give (at_home)
UNGRADED = {"any": (HOLDERS, False), "own": (HOLDERS, True), "own_units": (("force",), True)}


def goes_ungraded(entities: dict, facts: dict, state: str | None, kind: str) -> bool:
    """Whether a holder of that kind (person, force) and state may hold the order without one of its grades: the
    order says that is a way of holding it (`ungraded`), and for whom (`holders`: any holder; the issuer's own, for
    whom the order is at_home, as where the grades are for foreigners; or the issuer's own units alone, as where a
    unit is honoured as a body and its people each in a grade)."""
    u = facts.get("ungraded")
    if not u:
        return False
    kinds, own = UNGRADED[u["holders"]]
    return kind in kinds and (not own or at_home(entities, facts["issuer"], state or ""))


# what a record's words may not say, because a field says it (M314 review B1). A count of conferrals is the number
# of `years`; these are the spellings it used to have. (第四次续签, 三次遭袭, 214 times in ten years are not counts
# of conferrals and are not matched: the count is followed by a colon, or is the whole of the text.)
COUNTED = {"zh": re.compile(r"(?:[两二三四五六七八九十]|\d+)次[：:]|^第[二三四五六七八九十]次|每年一次|[×x]\s*\d"),
           "en": re.compile(r"\b(?:twice|thrice|(?:two|three|four|five|six|seven|eight|nine|ten|\d+) times)\b\s*[:,]|\b(?:twice|thrice|(?:two|three|four|five|six|seven|eight|nine|ten) times)$"
                            r"|^(?:second|third|fourth|fifth|sixth) award$|\ba (?:second|third|fourth|fifth) time\b|\bevery year\b|×\s*\d", re.I)}
YEAR = re.compile(r"(?<!\d)(1[7-9]\d\d|20[0-5]\d)(?!\d)")


def prose_errors(h: dict) -> list[str]:
    """What is wrong with the words of one record (`manner`, `note`), as facts go. They say how and for what; when
    and how often are fields. So: no count of conferrals (COUNTED); no year in `manner`; and in `note` no year
    later than the first conferral, for what was done to an award after it was conferred is a further conferral
    (`years`) or a bar or device added (`grade`, `grade_years`). A year not after the first conferral is what the
    award was for (the 2035 defence, for an award of 2036) and stands. A record with no `years` has no year in its
    words at all: that year is the conferral, or the record still owes one."""
    out = []
    first = (h.get("years") or [None])[0]
    for k in ("manner", "note"):
        t = h.get(k)
        if not isinstance(t, dict):
            continue
        for l in LANGS:
            text = t.get(l) or ""
            if m := COUNTED[l].search(text):
                out.append(f"`{k}.{l}` counts conferrals in words ({m.group(0)!r}): list the year of each in `years: [..]`, and the build writes ×N")
            ys = [int(y) for y in YEAR.findall(text)]
            if ys and k == "manner":
                out.append(f"`manner.{l}` holds a year ({ys[0]}): the year of a conferral is written in `years`, and `manner` says only how it was conferred")
            elif ys and first is None:
                out.append(f"`note.{l}` holds a year ({ys[0]}) and the record has no `years`: write the year of each conferral in `years: [..]`")
            elif late := [y for y in ys if y > first]:
                out.append(f"`note.{l}` holds {late[0]}, after the conferral of {first}: a further conferral is a year of `years`; a bar or device added later is "
                           f"`grade` with `grade_years: [{late[0]}]` (the order declares it: grades, grade_style: device); what the award was for is not later than it")
    return out


def state_of(holder: dict) -> str | None:
    """The state a holder's honours are its own state's or foreign to: the one its record names."""
    return holder.get("state")


def honours_of(e: dict) -> list:
    """The honours on a person's or a force's card or record."""
    block = e.get(e.get("kind") or "") if e.get("kind") in HOLDERS else e
    return (block or {}).get("honours") or []


def written(h: dict, order: dict | None, foreign: bool) -> dict:
    """The sentence of one honour, in two parts: `title`, the honour's name as its holder's card writes it (the
    order as a link, under the name it goes by abroad on a foreigner's card, then the words the award bears and the
    grade), and `detail`, the brackets: that it is foreign, how it was conferred, ×N for an honour received more than
    once, each year, a bar and the year it was added, that it was posthumous, the note. `order` is the order's card, None for an honour
    with none."""
    title, detail = {}, {}
    style = order["order"].get("grade_style", "class") if order else None
    for l in LANGS:
        grade = grades(order)[h["grade"]][l] if "grade" in h else None
        if order is None:
            title[l] = h["name"][l]
        else:
            own = order["names"][l]
            name = (order["order"]["abroad"][l] if foreign else own).replace(own, f"[[{order['id']}]]", 1)
            if "inscription" in h:
                name += QUOTED[l].format(h["inscription"][l])
            title[l] = GRADED[style][l].format(name=name, grade=grade) if grade and style != DEVICE else name
        years = [str(y) for y in h.get("years") or []]
        # a bar or device is a common noun inside the brackets: the English is not capitalised there
        bar = (grade.lower() if l == "en" else grade) if grade and style == DEVICE else None
        added = YEARS[l].join(str(y) for y in h.get("grade_years") or [])
        parts = [FOREIGN[l] if foreign else None,
                 h["manner"][l] if "manner" in h else None,
                 f"×{len(years)}" if len(years) > 1 else None,
                 YEARS[l].join(years) or None,
                 # a bar after the medal's year carries its own years; a bar alone is followed by them
                 f"{bar} {added}" if bar and years else bar,
                 added if bar and not years else None,
                 POSTHUMOUS[l] if h.get("posthumous") else None,
                 h["note"][l] if "note" in h else None]
        if any(parts):
            detail[l] = OPEN[l].format(SEP[l].join(x for x in parts if x))
    return {"title": title, **({"detail": detail} if detail else {})}


def sentence(w: dict, lang: str) -> str:
    """title and detail as one line, links left as tokens."""
    return w["title"][lang] + ((" " if lang == "en" else "") + w["detail"][lang] if "detail" in w else "")


def _sound(h, orders: dict) -> bool:
    """A record the build can write out: honour_errors says what is wrong with one that is not."""
    if not isinstance(h, dict) or ("order" in h) == ("name" in h):
        return False
    o = orders.get(h.get("order")) if "order" in h else None
    if "order" in h and (o is None or ("grade" in h and h["grade"] not in grades(o))):
        return False
    if o is not None and "grade" in h and (o["order"].get("grade_style") == DEVICE) != bool(h.get("grade_years")):
        return False
    return "name" not in h or schema.check(h["name"], schema.parse("text"), None) is None


def annotate(world, entities: dict) -> list[str]:
    """Add the order cards; on every person's and force's card write each honour's sentence beside its record; and
    list each order's holders from the records. Returns the problems found in the orders' own records."""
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
                       **{k: o[k] for k in schema.shape_keys("OrderFacts") if k in o}},
             "holders": []}
        if (IMAGES / f"{oid}.webp").exists():
            e["image"] = f"orders/{oid}.webp"
        entities[oid] = e

    orders = {k: e for k, e in entities.items() if e.get("kind") == "order"}
    for p in [e for e in entities.values() if e.get("kind") in HOLDERS]:
        if honours_of(p):
            p[p["kind"]]["honours"] = [x for h in honours_of(p) if (x := _card(h, p, orders, entities))]
    for oid, held in holders(entities).items():
        orders[oid]["holders"] = held
    return errors


def _card(h, holder: dict, orders: dict, entities: dict) -> dict | None:
    """One honour as its holder's card carries it: the record whole (FACTS: the order or the honour's name, grade,
    years, inscription, manner, note) and the sentence the build writes of it. None for a record that cannot be
    written out: honour_errors stops the build on it."""
    if isinstance(h, dict) and "title" in h:
        return h  # a card built before (verify.py runs this over the built data)
    if not _sound(h, orders):
        return None
    o = orders.get(h.get("order"))
    foreign = o is not None and not at_home(entities, o["order"]["issuer"], state_of(holder))
    if foreign and "abroad" not in o["order"]:
        return None
    return {**{k: h[k] for k in FACTS if k in h}, **written(h, o, foreign)}


def holders(entities: dict) -> dict[str, list[dict]]:
    """Each order's holders, from the honours on the cards: one entry per holder and grade (two records of the same
    award join their years; a bar's year is the year the holder came to that grade), the highest grade first, then
    by the first year and the holder's name."""
    orders = {k: e for k, e in entities.items() if e.get("kind") == "order"}
    out: dict[str, list[dict]] = {k: [] for k in orders}
    for p in [e for e in entities.values() if e.get("kind") in HOLDERS]:
        for h in honours_of(p):
            if h.get("order") not in orders:
                continue
            years = list(h.get("grade_years") or h.get("years") or [])
            same = next((x for x in out[h["order"]] if x["id"] == p["id"] and x.get("grade") == h.get("grade")), None)
            if same:
                if joined := sorted({*same.get("years", []), *years}):
                    same["years"] = joined
                continue
            # without a grade on an order that has grades: `ungraded` where the order says that is a way for this
            # holder to hold it (goes_ungraded); neither where it is a known fault (debt: honour_without_grade)
            f = orders[h["order"]]["order"]
            plain = "grade" not in h and bool(f.get("grades")) and goes_ungraded(entities, f, state_of(p), p["kind"])
            out[h["order"]].append({"id": p["id"], **({"grade": h["grade"]} if "grade" in h else {}), **({"ungraded": True} if plain else {}),
                                    **({"years": years} if years else {})})
    for oid, held in out.items():
        rank = {k: i for i, k in enumerate(grades(orders[oid]))}
        held.sort(key=lambda x: (rank.get(x.get("grade"), len(rank)), (x.get("years") or [9999])[0], entities[x["id"]]["names"]["zh"]))
    return out


def _holders(world):
    """Every source record that holds honours: (kind, record)."""
    yield from (("person", c) for c in getattr(world, "person_cards", []))
    yield from (("force", f) for f in getattr(world, "forces", []))


def honour_errors(world, entities: dict) -> list[str]:
    """M314: every honour is a record its order bears out (a row of atlas/checks.py; every build stops on it).

    - It names an order by id, or (an honour with no card) gives its `name`: one of the two. A decoration the
      holder's own state gives is never a `name`: it has a card.
    - A foreign order (at_home says which are not) says what it is called abroad (`abroad`, on the order).
    - `grade` is a key of the order's grades. An order with grades is held in one of them, unless the order says
      what holding it without one is and for whom (`ungraded`, goes_ungraded) and the holder is one of those.
      Known debt: honour_without_grade.
    - An order whose every award bears words of its own (`inscribed`) has them on the record (`inscription`; known
      debt: honour_without_inscription), and no other does. `grade_years` (the year each bar or device was
      added) is written exactly for a grade of an order whose grades are bars (grade_style device), and is not
      before the medal.
    - The words of a record say how and for what, not when or how often (prose_errors).
    - Each year is from the order's establishment on (known debt: award_before_established), one of the order's
      `award_years` where it is given only on set occasions (a bar's year too), not after the
      holder's death unless the record says `posthumous`, and not after the atlas's present; the years are in order and none twice (so ×N is the number
      of years, by construction), and no two rows of one card give the same order in the same grade for the same year (M320). An honour gives its year. Known debt: honour_without_year.
    The order's own record: its grades have keys, each once; `abroad` holds the order's own name (the link stands
    where the name does); `award_years` are in order, from its establishment to the present."""
    from .people import NOW, _year  # noqa: PLC0415
    out: list[str] = []
    orders = {k: e for k, e in entities.items() if e.get("kind") == "order"}
    for oid, o in orders.items():
        f = o["order"]
        keys = [g.get("key") for g in f.get("grades") or []]
        if len(set(keys)) != len(keys) or not all(isinstance(k, str) and re.fullmatch(r"[a-z][a-z0-9_]*", k) for k in keys):
            out.append(f"{oid}: each grade has a `key` of its own (lower case, digits, _), by which a holder's record names it")
        if "abroad" in f and any(o["names"][l] not in f["abroad"][l] for l in LANGS):
            out.append(f"{oid}: `abroad` is the order's name as a foreigner's card writes it, and holds the name itself ({o['names']['zh']} / {o['names']['en']})")
        if "ungraded" in f and not keys:
            out.append(f"{oid}: `ungraded` says what holding the order without one of its grades is; it has no grades")
        if f.get("grade_style") and not keys:
            out.append(f"{oid}: `grade_style` says how its grades are written; it has no grades")
        if "award_years" in f:
            given = f["award_years"]
            if not given or sorted(set(given)) != given:
                out.append(f"{oid}: `award_years` lists each year the honour was given, in order, none twice")
            elif given[-1] > NOW or ("established" in f and given[0] < f["established"]):
                out.append(f"{oid}: `award_years` are the years it was given: none before it was established ({f.get('established')}), none after {NOW}, the atlas's present")
    by_name = sorted(orders.values(), key=lambda o: -len(o["names"]["zh"]))
    no_grade: dict[str, str] = {}
    no_year: dict[str, str] = {}
    early: dict[str, str] = {}
    no_words: dict[str, str] = {}
    for kind, rec in _holders(world):
        hid, state = rec.get("id"), rec.get("state")
        died = _year(rec["died"]["date"]) if isinstance((rec.get("died") or {}).get("date"), str) and re.match(r"\d{4}", rec["died"]["date"]) else None
        given: dict[tuple, dict[int, int]] = {}  # (order, grade) → year → the row that gives it
        for i, h in enumerate(rec.get("honours") or []):
            at = f"{hid} honours[{i}]"
            if isinstance(h, dict) and "order" in h:
                for y in [y for y in h.get("years") or [] if type(y) is int]:
                    first = given.setdefault((h["order"], h.get("grade")), {}).setdefault(y, i)
                    if first != i:
                        out.append(f"{at}: {h['order']} is given for {y} here and in honours[{first}]: one conferral is one year of one row")
            if not isinstance(h, dict) or ("order" in h) == ("name" in h):
                out.append(f"{at}: an honour names its order (`order: ord_…`) or, where the honour has no card, gives its `name: {{zh, en}}`: one of the two")
                continue
            years, added = h.get("years") or [], h.get("grade_years") or []
            if not all(type(y) is int for y in years + added) or sorted(set(years)) != years or sorted(set(added)) != added:
                out.append(f"{at}: `years` (and `grade_years`) list the year of each conferral (of each bar added), in order, none twice")
                continue
            out += [f"{at}: {m}" for m in prose_errors(h)]
            for y in years + added:
                if y > NOW:
                    out.append(f"{at}: {y} is after {NOW}, the atlas's present")
                if died is not None and y > died and not h.get("posthumous"):
                    out.append(f"{at}: {y} is after the holder's death in {died}: an honour conferred on the dead says so (`posthumous: true`)")
            if h.get("posthumous") and (died is None or not years or years[-1] < died):
                out.append(f"{at}: `posthumous` is written of an honour conferred in or after the year of the holder's death")
            if "order" not in h:
                for k in ("grade", "grade_years", "inscription"):
                    if k in h:
                        out.append(f"{at}: `{k}` is written of an order's award; this honour names no order")
                mine = next((o for o in by_name if o["names"]["zh"] in h["name"].get("zh", "") and at_home(entities, o["order"]["issuer"], state)), None)
                if mine:
                    out.append(f"{at}: {h['name'].get('zh')} is {mine['id']}, a decoration of the holder's own state: write `order: {mine['id']}`, not `name`")
                if not years:
                    no_year[f"{hid} {h['name'].get('zh')}"] = f"{at}: an honour gives the year it was conferred (`years`)"
                continue
            o = orders.get(h["order"])
            if o is None:
                out.append(f"{at}: {h['order']} is no order (world/people/orders)")
                continue
            f, gs = o["order"], grades(o)
            label = f"{o['id']} {o['names']['zh']}"
            if not at_home(entities, f["issuer"], state) and "abroad" not in f:
                out.append(f"{at}: {label} is a foreign order to {state}; its record says what it is called abroad (`abroad: {{zh, en}}`, world/people/orders)")
            device = f.get("grade_style") == DEVICE
            if "grade" in h and h["grade"] not in gs:
                out.append(f"{at}: {h['grade']!r} is not a grade of {label} ({', '.join(gs) or 'it has none'})")
                continue
            if "grade" not in h and gs and not goes_ungraded(entities, f, state, kind):
                whom = {"own": " by its issuer's own people and units, and this holder is not one of them",
                        "own_units": " by its issuer's own units, and this holder is not one of them", "any": ""}[f["ungraded"]["holders"]] if "ungraded" in f else ""
                no_grade[f"{hid} {o['id']} {years[0] if years else ''}".strip()] = (
                    f"{at}: {label} is held in one of its grades ({', '.join(gs)}); write `grade`"
                    + (f" (it is held without one only{whom})" if "ungraded" in f else
                       ", or, if the order is also held without one, say what that is and by whom on the order (`ungraded: {zh, en, holders: own | own_units | any}`)"))
            if "inscription" in h and not f.get("inscribed"):
                out.append(f"{at}: `inscription` (the words the award bears) is written for an order whose record says `inscribed: true`; {label} does not")
            elif f.get("inscribed") and "inscription" not in h:
                no_words[f"{hid} {o['id']} {years[0] if years else ''}".strip()] = f"{at}: every award of {label} bears words of its own: write them (`inscription: {{zh, en}}`)"
            if bool(added) != (device and "grade" in h):
                out.append(f"{at}: `grade_years` lists the year each bar or device was added: written for a grade of an order whose grades are bars "
                           f"(grade_style: device), and for no other; {label} {'is' if device else 'is not'} one")
            elif added and years and added[0] < years[0]:
                out.append(f"{at}: `grade_years` {added} are the years the bar was added, not before the medal ({years[0]})")
            if not years and not added:
                no_year[f"{hid} {o['id']}"] = f"{at}: an honour gives the year it was conferred (`years`)"
            since = f.get("established")
            for y in years:
                if since and y < since:
                    early[f"{hid} {o['id']} {y}"] = f"{at}: {label} was established in {since}, after its award in {y}"
                elif "award_years" in f and y not in f["award_years"]:
                    out.append(f"{at}: {label} was given in {', '.join(map(str, f['award_years']))} (its `award_years`) and in no other year; this award is dated {y}")
            for y in added:  # a bar or device is given on the order's occasions too
                if "award_years" in f and y not in f["award_years"]:
                    out.append(f"{at}: {label} was given in {', '.join(map(str, f['award_years']))} (its `award_years`) and in no other year; its bar is dated {y}")
    out += debt.settle("honour_without_grade", no_grade)
    out += debt.settle("honour_without_year", no_year)
    out += debt.settle("award_before_established", early)
    out += debt.settle("honour_without_inscription", no_words)
    return out
