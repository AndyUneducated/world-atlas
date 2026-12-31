"""The person registry, world/people/registry.yaml (M203): every officeholder's permanent id and frozen name.

    python pipeline/tools/people.py freeze   # register everyone the last build drew or named who is not registered yet
    python pipeline/tools/people.py check    # list who is not registered, without writing
    python pipeline/tools/people.py brief <state id>   # a state's people in card scope, places, parties (JSON), for card writers
    python pipeline/tools/people.py lint <cards.yaml …>  # check card files without building
                                             # (which file a new card goes into: python pipeline/new_card.py person <state id>)
    python pipeline/tools/people.py register per_xxxxxx 中文名 "English Name" [per_… 中文名 "English Name" …]
                                             # register written people (ids from `pipeline/new_id.py per N`)

A drawn person (a minister, a judge, a mayor …) is registered under the draw keys that give that name, and from then on
the build takes the name from here instead of drawing it, so that nothing added later renames anyone. A person written
in the data (a party leader, a head of state, a named officeholder) is registered by name (written: true). freeze runs
`build.py --text` to collect the drawn names; it never changes a registered person's id or name."""
from __future__ import annotations

import json
import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas.people import named_people  # noqa: E402
from atlas.world import B32  # noqa: E402

REGISTRY = ROOT / "world" / "people" / "registry.yaml"
ENTITIES = ROOT / "public" / "data" / "entities.json"
HEADER = """# Person registry (M203): every officeholder's permanent id (per_…) and frozen name. Written by
# `python pipeline/tools/people.py freeze`; the build takes a drawn person's name from here by its draw keys (keys:),
# and a person written in the data is listed by name (written: true). Never change an id; a rename changes zh/en here.
"""


def load() -> list[dict]:
    return (yaml.safe_load(REGISTRY.read_text(encoding="utf-8")) or {}).get("people") or [] if REGISTRY.exists() else []


def drawn_names() -> dict[str, dict]:
    with tempfile.TemporaryDirectory() as tmp:
        dump = Path(tmp) / "drawn.json"
        subprocess.run([sys.executable, str(ROOT / "pipeline" / "build.py"), "--text"], check=True,
                       env={**os.environ, "ATLAS_DUMP_NAMES": str(dump)}, stdout=subprocess.DEVNULL)
        return json.loads(dump.read_text(encoding="utf-8"))


def mint(taken: set[str]) -> str:
    while True:
        pid = "per_" + "".join(secrets.choice(B32) for _ in range(6))
        if pid not in taken:
            taken.add(pid)
            return pid


def merge(people: list[dict], drawn: dict[str, dict], named: dict[str, dict]) -> tuple[list[dict], int]:
    by_en = {p["en"]: p for p in people}
    keyed = {k for p in people for k in p.get("keys", [])}
    ids = {p["id"] for p in people}
    added = 0
    for key, n in drawn.items():
        if key in keyed:
            continue
        p = by_en.get(n["en"])
        if p is None:
            p = by_en[n["en"]] = {"id": mint(ids), "zh": n["zh"], "en": n["en"], "keys": []}
            people.append(p)
            added += 1
        p.setdefault("keys", []).append(key)
        p.pop("written", None)
    for en, n in named.items():
        if en not in by_en:
            p = by_en[en] = {"id": mint(ids), "zh": n["zh"], "en": en, "written": True}
            people.append(p)
            added += 1
    return people, added


def write(people: list[dict]) -> None:
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    lines = [HEADER, "people:\n"]
    for p in people:
        lines.append("  - " + yaml.safe_dump(p, allow_unicode=True, default_flow_style=True, width=100000, sort_keys=False).strip() + "\n")
    text = "".join(lines)
    assert (yaml.safe_load(text) or {}).get("people") == people, "registry does not read back as written"
    tmp = REGISTRY.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(REGISTRY)


def brief(state: str) -> dict:
    """What a card writer needs for one state (M208): everyone in scope there with their roles and the text that
    already names them, and the state's places, parties and organisations with their ids."""
    import re
    from atlas import orders as O
    from atlas import people as P
    ents = json.loads(ENTITIES.read_text(encoding="utf-8"))
    reg = {p["en"]: p for p in load()}
    st = ents[state]
    under = lambda e: state in (e.get("ancestors") or []) or e.get("id") == state  # noqa: E731
    roles = P.roles(ents)
    texts = [(e["id"], e["names"]["zh"], (e.get("notes") or {}).get("zh", "")) for e in ents.values() if e.get("notes")]
    out = {"state": {"id": state, "zh": st["names"]["zh"], "en": st["names"]["en"]},
           # M316: a card's file follows from its state
           "file": f"Write new cards into the file that `python pipeline/new_card.py person {state} <how many>` names (the state's file with the "
                   f"highest number, or the next number when it is full), each with `state: {state}`. A person of another state goes into that "
                   "state's file. Cards on file never move.",
           # M311: how the roles below become the card's posts, so a new card is written in the shape the build checks
           "posts": "One line per post, held ones first, the main one first: {body: <id>, zh, en, since}. body is the card of the body the "
                    "post is held in: for a role below, its `at` (or the card of an organ of it); write the role's title in the post's "
                    "words. A post that by itself seats the person on another card too (a commander who is the city's head) adds "
                    "also: [<that card's id>]. A former holder's post is closed with until. See docs/people-research.md.",
           # M314: an honour is a record and a party is a field, so a new card is written in the shape the build checks
           "honours": "One record per honour, not a sentence: {order: <id of an order below>, grade: <a key of its grades>, years: [each year]}, with "
                      "manner: {zh, en} (how it was conferred) and note: {zh, en} (what for) where the card says more. An honour with no card "
                      "(a society's prize) gives name: {zh, en} in place of order. A decoration of the person's own state is always an `order`; "
                      "an order with grades is held in one unless its `ungraded` lets this holder go without (holders: own_units lets its units, never a person). When and how often are fields, never "
                      "words: every conferral is a year of `years` (no 两次：, twice:, ×N in manner or note), and a bar or device added later is "
                      "grade + grade_years: [year] on an order whose grades are devices. The build writes the sentence. See docs/people-research.md 第六节.",
           "party": "The party line is words; link each party that has a card ([[pty_…]]). If it links any, write member_of beside it: the linked "
                    "parties that are theirs, the main one first; or [] if none is, and then why: independent: true (of no party: one they left, "
                    "one they may not join) or other_party: {zh, en} (their party has no card). A party a role "
                    "below seats them for is in member_of, unless they belong to none and their line links it.",
           # M315: whether a rank is off the officers' ladder is a field, not read from the rank's words
           "rank": "A commander's rank is a rung of a ladder of the state's forces. A member of a staff whose rank is none says which kind it "
                   "is beside it: rank_standing: honorary (the rank then ends （荣誉军衔）), former (ends （原衔）) or enlisted (a senior "
                   "enlisted adviser's grade). A general officer's rank counts toward the state's band: how many generals it "
                   "has and how high its highest rank stands are held to its regime and strength (world/registry/rank-bands.yaml; "
                   "build.py --check names the state when a card takes it out of band). See docs/military.md「将官和兵力」.",
           "people": [], "places": [], "parties": [], "organisations": [], "orders": []}
    for en, rs in roles.items():
        mine = [r for r in rs if r["role"] and (under(ents[r["at"]]) or ents[r["at"]].get("kind") in ("party", "organization", "bloc")
                and (ents[r["at"]].get("state") == state or ents[r["at"]].get("based") == state or under(ents.get(ents[r["at"]].get("based") or ents[r["at"]].get("state") or "", {}))))]
        if not mine or en not in reg:
            continue
        p = reg[en]
        said = [f"{eid} {name}: " + " ".join(x for x in re.split("(?<=。)", t) if p["zh"] in x)[:600] for eid, name, t in texts if p["zh"] in t]
        out["people"].append({"id": p["id"], "zh": p["zh"], "en": p["en"],
                              "roles": [{"at": r["at"], "at_zh": ents[r["at"]]["names"]["zh"], "role": r["role"], "title": r["title"], "party": r.get("party")} for r in mine],
                              "mentioned": said[:8]})
    for e in ents.values():
        if e.get("kind") == "division" and under(e) and e["id"] != state:
            out["places"].append({"id": e["id"], "zh": e["names"]["zh"], "en": e["names"]["en"], "subtype": e.get("subtype"),
                                  "founded": (e.get("traits") or {}).get("founded")})
        elif e.get("kind") == "party" and (e.get("state") == state or under(ents.get(e.get("state") or "", {}))):
            out["parties"].append({"id": e["id"], "zh": e["names"]["zh"], "en": e["names"]["en"]})
        elif e.get("kind") == "organization" and (e.get("based") == state or under(e)):
            out["organisations"].append({"id": e["id"], "zh": e["names"]["zh"], "en": e["names"]["en"]})
        elif e.get("kind") == "order" and O.at_home(ents, e["order"]["issuer"], state):  # what the state's own people are given
            f = e["order"]
            out["orders"].append({"id": e["id"], "zh": e["names"]["zh"], "en": e["names"]["en"], "precedence": f["precedence"],
                                  **{k: f[k] for k in ("established", "grades", "ungraded", "grade_style", "inscribed") if k in f}})
    out["orders"].sort(key=lambda o: o["precedence"])
    return out


def lint(paths: list[str]) -> int:
    """Check card files against the rules without building or writing anything: what the build would warn."""
    import yaml as Y
    from types import SimpleNamespace
    from atlas import filing, schema
    from atlas import orders as O
    from atlas import people as P
    from atlas.world import World, _TextDates
    world = World()
    ents = json.loads(ENTITIES.read_text(encoding="utf-8"))
    reg = {p["id"]: p for p in load()}
    P.REGISTERED.update(reg)
    cards = [c for p in paths for c in (Y.load(Path(p).read_text(encoding="utf-8"), Loader=_TextDates) or {}).get("cards") or []]
    for c in world.person_cards + cards:  # every person with a card counts as on the map, for links between them
        if c.get("id") in reg:
            ents.setdefault(c["id"], {"id": c["id"], "kind": "person", "names": {"zh": reg[c["id"]]["zh"], "en": reg[c["id"]]["en"]}})
    roles = P.roles(ents)
    bad = 0
    named = {Path(p).resolve() for p in paths}
    for m in filing.errors(world):  # M316: a file under world/people/cards is one of its cards' state, and not over the limit
        if (ROOT / m.split(": ")[0]).resolve() in named:
            print(m); bad += 1
    for c in cards:
        if c.get("id") not in reg:
            print(f"{c.get('id')}: not in the registry"); bad += 1
            continue
        for m in schema.source_errors("person", c, c["id"]):  # its shape, as --check holds it (an honour that is a sentence is refused here)
            print(m); bad += 1
        for m in P.card_errors(c, reg[c["id"]], roles.get(reg[c["id"]]["en"], []), ents, world.honours):
            print(m); bad += 1
    # M314: the honours against their orders and the party against the party line, as the build holds them
    # (over every card, these in place of the ones on file, so that the lists of known debt are judged whole)
    mine = {c.get("id") for c in cards}
    these = SimpleNamespace(person_cards=cards + [c for c in world.person_cards if c.get("id") not in mine], forces=world.forces, people=world.people)
    for m in O.honour_errors(these, ents) + P.party_errors(these, ents):
        if m.split(" ")[0].rstrip(":") in mine:
            print(m); bad += 1
    print(f"{len(cards)} cards, {bad} problems")
    return bad


def register(args: list[str]) -> int:
    """Add written people to the registry: id, Chinese name, English name, three by three. An id or a name already
    taken is refused. The file is locked while it is appended to, so several writers can run this at once."""
    import fcntl
    import re
    if not args or len(args) % 3:
        sys.exit('usage: people.py register per_id 中文名 "English Name" …')
    plain = re.compile(r"[^:#,\[\]{}&*!|>'\"%@`]+")
    with open(REGISTRY, "r+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        text = f.read()
        people = yaml.safe_load(text)["people"]
        ids, zhs, ens = {p["id"] for p in people}, {p["zh"] for p in people}, {p["en"] for p in people}
        add, bad = [], []
        for pid, zh, en in zip(args[0::3], args[1::3], args[2::3]):
            if not re.fullmatch(f"per_[{B32}]{{6}}", pid) or pid in ids:
                bad.append(f"{pid}: id malformed or taken (mint another: pipeline/new_id.py per)")
            elif zh in zhs or en in ens:
                bad.append(f"{pid}: the name {zh} / {en} is already taken: pick another")
            else:
                q = lambda t: t if plain.fullmatch(t) and t.strip() == t else '"' + t.replace('"', '\\"') + '"'  # noqa: E731
                add.append(f"  - {{id: {pid}, zh: {q(zh)}, en: {q(en)}, written: true}}\n")
                ids.add(pid), zhs.add(zh), ens.add(en)
        if add:
            f.seek(0, 2)
            f.write(("" if text.endswith("\n") else "\n") + "".join(add))
    print(f"registered {len(add)}" + ("; refused:\n" + "\n".join(bad) if bad else ""))
    return len(bad)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "register":
        sys.exit(1 if register(sys.argv[2:]) else 0)
    if cmd == "lint":
        sys.exit(1 if lint(sys.argv[2:]) else 0)
    if cmd == "brief":
        print(json.dumps(brief(sys.argv[2]), ensure_ascii=False, indent=1))
        return
    if cmd not in ("freeze", "check"):
        sys.exit(__doc__)
    drawn = drawn_names()
    named = named_people(json.loads(ENTITIES.read_text(encoding="utf-8")))
    people, added = merge(load(), drawn, named)
    if cmd == "check":
        print(f"{added} people not registered" if added else "every person is registered")
        sys.exit(1 if added else 0)
    if added:
        write(people)
    print(f"registry: {len(people)} people, {added} added")


if __name__ == "__main__":
    main()
