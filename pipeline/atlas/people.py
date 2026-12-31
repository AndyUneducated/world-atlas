"""People (M203–): the person registry and the people the built cards name."""
from __future__ import annotations

import datetime
import json
import re
from pathlib import Path


# shared with the site: src/lib/people-rules.json
from . import schema, thumbs, traits  # noqa: E402

RULES = json.loads((Path(__file__).resolve().parents[2] / "src" / "lib" / "people-rules.json").read_text(encoding="utf-8"))
RULES["link"] = r"\[\[(" + schema.ids()["loose"] + r")\]\]"  # a [[link]] in card text; the id's grammar is schema/card.json `ids`
PLACEHOLDER = re.compile(RULES["placeholder"])  # a withheld name or a rule, not a person


def _person(n) -> bool:
    """A holder that is a person by name: zh and en written, and not a withheld name or a rule."""
    return isinstance(n, dict) and isinstance(n.get("zh"), str) and isinstance(n.get("en"), str) and not PLACEHOLDER.match(n["en"])


def seated_people(e: dict):
    """Everyone a card seats who is a person of the registry: schema.holders(e) without the seats whose holder is a
    name only (a company's chief) and without withheld names. Where a card's seats are is said by its kind's
    definition (schema/kinds/<kind>.json `seats`, M313), not found by looking for `name` keys."""
    for holder, seat, box, path, title in schema.holders(e):
        if seat["holder"] != "named" and _person(holder):
            yield holder, seat, box, path, title


def named_people(entities: dict, every_zh: dict[str, set[str]] | None = None) -> dict[str, dict]:
    """Every person named in the built cards, by English name: each holder of a seat that is a person of the registry
    (card or listed). Placeholders for withheld names (Unknown …) are left out. every_zh, when given, collects each
    Chinese name a card gives an English name."""
    out: dict[str, dict] = {}
    for e in entities.values():
        for n, *_ in seated_people(e):
            out.setdefault(n["en"], {"zh": n["zh"], "en": n["en"]})
            if every_zh is not None:
                every_zh.setdefault(n["en"], set()).add(n["zh"])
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
# provinces, party leaders and the heads of organisations and party internationals, the commanders and key posts of
# the forces. Mayors' deputies, party officers and an organisation's other officers keep their names on the cards they
# serve on, with no card of their own. Which seat gives which role is in each kind's definition: `role` on a seat of
# schema/kinds/<kind>.json (holder: card); a seat without one is `listed`.
# the roles, in the order a list ranks people by, and what a person no card seats is filed under: the person card's
# types (schema/enums.json person_role), which the site's types and its ranking are generated from too
UNSEATED = next(v for v, row in schema.names("person_role").items() if row.get("unseated"))
ROLE_ORDER = [v for v in schema.values("person_role") if v != UNSEATED]
PAIR = re.compile(r"·.+(和|与).+·")  # two co-chairs under one name: no card for a pair


def roles(entities: dict) -> dict[str, list[dict]]:
    """Each person's roles on the built cards, by English name: where (at), the seat's path, the role it gives (None
    for a seat that gives no card), its title as that card gives it (a minister's is the ministry's name) and the
    party it names."""
    out: dict[str, list[dict]] = {}
    for e in entities.values():
        for n, seat, box, path, title in seated_people(e):
            role = None if PAIR.search(n["zh"]) else schema.role_of(seat, e)
            out.setdefault(n["en"], []).append({"at": e["id"], "path": path.removesuffix(".name"), "role": role, "title": title or {},
                                                "party": (box or {}).get("party")})
    return out


def in_scope(person_roles: list[dict]) -> bool:
    return any(r["role"] for r in person_roles)


NOW = RULES["now"]  # the world's present year (DECISIONS, 2026-12-16)
DATE = r"\d{4}(?:\.(?:0[1-9]|1[0-2]))?"
WHEN = re.compile(rf"^({DATE})(?:–({DATE}|今))?$")
TOKEN = re.compile(RULES["link"])


def retired_wording() -> dict[str, str]:
    """field → the pattern of its given-up wordings (world/people/wording.yaml `retired`)."""
    import yaml  # noqa: PLC0415
    global _RETIRED
    if _RETIRED is None:
        path = Path(__file__).resolve().parents[2] / "world" / "people" / "wording.yaml"
        _RETIRED = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("retired") or {}
    return _RETIRED


_RETIRED: dict | None = None
LANG_PAIR = ("zh", "en")
MILITARY = ("司令", "参谋长", "元帅", "将军", "指挥官", "总指挥", "卫队长", "统帅")
HQ = re.compile(r"司令部|统帅部")


HONOUR_TEXTS = ("name", "inscription", "manner", "note")  # what an honour's record writes in words (schema/types.json Honour)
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
    over = [] if body.get("kind") == "division" else [*(body.get("ancestors") or []), body.get("state"),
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
    for k in ("titles", "posts", "career"):
        for i, x in enumerate(card.get(k) or []):
            yield f"{k}[{i}]", x
    for i, h in enumerate(card.get("honours") or []):  # an honour is a record (M314): its texts are these
        for k in HONOUR_TEXTS:
            if k in h:
                yield f"honours[{i}].{k}", h[k]
    if isinstance((card.get("died") or {}).get("burial"), dict):
        yield "died.burial", card["died"]["burial"]


# the youngest a card may make a person (docs/people-research.md 第六节): at an entry of the career after the birth,
# and on taking a post. M318: an entry that says what it is (`kind`) is held by its kind: schooling from 5; early work
# and every dated turn from 14; a post or a side post from 18, like a row of `posts` (a job at fifteen is `early`);
# an exile and an illness at any age (a child is carried out, a child falls ill). An entry that does not say yet (a
# career written before M318: counted debt) is held to the youngest of them, as before.
FROM_AGE = {"career": 5, "post": 18}
KIND_FROM_AGE = {"study": 5, "exile": 0, "sick": 0, "post": 18, "side": 18}
WORK_FROM_AGE = 14


def from_age(kind: str | None) -> int:
    """The youngest a person may be at a career entry of this kind (None: one that does not say what it is)."""
    return FROM_AGE["career"] if kind is None else KIND_FROM_AGE.get(kind, WORK_FROM_AGE)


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
        if i and c.get("kind") != "born" and a - by < (least := from_age(c.get("kind"))):
            say(f"career[{i}] {c['when']}: aged {a - by}; " + (f"an entry of kind {c['kind']} is from {least}" if c.get("kind") else f"after the birth, a career starts with schooling, from {least}")
                + " (schooling from 5, early work and every dated turn from 14, a post or side post from 18: docs/people-research.md 第六节)")
    past = False
    when = lambda s: tuple(int(x) for x in s.split("."))  # noqa: E731
    for i, p in enumerate(card.get("posts") or []):
        since, until = str(p.get("since", "")), p.get("until")
        if not re.match(rf"^{DATE}$", since) or not by + FROM_AGE["post"] <= _year(since) <= last:
            say(f"posts[{i}].since is YYYY or YYYY.MM, from age {FROM_AGE['post']}")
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

    # that the party a card seats them for is theirs is held by party_errors, from the field `member_of` (M314)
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
    cap = traits.POMP.get(rules.get("pomp"))  # stated by every state's rules (traits.errors); none is taken for usual
    if cap is not None and len(card.get("honours") or []) > cap:
        say(f"{len(card['honours'])} honours where {state} gives at most {cap}")
    # M259: one wording for the fixed fields (docs/names.md 第九节); the notation of honours is the build's (orders.written)
    for k, bad in retired_wording().items():  # the given-up wordings are data (world/people/wording.yaml)
        if re.search(bad, ((card.get(k) or {}).get("zh") or "")):
            say(f"{k} {((card.get(k) or {}).get('zh'))!r} is not in the agreed wording (M259)")
    return out


def party_errors(world, entities: dict) -> list[str]:
    """M314: a person's party is a field (a row of atlas/checks.py; every build stops on it). The party line is
    words, and links parties for many reasons (one they belong to, one they left, one they may not join, one that
    backed them); `member_of` says which of those are theirs, the one they are known by first, and the site reads
    that alone (src/lib/read partyOf).
    - A party line that links a party has `member_of` beside it: the parties that are theirs, or [] where none is.
    - Every party of `member_of` is a party card, written once, and linked in the party line: the card shows the
      line, and what the field says must be there to read.
    - `member_of: []` comes with the reason, one of two: `independent: true` (they belong to no party) or
      `other_party: {zh, en}` (theirs has no card). A bare [] is refused: it would let a member be written as
      none without a word, and their colour go.
    - A line that links no party has no `member_of`: a party with no card cannot be named by id.
    - The party a card seats them for (a minister's, a mayor's `party`), or at whose head it seats them, is one of
      theirs; or they are of no party (`member_of: []`) and their line links it: an expert or an independent a party
      put there. A member of one party is not seated for another. Known debt: seat_for_another_party."""
    from . import debt  # noqa: PLC0415
    out = []
    by_id = {p["id"]: p["en"] for p in world.people}
    seated = roles(entities)
    other: dict[str, str] = {}
    for card in world.person_cards:
        rs = seated.get(by_id.get(card.get("id"), ""), [])
        mine, line = card.get("member_of"), (card.get("party") or {}).get("zh") or ""
        for p in sorted({r["party"] for r in rs if r.get("party")} | {r["at"] for r in rs if r["role"] == "party_leader"}):
            if not (p in (mine or []) or (mine == [] and p in TOKEN.findall(line))):
                other[f"{card.get('id')} {p}"] = (f"{card.get('id')}: the cards seat them for {p}, which is not among their parties (`member_of`); one whom a party "
                                                  f"seats without their belonging to any writes `member_of: []` and links the party in the party line")
    out += debt.settle("seat_for_another_party", other)
    for card in world.person_cards:
        pid, mine = card.get("id"), card.get("member_of")
        line = (card.get("party") or {}).get("zh") or ""
        linked = [t for t in TOKEN.findall(line) if (entities.get(t) or {}).get("kind") == "party"]
        if mine is None:
            if stray := [k for k in ("independent", "other_party") if k in card]:
                out.append(f"{pid}: `{stray[0]}` is written beside `member_of: []`, for a party line that links parties none of which is theirs")
            if linked:
                out.append(f"{pid}: the party line links {', '.join(dict.fromkeys(linked))}: say which are theirs, the one they are known by first "
                           f"(`member_of: [pty_…]`), or `member_of: []` if none is (a party they left, one they may not join)")
            continue
        if not isinstance(mine, list) or len(set(mine)) != len(mine):
            out.append(f"{pid}: `member_of` is a list of parties, each once")
            continue
        why = [k for k in ("independent", "other_party") if k in card]
        if not mine and len(why) != 1:
            out.append(f"{pid}: `member_of: []` says none of the parties the line links is theirs; say which it is: `independent: true` (they belong to "
                       f"no party) or `other_party: {{zh, en}}` (their party, which has no card). A member of a linked party is written `member_of: [pty_…]`")
        elif mine and why:
            out.append(f"{pid}: `{why[0]}` is written with `member_of: []`; they are of {', '.join(mine)}")
        if not linked:
            out.append(f"{pid}: `member_of` says which of the parties the party line links are theirs; the line links none (link the party: [[pty_…]])")
        for p in mine:
            if (entities.get(p) or {}).get("kind") != "party":
                out.append(f"{pid}: `member_of` names {p}, which is no party")
            elif p not in linked:
                out.append(f"{pid}: `member_of` names {p}, which the party line does not link: the card shows the line")
    return out


# every registered person, and every conflict of the atlas (M318: a war is named by its link; the step that makes the
# people's cards adds them, atlas/cardstage.py): a card may link one whose own card is not written yet, or is made by a
# later step (belong.contract_errors holds every link to its card at the end)
REGISTERED: set[str] = set()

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
        p, rs = reg[pid], person_roles.get(reg[pid]["en"], [])
        carded.add(pid)
        main = main_seat(card, rs, entities)
        e = {"id": pid, "kind": "person", "subtype": main["role"] if main else UNSEATED, "status": "canon",
             "names": {"zh": p["zh"], "en": p["en"], **(card.get("local") or {})},
             "roles": sorted({(r["at"], r["role"]): {"at": r["at"], "role": r["role"]} for r in rs if r["role"]}.values(),
                             key=lambda r: ((r["at"], r["role"]) != ((main or {}).get("at"), (main or {}).get("role")), ROLE_ORDER.index(r["role"]))),
             **({"post": post} if (post := line(card, entities)) else {}),  # its links are written out below
             "state": card.get("state"), **({"notes": card["notes"]} if "notes" in card else {}),
             # which of their party line's parties are theirs, and for one with none of them, why (M314)
             **{k: card[k] for k in ("member_of", "independent", "other_party") if k in card},
             "person": {k: card[k] for k in schema.shape_keys("PersonFacts") if k in card}}  # schema/types.json PersonFacts
        if (st := entities.get(card.get("state") or "")):  # under their state, as its cities are: scope, explore, search
            e["ancestors"] = [st["id"], *(st.get("ancestors") or [])]  # nearest first, as every card's (M312)
        if (PORTRAITS / f"{pid}.webp").exists():
            e["portrait"] = f"portraits/{pid}.webp"
            e["portrait_thumb"] = thumbs.path_for(pid)  # drawn by the build from the portrait (atlas/thumbs.py)
        entities[pid] = e
    for card in world.person_cards:  # once every card's entity exists, so a card may link a person whose card comes later
        if card.get("id") in carded and entities.get(card["id"], {}).get("kind") == "person":
            errors += card_errors(card, reg[card["id"]], person_roles.get(reg[card["id"]]["en"], []), entities, world.honours)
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
        for k in ("titles", "posts", "career"):
            if isinstance(f.get(k), list):
                f[k] = [unlink(x) for x in f[k]]
        if isinstance(f.get("honours"), list):
            f["honours"] = [{k: unlink(v) if k in HONOUR_TEXTS and isinstance(v, dict) else v for k, v in h.items()} if isinstance(h, dict) else h
                            for h in f["honours"]]

    for e in entities.values():  # the id beside the name, on every seat a person with a card holds
        for n, *_ in seated_people(e):
            if (pid := by_en.get(n["en"])) in carded:
                n["id"] = pid
    return errors


def seat_errors(world, entities: dict) -> list[str]:
    """M313: what each seat says of its holder holds (schema/kinds/<kind>.json `seats`, holder: card | listed | named).
    - named (a name only, a company's chief): the name is no registered person's. One who is in the registry is a
      person of the atlas, and their seat is one that says so (a company's `head`).
    - card and listed: the holder is in the registry (run python pipeline/tools/people.py freeze).
    - card: the holder has a person card, and the seat carries its id. A withheld name and a pair of co-chairs
      under one name are no person and are left out.
    A build stops on any of these and --lint lists them (a row of atlas/checks.py)."""
    by_en = {p["en"]: p["id"] for p in world.people}
    out: dict[str, None] = {}
    for e in entities.values():
        for n, seat, _box, path, _title in schema.holders(e):
            if not _person(n):
                continue
            at = f"{e['id']} `{path}`"
            if seat["holder"] == "named":
                if n["en"] in by_en:
                    out[f"{at}: {by_en[n['en']]} is a registered person, and this seat's holder is a name only (holder: named): "
                        f"seat them where a person is seated (a company's `head`), or the name is another's"] = None
                continue
            if n["en"] not in by_en:
                out[f"{at}: its holder is not in world/people/registry.yaml (python pipeline/tools/people.py freeze)"] = None
            elif schema.role_of(seat, e) and not PAIR.search(n["zh"]):
                pid = by_en[n["en"]]
                if (entities.get(pid) or {}).get("kind") != "person":
                    out[f"{at}: the seat gives a card ({schema.role_of(seat, e)}) and {pid} has none yet (world/people/cards)"] = None
                elif n.get("id") != pid:
                    out[f"{at}: its holder {pid} has a card and the seat does not carry the id"] = None
    return list(out)


def coverage(world, entities: dict) -> list[str]:
    """Everyone in the card scope who has no card yet."""
    carded = {c.get("id") for c in world.person_cards}
    reg = {p["en"]: p for p in world.people}
    return [f"{reg[en]['id']} {reg[en]['zh']}" for en, rs in roles(entities).items() if in_scope(rs) and en in reg and reg[en]["id"] not in carded]
