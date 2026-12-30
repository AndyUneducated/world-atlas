"""People (M203–): the person registry and the people the built cards name."""
from __future__ import annotations

import datetime
import json
import re
from pathlib import Path


# shared with the site: src/lib/people-rules.json
from . import thumbs  # noqa: E402

RULES = json.loads((Path(__file__).resolve().parents[2] / "src" / "lib" / "people-rules.json").read_text(encoding="utf-8"))
PLACEHOLDER = re.compile(RULES["placeholder"])  # a withheld name or a rule, not a person


def named_people(entities: dict, every_zh: dict[str, set[str]] | None = None) -> dict[str, dict]:
    """Every person named in the built cards, by English name: each `name` of zh and en under a division, party,
    organisation or international, each party's leader and each court's judges. Placeholders for withheld names
    (Unknown …) are left out. every_zh, when given, collects each Chinese name a card gives an English name."""
    out: dict[str, dict] = {}

    def add(n):
        if isinstance(n, dict) and isinstance(n.get("zh"), str) and isinstance(n.get("en"), str) and not PLACEHOLDER.match(n["en"]):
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
        if e.get("kind") in ("division", "party", "organization", "bloc", "force"):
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


# M204: the roles that give a person a card (the user's scope, 2026-12-16): a state's or territory's leaders, former
# leaders and heirs, ministers, judges, speakers, state offices (army, central bank, prosecutor …), the heads of the
# provinces, party leaders and the heads of organisations and party internationals. Mayors, party officers and an
# organisation's other officers keep their names on the cards they serve on, with no card of their own.
CARD_ROLES = [
    (r"^nation\.head$", "head"), (r"^government\.executive\.head$", "head"),
    (r"^legislature\.head$", "head"), (r"^legislature\.governor$", "head"),
    (r"^government\.executive\.deputy$", "deputy"), (r"^legislature\.deputy$", "deputy"),
    (r"^nation\.heir$", "heir"), (r"^nation\.predecessors\[\]$", "former"),
    (r"^government\.executive\.ministers\[\]$", "minister"), (r"^legislature\.ministers\[\]$", "minister"),
    (r"^government\.judiciary$", "chief_justice"), (r"^legislature\.court$", "chief_justice"),
    (r"^government\.judiciary\.judges\[\]$", "judge"), (r"^legislature\.court\.judges\[\]$", "judge"),
    (r"^legislature\.speaker$", "speaker"), (r"^legislature\.upper\.speaker$", "speaker"),
    (r"^legislature\.opposition$", "opposition"),
    (r"^nation\.offices\[\]$", "office"), (r"^offices\[\]$", "office"), (r"^legislature\.agencies\[\]$", "office"),
    (r"^council\.head$", "unit_head"),  # a province's governor; a city's council head is its mayor (M219)
    (r"^leader$", "party_leader"), (r"^second$", "party_second"), (r"^head$", "org_head"),
    (r"^force\.commander$", "commander"),  # M229: the commander of a state's armed forces, a service or a command
    (r"^force\.offices\[\]$", "staff"),  # M248: a force's other key posts (deputy, chief of staff, commissar …)
]
ROLE_ORDER = RULES["role_order"]


def roles(entities: dict) -> dict[str, list[dict]]:
    """Each person's roles on the built cards, by English name: where (at), the role, its title as that card gives it
    (a minister's is the ministry's name), the party it names and whether the role gives a card."""
    pats = [(re.compile(p), r) for p, r in CARD_ROLES]
    out: dict[str, list[dict]] = {}

    def add(n, path, e, x):
        if not (isinstance(n, dict) and isinstance(n.get("en"), str) and isinstance(n.get("zh"), str)) or PLACEHOLDER.match(n["en"]):
            return
        role = next((r for pat, r in pats if pat.match(path)), None)
        if role == "unit_head" and e.get("subtype") == "locality":
            role = "mayor"
        elif role == "unit_head" and e.get("subtype") != "dependency":
            role = None
        if role in ("party_leader", "party_second") and e.get("kind") != "party" or role == "org_head" and e.get("kind") not in ("organization", "bloc"):
            role = None
        if role in ("commander", "staff") and e.get("kind") != "force":
            role = None
        union = e.get("kind") == "bloc" and e.get("nation")  # a union that governs as a state does: its ministers and judges too
        if role not in (None, "party_leader", "party_second", "org_head", "commander", "staff") and e.get("kind") != "division" and not union:
            role = None
        if re.search(r"·.+(和|与).+·", n["zh"]):  # two co-chairs under one name: no card for a pair
            role = None
        title = (x or {}).get("ministry") or (x or {}).get("title") or {}
        if e.get("kind") == "party" and path == "leader":
            title = e.get("leader_title") or {}
        out.setdefault(n["en"], []).append({"at": e["id"], "path": path, "role": role, "title": title, "party": (x or {}).get("party")})

    def walk(x, path, e):
        if isinstance(x, dict):
            add(x.get("name"), path, e, x)
            for k, v in x.items():
                if k == "judges" and isinstance(v, list):
                    for j in v:
                        add(j, f"{path}.judges[]", e, None)
                walk(v, f"{path}.{k}" if path else k, e)
        elif isinstance(x, list):
            for v in x:
                walk(v, path + "[]", e)

    for e in entities.values():
        if e.get("kind") in ("division", "party", "organization", "bloc", "force"):
            if e.get("kind") == "party":
                add(e.get("leader"), "leader", e, None)
            walk(e, "", e)
    return out


def in_scope(person_roles: list[dict]) -> bool:
    return any(r["role"] for r in person_roles)


NOW = RULES["now"]  # the world's present year (DECISIONS, 2026-12-16)
DATE = r"\d{4}(?:\.(?:0[1-9]|1[0-2]))?"
WHEN = re.compile(rf"^({DATE})(?:–({DATE}|今))?$")
TOKEN = re.compile(RULES["link"])
LANG_PAIR = ("zh", "en")
MILITARY = ("司令", "参谋长", "元帅", "将军", "指挥官", "总指挥", "卫队长", "统帅")
HQ = re.compile(r"司令部|统帅部")


BODIES = ("division", "force", "organization", "party", "bloc")  # the kinds of card a post is held in
FORMER = {"zh": "前{}", "en": "Former {}"}  # how a post no longer held reads after a name


def closed(post: dict) -> bool:
    """A post no longer held: it has an `until`."""
    return post.get("until") is not None


def seated(entities: dict, post: dict, at: str) -> bool:
    """Whether a post is the one a card seats the person in (M311): it is held in that body; or in an organ of it (a
    force, organisation or party the card stands directly over: the force above, the state, the place it is based
    in); or the post names the card as also seating them (a commander who is by that post the city's head). A city
    or province is no organ of its state: a post held in one answers a seat on the state's card only by `also`."""
    body = entities.get(post.get("body") or "") or {}
    over = [] if body.get("kind") == "division" else [*(body.get("ancestors") or []), body.get("state"), body.get("home"),
                                                      (body.get("force") or {}).get("parent")]
    return at == post.get("body") or at in (post.get("also") or []) or at in over


def main_seat(card: dict, person_roles: list[dict], entities: dict) -> dict | None:
    """The seat a person is filed by (their subtype, their place in a list): the one their first post is, so that it
    agrees with the line after their name; of several that post answers, and for a person whose first post no card
    seats, the highest in ROLE_ORDER."""
    seats = [r for r in person_roles if r["role"]]
    first = next((p for p in card.get("posts") or [] if isinstance(p, dict) and not closed(p)), None)
    mine = [r for r in seats if first and r["role"] != "former" and seated(entities, first, r["at"])]
    return min(mine or seats, key=lambda r: ROLE_ORDER.index(r["role"]), default=None)


def line(card: dict, entities: dict) -> dict | None:
    """What is written after a person's name (M311): the first post they hold on their own card, or, for one who
    holds none, the first they held, with its dates. None for a person with no post at all."""
    posts = [p for p in card.get("posts") or [] if isinstance(p, dict)]
    post = next((p for p in posts if not closed(p)), posts[0] if posts else None)
    if not post:
        return None
    return {**{l: FORMER[l].format(post.get(l) or "") if closed(post) else post.get(l) or "" for l in LANG_PAIR},
            **{k: post[k] for k in ("since", "until") if post.get(k) is not None}}


def render(text: str, entities: dict, lang: str) -> str:
    """Text with each [[id]] link written out as that entity's name."""
    return TOKEN.sub(lambda m: ((entities.get(m.group(1)) or {}).get("names") or {}).get(lang, m.group(1)), text)


def _day(x) -> bool:
    """A YYYY-MM-DD that is a real day."""
    try:
        return isinstance(x, str) and len(x) == 10 and bool(datetime.date.fromisoformat(x))
    except ValueError:
        return False


def _year(s: str) -> int:
    return int(str(s)[:4])


def _texts(card: dict):
    """Every {zh, en} text of a card, with where it is."""
    for k in ("ethnicity", "language", "religion", "rank", "clergy", "party", "faction", "notes"):
        if isinstance(card.get(k), dict):
            yield k, card[k]
    for k in ("titles", "posts", "career", "honours"):
        for i, x in enumerate(card.get(k) or []):
            yield f"{k}[{i}]", x
    if isinstance((card.get("died") or {}).get("burial"), dict):
        yield "died.burial", card["died"]["burial"]


def _date_errors(card: dict, born: dict, entities: dict, say) -> list[str]:
    """Dates in order, ages possible, the birthplace founded by the birth year."""
    by = _year(born["date"])
    place = born.get("place")
    if place and place not in entities:
        say(f"born.place {place} is not on the map")
    elif place and isinstance(f := (entities[place].get("traits") or {}).get("founded"), int) and f > by:
        say(f"born {by} in {entities[place]['names']['zh']}, founded {f}")
    died = card.get("died")
    last = NOW
    if died:
        if not _day(died.get("date")) or _year(died["date"]) < by:
            say("died.date is YYYY-MM-DD, after birth")
        else:
            last = _year(died["date"])
    if not died and NOW - by > 100:
        say(f"alive at {NOW - by}")
    prev = 0
    for i, c in enumerate(card.get("career") or []):
        m = WHEN.match(str(c.get("when", "")))
        if not m:
            say(f"career[{i}].when is YYYY, YYYY.MM, or a span of them (–今 for ongoing)")
            continue
        a = _year(m.group(1))
        b = NOW if m.group(2) == "今" else _year(m.group(2)) if m.group(2) else a
        if a < by or b > last or b < a:
            say(f"career[{i}] {c['when']} is outside {by}–{last}")
        if a < prev:
            say(f"career[{i}] {c['when']} comes before the entry above it")
        prev = a
        if i and a - by < 5:
            say(f"career[{i}] {c['when']}: aged {a - by}")
    past = False
    when = lambda s: tuple(int(x) for x in s.split("."))  # noqa: E731
    for i, p in enumerate(card.get("posts") or []):
        since, until = str(p.get("since", "")), p.get("until")
        if not re.match(rf"^{DATE}$", since) or not by + 18 <= _year(since) <= last:
            say(f"posts[{i}].since is YYYY or YYYY.MM, from age 18")
        elif "until" in p and not (isinstance(until, str) and re.match(rf"^{DATE}$", until) and when(since)[:len(when(until))] <= when(until)
                                   and _year(until) <= last):
            say(f"posts[{i}].until is \"YYYY\" or \"YYYY.MM\" in quotes, not before since")
        if not closed(p) and past:
            say(f"posts[{i}] is held now and comes after a post that is closed: the posts held come first")
        past = past or closed(p)
        if not closed(p) and card.get("died"):
            say(f"posts[{i}]: the dead hold no post; close it with until")
    return []


def card_errors(card: dict, person: dict, person_roles: list[dict], entities: dict, honours: dict) -> list[str]:
    """One card against the rules of M204: fields well formed, dates in order and ages possible, places and links
    real, every role the cards give the person among the posts, the party the cards give in the party line, and rank,
    clergy, titles and honours as the state allows."""
    pid, out = card["id"], []
    say = lambda m: out.append(f"{pid} {person['zh']}: {m}")  # noqa: E731
    for k in ("ethnicity", "language", "religion", "rank", "clergy", "party", "faction", "notes", "born", "died", "local"):
        if k in card and not isinstance(card[k], dict):
            say(f"{k} is a mapping")
            card = {**card, k: None}
    for k in ("titles", "posts", "career", "honours"):
        if k in card and not (isinstance(card[k], list) and all(isinstance(x, dict) for x in card[k])):
            say(f"{k} is a list of mappings")
            card = {**card, k: [x for x in card[k] if isinstance(x, dict)] if isinstance(card[k], list) else []}
    for k, xs in (("career", "when"), ("posts", "since")):
        for i, x in enumerate(card.get(k) or []):
            if isinstance(x.get(xs), float):
                say(f"{k}[{i}].{xs} {x[xs]}: write a year and month in quotes, '2001.10'")
    for where, t in _texts(card):
        if not (isinstance(t, dict) and all(isinstance(t.get(l), str) and t[l].strip() for l in LANG_PAIR)):
            say(f"{where} needs zh and en")
            continue
        for l in LANG_PAIR:
            for tok in TOKEN.findall(t[l]):
                if tok not in entities and tok not in REGISTERED:
                    say(f"{where} links {tok}, which is not on the map")
            if sorted(TOKEN.findall(t["zh"])) != sorted(TOKEN.findall(t["en"])):
                say(f"{where}: zh and en link different places")
                break
    if card.get("sex") not in ("m", "f"):
        say("sex is m or f")
    born = card.get("born") or {}
    if not _day(born.get("date")):
        say("born.date is YYYY-MM-DD")
    else:
        out += _date_errors(card, born, entities, say)
    # M311: a post is held in a body, by its id; the card that seats a person is tied to their post by that id, and
    # the title the card gives is in that post's own words
    mine = card.get("posts") or []
    for i, p in enumerate(mine):
        if (entities.get(p.get("body") or "") or {}).get("kind") not in BODIES:
            say(f"posts[{i}].body is the card of the body the post is held in")
        if extra := set(p) - {"body", "also", "zh", "en", "since", "until"}:
            say(f"posts[{i}]: unknown keys {sorted(extra)}")
        for a in p.get("also") or []:
            if not any(r["at"] == a and r["role"] for r in person_roles):
                say(f"posts[{i}].also names {a}, whose card does not seat them")
    posts = " ".join(render(p.get("zh") or "", entities, "zh") for p in mine)
    for r in person_roles:
        if not r["role"]:
            continue
        held = [p for p in mine if seated(entities, p, r["at"])]
        where = entities[r["at"]]["names"]["zh"]
        if r["role"] == "former":
            if not any(closed(p) for p in held):
                say(f"{where} names them a former holder; no closed post of theirs is held in it")
            continue
        if card.get("died"):
            continue
        held = [p for p in held if not closed(p)]
        if not held:
            say(f"{where} seats them ({r['role']}); no post they hold is in it or in an organ of it")
        want = (r["title"] or {}).get("zh", "").split("（")[0]
        if held and want and r["role"] != "judge" and not any(want in render(p.get("zh") or "", entities, "zh") for p in held):
            say(f"no post in {where} names {want}")
    if not card.get("died") and any(r["role"] == "judge" for r in person_roles) and "法官" not in posts and "大法官" not in posts:
        say("a judge's posts name 法官")

    parties = {r["party"] for r in person_roles if r.get("party")} | {r["at"] for r in person_roles if r["role"] == "party_leader"}
    for p in parties:
        if f"[[{p}]]" not in (card.get("party") or {}).get("zh", ""):
            say(f"the cards seat them for {p}; the party line does not link it")
    state = card.get("state")
    rules = honours.get(state) or {}
    if not rules:
        say(f"state {state} has no rules in world/people/honours.yaml")
    if card.get("titles") and not rules.get("cult") and not card.get("monarch"):
        say("titles (称号) only where the state has a cult of the leader, or for a monarch")
    # a headquarters named in a title (司令部, 统帅部: a priest of the high command, a cleric's delegate to a command)
    # does not make the post military
    military = any(r["role"] == "commander" or any(w in HQ.sub("", (r["title"] or {}).get("zh") or "") for w in MILITARY)
                   for r in person_roles if r["role"] not in (None, "former"))
    if military and not card.get("rank"):
        say("a military role needs a rank")
    cap = {"low": 4, "normal": 10, "high": 200}.get(rules.get("pomp", "normal"), 10)
    if len(card.get("honours") or []) > cap:
        say(f"{len(card['honours'])} honours where {state} gives at most {cap}")
    # M259: one wording for the fixed fields and one notation for repeated honours (docs/names.md 第九节)
    for k, bad in (("religion", r"^(无宗教信仰|无)(（|$)|^基督教（路德宗）"), ("language", r"中文"), ("ethnicity", r"^拉诺瓦(高原|西海岸)人")):
        if re.search(bad, ((card.get(k) or {}).get("zh") or "")):
            say(f"{k} {((card.get(k) or {}).get('zh'))!r} is not in the agreed wording (M259)")
    for h in card.get("honours") or []:
        if re.search(r"（[两二三四五六七八九十]次：", h.get("zh") or "") or re.search(r"\((twice|three times|four times|×\d+):", h.get("en") or ""):
            say(f"honour {h.get('zh')!r}: a repeated honour is written （×N，years） / (×N, years) (M259)")
    for h in card.get("honours") or []:  # an honour received N times lists its N years (user 2026-12-21)
        zh = h.get("zh") or ""
        if (m := re.search(r"×(\d+)", zh)) and len(set(re.findall(r"(?<!\d)(?:1[89]|20)\d\d(?!\d)", zh))) < int(m.group(1)):
            say(f"honour {zh!r} is received ×{m.group(1)} but does not list a year for each time")
    return out


REGISTERED: set[str] = set()  # every registered person: a card may link one whose own card is not written yet

CARD_KEYS = ("id", "state", "monarch", "local", "sex", "born", "died", "ethnicity", "language", "religion", "rank", "clergy",
             "titles", "posts", "career", "party", "faction", "notes", "honours", "look")
PORTRAITS = Path(__file__).resolve().parents[2] / "public" / "portraits"


def annotate(world, entities: dict) -> list[str]:
    """M204: a person entity for each card in world/people/cards/ (kind person), and on every card that names a person
    with one, their id beside the name, so the site can open it. Returns the cards' errors (the build warns them).
    M311: `post` is what the site writes after the person's name, from their own card; `roles` says only where other
    cards seat them and as what (the seat's title is that card's wording, not the person's)."""
    reg = {p["id"]: p for p in world.people}
    REGISTERED.update(reg)
    by_en = {p["en"]: p["id"] for p in world.people}
    person_roles = roles(entities)
    errors, carded = [], set()
    for card in world.person_cards:
        pid = card.get("id")
        if pid not in reg:
            errors.append(f"person card {pid} is not in world/people/registry.yaml")
            continue
        if pid in carded:
            errors.append(f"{pid} has two cards")
            continue
        if extra := set(card) - set(CARD_KEYS):
            errors.append(f"{pid}: unknown keys {sorted(extra)}")
        p, rs = reg[pid], person_roles.get(reg[pid]["en"], [])
        carded.add(pid)
        main = main_seat(card, rs, entities)
        e = {"id": pid, "kind": "person", "subtype": main["role"] if main else RULES["unseated"], "status": "canon",
             "names": {"zh": p["zh"], "en": p["en"], **(card.get("local") or {})},
             "roles": sorted({(r["at"], r["role"]): {"at": r["at"], "role": r["role"]} for r in rs if r["role"]}.values(),
                             key=lambda r: ((r["at"], r["role"]) != ((main or {}).get("at"), (main or {}).get("role")), ROLE_ORDER.index(r["role"]))),
             **({"post": post} if (post := line(card, entities)) else {}),  # its links are written out below
             "state": card.get("state"), **({"notes": card["notes"]} if "notes" in card else {}),
             "person": {k: card[k] for k in CARD_KEYS if k in card and k not in ("id", "local", "state", "notes", "look")}}
        if (st := entities.get(card.get("state") or "")):  # under their state, as its cities are: scope, explore, search
            e["ancestors"] = [st["id"], *(st.get("ancestors") or [])]  # nearest first, as every card's (M312)
        if (PORTRAITS / f"{pid}.webp").exists():
            e["portrait"] = f"portraits/{pid}.webp"
            e["portrait_thumb"] = thumbs.path_for(pid)  # drawn by the build from the portrait (atlas/thumbs.py)
        entities[pid] = e
    for card in world.person_cards:  # once every card's entity exists, so a card may link a person whose card comes later
        if card.get("id") in carded and entities.get(card["id"], {}).get("kind") == "person":
            errors += card_errors(card, reg[card["id"]], person_roles.get(reg[card["id"]]["en"], []), entities, world.honours)
    ids = {by_en[en] for en in by_en if by_en[en] in carded}
    # a link to a person with no card yet is written as their name
    def unlink(t):
        return {l: TOKEN.sub(lambda m: m.group(0) if m.group(1) in entities or not m.group(1).startswith("per_")
                             else reg.get(m.group(1), {}).get(l, m.group(1)), v) if isinstance(v, str) and l in ("zh", "en") else v
                for l, v in t.items()}
    for pid in carded:
        e = entities[pid]
        if e.get("notes"):
            e["notes"] = unlink(e["notes"])
        if e.get("post"):
            e["post"] = {**e["post"], **{l: render(unlink(e["post"])[l], entities, l) for l in LANG_PAIR}}
        f = e["person"]
        for k in ("ethnicity", "language", "religion", "rank", "clergy", "party", "faction"):
            if isinstance(f.get(k), dict):
                f[k] = unlink(f[k])
        for k in ("titles", "posts", "career", "honours"):
            if isinstance(f.get(k), list):
                f[k] = [unlink(x) for x in f[k]]

    def mark(n):
        if isinstance(n, dict) and isinstance(n.get("en"), str) and (pid := by_en.get(n["en"])) in carded:
            n["id"] = pid

    def walk(x):
        if isinstance(x, dict):
            mark(x.get("name"))
            for k, v in x.items():
                if k == "judges" and isinstance(v, list):
                    for j in v:
                        mark(j)
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    if ids:
        for e in entities.values():
            if e.get("kind") in ("division", "party", "organization", "bloc", "force"):
                if e.get("kind") == "party":
                    mark(e.get("leader"))
                walk(e)
    return errors


def coverage(world, entities: dict) -> list[str]:
    """Everyone in the card scope who has no card yet."""
    carded = {c.get("id") for c in world.person_cards}
    reg = {p["en"]: p for p in world.people}
    return [f"{reg[en]['id']} {reg[en]['zh']}" for en, rs in roles(entities).items() if in_scope(rs) and en in reg and reg[en]["id"] not in carded]
