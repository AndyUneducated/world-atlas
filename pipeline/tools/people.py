"""The person registry, world/people/registry.yaml (M203): every officeholder's permanent id and frozen name.

    python pipeline/tools/people.py freeze   # register everyone the last build drew or named who is not registered yet
    python pipeline/tools/people.py check    # list who is not registered, without writing
    python pipeline/tools/people.py brief <state id>   # a state's people in card scope, places, parties (JSON), for card writers
    python pipeline/tools/people.py lint <cards.yaml …>  # check card files without building
                                             # (which file a new card goes into: python pipeline/new_card.py person <state id>)
    python pipeline/tools/people.py register per_xxxxxx 中文名 "English Name" [per_… 中文名 "English Name" …]
                                             # register written people (ids from `pipeline/new_id.py per N`)

Careers (M318; docs/people-research.md 第六节, pipeline/atlas/careers.py):

    python pipeline/tools/people.py careers <cards.yaml …> [--quota <quota.json>] [--base <commit>]
                                             # the self-check of whoever writes careers in these files: the card's shape,
                                             # every rule of a typed career, with --quota the mix, and with --base that
                                             # nothing but `career` has changed since that commit. Builds and writes
                                             # nothing; prints ids and rules, never a card's text; ends `N problems`
    python pipeline/tools/people.py careers --unchanged-outside-career <commit> [--only-these] <cards.yaml …>
                                             # that last check alone, for whoever takes a writer's work in; with
                                             # --only-these, also that no other file of the repository has changed
    python pipeline/tools/people.py quota <state id> <out dir> [--written <lane>,<lane>] <lane>=<cards.yaml>[,<cards.yaml>…] …
                                             # every writer's counts for one state, shared out together so that
                                             # lanes that pass leave the state in its band: <out dir>/<lane>.json.
                                             # A long file is taken in passes: <lane>=<cards.yaml>#1-45 is its first
                                             # 45 cards in file order (one lane a pass; passes of a file never run at once)
    python pipeline/tools/people.py bands <state id> [--diff]
                                             # every band the state is held to (the shares and lengths of its careers, its
                                             # general officers) with its count, its bounds and the room left in people;
                                             # the ages no life allows (atlas/ages.py). With --diff: what the edits not yet
                                             # committed to the state's card files move, and the portraits they make stale.
                                             # Run it before handing back work on a state's careers (M327).
    python pipeline/tools/people.py pack <cards.yaml …> [--quota <quota.json>]   # what a writer of those files (of that pass) reads (JSON)
    python pipeline/tools/people.py brief-careers <state id> <cards.yaml …> --quota <quota.json> --base <commit>
                                             # the writer's brief (pipeline/tools/briefs/careers.md) filled in for them

A drawn person (a minister, a judge, a mayor …) is registered under the draw keys that give that name, and from then on
the build takes the name from here instead of drawing it, so that nothing added later renames anyone. A person written
in the data (a party leader, a head of state, a named officeholder) is registered by name (written: true). freeze runs
`build.py --text` to collect the drawn names; it never changes a registered person's id or name."""
from __future__ import annotations

import json
import os
import re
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
        # the build may refuse the cards for the very name this tool is asked to register: what counts is that it drew the names
        built = subprocess.run([sys.executable, str(ROOT / "pipeline" / "build.py"), "--text"],
                               env={**os.environ, "ATLAS_DUMP_NAMES": str(dump)}, stdout=subprocess.DEVNULL)
        if not dump.exists():
            sys.exit(f"the build stopped before it drew the names (exit {built.returncode}): mend that first")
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
           # M318: a career is a list of records, so a new card is written typed, in the shape the build checks
           "career": "One line per entry, in order of time, keys in this order: {when, kind, step, line, tier, abroad, body, rank, zh, en}. kind on every "
                     "entry (born first, at the birth month; study, early, post, side, idle, sick, care, sabbatical, detained, exile, retired; the dated "
                     "turns defeated, removed, resigned, event; died last). On a post: line (its line of work), tier (centre | local, in the forces, "
                     "security, government and justice, unless served abroad), step on every post after the first (up, leap, level, aside, down), rank "
                     "where one is reached (the ladder's exact zh), body where the unit has a card (always on the entry that answers a row of posts: "
                     "same body, when = <since>–今). abroad: the host state, bloc or body, on anything served outside the state. A war is named by its "
                     "link ([[cfl_…]]). No two years in a row uncovered after the first job. Check with `python pipeline/tools/people.py careers <file>`; "
                     "the mix the state's careers are held to is `career_bands` below (percent, by population). See docs/people-research.md 第六节.",
           "career_bands": None,
           "people": [], "places": [], "parties": [], "organisations": [], "orders": []}
    from atlas import careers as C
    from atlas.world import World
    out["career_bands"] = C.bands(World(), state)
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
    from atlas import careers as C
    # M318: a card written now says what each entry of its career is, and passes the rules of a career. A career the
    # commit before already had untyped is counted debt (career_untyped), as the build takes it: not a finding here
    show = lambda rel: (r.stdout if (r := subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT, capture_output=True, text=True)).returncode == 0 else None)  # noqa: E731
    counted = C.untyped(show) or set()
    for c in cards:
        if not C.typed(c) and c.get("id") not in counted:
            print(f"{c.get('id')}: its career has an entry without a kind: a new card's career is typed (docs/people-research.md 第六节)"); bad += 1
    for m in C.career_errors(these_world(world, cards), ents, mine):
        print(m); bad += 1
    print(f"{len(cards)} cards, {bad} problems")
    return bad


def these_world(world, cards: list[dict]):
    """The world with these cards in place of the ones on file with the same ids (a copy: the world is not changed)."""
    import copy
    mine = {c.get("id") for c in cards}
    w = copy.copy(world)
    w.person_cards = cards + [c for c in world.person_cards if c.get("id") not in mine]
    return w


def _files(paths: list[str]) -> list[Path]:
    """The person card files named, which are files of world/people/cards."""
    from atlas import filing
    folder = (ROOT / "world" / filing.FOLDERS["person"].path).resolve()
    out = [Path(p).resolve() for p in paths]
    if bad := [str(p) for p in out if p.parent != folder or not p.is_file()]:
        sys.exit(f"not a file of world/{filing.FOLDERS['person'].path}/: {', '.join(bad)}")
    return out


def _load_world():
    from atlas.world import World
    try:
        return World()
    except Exception as err:  # noqa: BLE001  a file that does not parse is the writer's first problem
        sys.exit(f"the sources do not load: {type(err).__name__}: {str(err)[:300]}\n"
                 "If the file named is yours, mend it. If it is another writer's, it is in the middle of an edit: wait a minute and run again.\n1 problems")


def _not_private(world, paths: list[Path]) -> None:
    """Stop on a file all of whose people are on the list of people the tools leave out (private_ids.py): it is
    nobody's to check, pack or write. By the list, not by a name."""
    import private_ids
    from atlas import filing
    private = private_ids.read()
    key = filing.FOLDERS["person"].key
    for p in paths:
        ids = {c.get("id") for c in world.filed["person"][p].get(key) or []}
        if ids and ids <= private:
            sys.exit("one of the files named holds only people the tools leave out: it is nobody's to check, pack or write\n1 problems")


def _show(commit: str):
    """path from the repository's root → that file's text in a commit, None where it has none."""
    return lambda rel: (r.stdout if (r := subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=ROOT, capture_output=True, text=True)).returncode == 0 else None)


def unchanged_outside_career(commit: str, paths: list[Path], only_these: bool = False) -> list[str]:
    """The findings of atlas.careers.outside_career_errors for these files against a commit; with `only_these`, also
    every other path of the repository that differs from that commit (tracked or new; what git ignores is not seen)."""
    from atlas import careers as C
    if subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}"], cwd=ROOT, capture_output=True).returncode:
        sys.exit(f"{commit} is no commit of this repository\n1 problems")
    show, found = _show(commit), []
    for p in paths:
        rel = p.relative_to(ROOT).as_posix()
        found += C.outside_career_errors(rel, show(rel), p.read_text(encoding="utf-8"))
    if only_these:
        mine = {p.relative_to(ROOT).as_posix() for p in paths}
        git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\0")  # noqa: E731
        other = sorted({x for x in [*git("diff", "--name-only", "-z", commit), *git("ls-files", "--others", "--exclude-standard", "-z")] if x} - mine)
        found += [f"{rel}: changed since {commit[:10]} and is none of the files named" for rel in other]
    return found


def careers_check(args: list[str]) -> int:
    """The self-check of a writer of careers (M318): the cards of these files against their shape, the rules every
    card is held to, every rule of a typed career, and with --quota the mix the files must hit. Reads the last build
    for what the cards do not say themselves (which card is of which kind, who is seated where); builds and writes
    nothing. Prints ids and rules, never a card's text."""
    from atlas import careers as C
    from atlas import filing, ranks, schema
    from atlas import orders as O
    from atlas import people as P
    def option(name: str, what: str) -> str | None:
        nonlocal args
        if name not in args:
            return None
        at = args.index(name)
        if at + 1 >= len(args):
            sys.exit(f"{name} takes {what}")
        value, args = args[at + 1], args[:at] + args[at + 2:]
        return value

    only_these = "--only-these" in args
    args = [a for a in args if a != "--only-these"]
    alone = option("--unchanged-outside-career", "a commit")
    base = option("--base", "a commit: the one the files were before the writer began")
    quota_file = Path(q) if (q := option("--quota", "the file `people.py quota` wrote")) else None
    if not args:
        sys.exit("usage: people.py careers <cards.yaml …> [--quota <quota.json>] [--base <commit>]\n"
                 "       people.py careers --unchanged-outside-career <commit> [--only-these] <cards.yaml …>")
    paths = _files(args)
    world = _load_world()
    _not_private(world, paths)
    if alone is not None:
        found = unchanged_outside_career(alone, paths, only_these)
        for m in found:
            print(m)
        print(f"{len(paths)} files, {len(found)} problems")
        return len(found)
    ents = json.loads(ENTITIES.read_text(encoding="utf-8"))
    reg = {p["id"]: p for p in load()}
    P.REGISTERED.update(reg)
    P.REGISTERED.update(C.conflicts(world))
    key = filing.FOLDERS["person"].key
    cards = [c for p in paths for c in world.filed["person"][p].get(key) or []]
    if quota_file is not None and (only := set(json.loads(quota_file.read_text(encoding="utf-8")).get("ids") or [])):
        cards = [c for c in cards if c.get("id") in only] or cards  # a pass of a long file: its people; the rest of the file is another pass's
    mine = {c.get("id") for c in cards}
    roles = P.roles(ents)
    found: list[str] = []
    for c in cards:
        pid = c.get("id")
        if pid not in reg:
            found.append(f"{pid}: not in the registry")
            continue
        found += schema.source_errors("person", c, pid)
        # the rules every card is held to (dates, ages, links, posts); the person's name is left out of the line
        found += [f"{pid}: {m.split(': ', 1)[1] if ': ' in m else m}" for m in P.card_errors(c, reg[pid], roles.get(reg[pid]["en"], []), ents, world.honours)]
        if not C.typed(c):
            untyped = [i for i, e in enumerate(c.get("career") or []) if not (isinstance(e, dict) and e.get("kind"))]
            found.append(f"{pid}: career[{', '.join(map(str, untyped[:6]))}{' …' if len(untyped) > 6 else ''}] has no kind: the career is not typed")
    found += C.career_errors(world, ents, mine)
    from atlas import ages, agree
    for m in [*O.honour_errors(world, ents), *P.party_errors(world, ents), *ranks.career_errors(world), *C.award_errors(world), *C.founding_errors(world),
              *C.join_errors(world), *ages.errors(world, set(mine)), *agree.name_errors(world), *agree.year_errors(world)]:
        if m.split(" ")[0].rstrip(":") in mine:
            found.append(m)
    found += [m for m in C.seat_errors(world, ents) if any(pid in m for pid in mine)]  # a seat's line names the body first, then the two people
    if base is not None:
        found += unchanged_outside_career(base, paths)
    if quota_file is not None:
        q = json.loads(quota_file.read_text(encoding="utf-8"))
        if sorted(q.get("files") or []) != sorted(p.name for p in paths):
            found.append(f"quota: {quota_file.name} is the quota of {', '.join(q.get('files') or [])}; the files checked are {', '.join(p.name for p in paths)}")
        else:
            lane = [c for c in cards if c.get("id") in set(q["ids"])]
            found += C.quota_errors(world, ents, lane, q)
            for m, per in q["measures"].items():  # the counts as they stand, for the writer's report
                for pop, want in per.items():
                    k, n = C.counted(world, ents, [c for c in lane if C.typed(c)], m, pop)
                    short = "; short: no fault, say so in the report and invent nothing" if k < want["from"] else ""
                    print(f"  {m}{'' if pop == 'all' else ' ' + pop}: {k} of {n} (the state's share: {want['from']}–{want['to']}{short})")
    for m in found:
        print(m)
    print(f"{len(cards)} people, {len(found)} problems")
    return len(found)


def quota(args: list[str]) -> int:
    """Every writer's quota for one state, written to <out dir>/<lane>.json (atlas.careers.quotas); prints one line a
    lane and measure."""
    from atlas import careers as C
    settled = frozenset()
    if "--written" in args:  # the lanes of the state that are already written: their counts stand, the others share what is left
        at = args.index("--written")
        settled, args = frozenset(args[at + 1].split(",")), args[:at] + args[at + 2:]
    if len(args) < 3 or any("=" not in a for a in args[2:]):
        sys.exit("usage: people.py quota <state id> <out dir> <lane>=<cards.yaml>[,<cards.yaml>…] …   (all the lanes of the state in one call)")
    from atlas import filing
    state, out_dir = args[0], Path(args[1])
    world = _load_world()
    key, lanes = filing.FOLDERS["person"].key, {}
    for a in args[2:]:
        lane, ids = a.split("=", 1)[0], []
        if lane in lanes:
            sys.exit(f"{lane} is named twice: a lane is given once, its files joined by commas")
        for part in a.split("=", 1)[1].split(","):
            name, _, span = part.partition("#")
            (path,) = _files([name])
            _not_private(world, [path])
            cards = [c.get("id") for c in world.filed["person"][path].get(key) or []]
            if span:
                m = re.fullmatch(r"(\d+)-(\d+)", span)
                if not m or not 1 <= int(m[1]) <= int(m[2]) <= len(cards):
                    sys.exit(f"{part}: a pass is <file>#<first>-<last>, cards counted from 1 in file order ({path.name} has {len(cards)})")
                cards = cards[int(m[1]) - 1:int(m[2])]
            ids += cards
        lanes[lane] = ids
    ents = json.loads(ENTITIES.read_text(encoding="utf-8"))
    try:
        quotas = C.quotas(world, ents, state, lanes, settled)
    except ValueError as err:
        sys.exit(str(err))
    out_dir.mkdir(parents=True, exist_ok=True)
    left = sum(1 for c in world.person_cards if c.get("state") == state) - sum(len(ids) for ids in lanes.values())
    if left:
        print(f"note: {left} people of {state} are in no lane: the state's band is shared out over the lanes named, as if they were the state")
    for lane, q in quotas.items():
        (out_dir / f"{lane}.json").write_text(json.dumps(q, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{lane} ({q['people']} people): " + "; ".join(
            f"{m}{'' if pop == 'all' else ' ' + pop} {w['from'] if w['from'] == w['to'] else str(w['from']) + '–' + str(w['to'])}/{w['of']}"
            for m, per in q["measures"].items() for pop, w in per.items()))
    first = next(iter(quotas.values()))
    print("state: " + "; ".join(f"{m}{'' if pop == 'all' else ' ' + pop} {w['state']['from']}–{w['state']['to']}/{w['state']['of']}" for m, per in first["measures"].items() for pop, w in per.items()))
    return 0


def pack(args: list[str]) -> dict:
    """What a writer of careers reads for these files (M318): per person the fixed facts, the present career, their
    notes and what other cards say of them; and of their state its places, forces, parties, organisations, orders,
    rank ladders and wars, with the hosts an `abroad` may name. The people on the private list (private_ids.py) are
    left out, as subjects and as what others say."""
    import re
    import private_ids
    from atlas import careers as C
    from atlas import filing, schema, traits
    private = private_ids.read()
    only = None
    if "--quota" in args:  # a pass of a long file: the people of that quota
        at = args.index("--quota")
        if at + 1 >= len(args):
            sys.exit("--quota takes the file `people.py quota` wrote")
        only, args = set(json.loads(Path(args[at + 1]).read_text(encoding="utf-8")).get("ids") or []), args[:at] + args[at + 2:]
    paths = _files(args)
    world = _load_world()
    _not_private(world, paths)
    ents = json.loads(ENTITIES.read_text(encoding="utf-8"))
    key = filing.FOLDERS["person"].key
    cards = [c for p in paths for c in world.filed["person"][p].get(key) or [] if c.get("id") not in private and (only is None or c.get("id") in only)]
    file_of = {c.get("id"): p.name for p in paths for c in world.filed["person"][p].get(key) or []}
    states = sorted({c.get("state") for c in cards})
    name = lambda i: {"id": i, **{l: ((ents.get(i) or {}).get("names") or {}).get(l) for l in ("zh", "en")}}  # noqa: E731
    founded = C.founded_of(world)
    wars = C.conflicts(world)
    orders = {o.get("id"): o for o in world.orders}
    link = re.compile(r"\[\[(" + schema.ids()["loose"] + r")\]\]")
    said: dict[str, list] = {}
    for q in world.person_cards:
        if q.get("id") in private:
            continue
        for e in q.get("career") or []:
            for other in set(link.findall(str(e.get("zh", "")))):
                if other in file_of and other != q.get("id"):
                    said.setdefault(other, []).append({"by": q.get("id"), "when": e.get("when"), **({"body": e["body"]} if e.get("body") else {}), "zh": e.get("zh")})
        for r in q.get("posts") or []:
            for other in set(link.findall(str(r.get("zh", "")))):
                if other in file_of and other != q.get("id"):
                    said.setdefault(other, []).append({"by": q.get("id"), "post": True, "since": r.get("since"), "body": r.get("body"), "zh": r.get("zh")})
    commands = {}
    for cid, c in wars.items():
        for side in c.get("sides") or []:
            for pid in side.get("commanders") or []:
                commands.setdefault(pid, []).append(cid)
    out = {"states": [], "people": [], "wars": [], "abroad": {}}
    for c in cards:
        pid = c.get("id")
        card = ents.get(pid) or {}
        out["people"].append({
            "id": pid, "file": file_of[pid], **{l: (card.get("names") or {}).get(l) for l in ("zh", "en")}, "age": C.age(c), "population": C.population(ents, pid),
            "fixed": {k: c[k] for k in ("sex", "born", "died", "ethnicity", "religion", "rank", "rank_standing", "posts", "party", "member_of", "faction", "titles", "clergy") if k in c},
            "honours": [{**h, **({"given_for": orders[h["order"]]["conflict"]} if (orders.get(h.get("order")) or {}).get("conflict") else {}),
                         **({"before_work": True} if (orders.get(h.get("order")) or {}).get("before_work") else {})} for h in c.get("honours") or []],
            "notes": c.get("notes"), "career": c.get("career"),
            "said_of_them": {"entries": said.get(pid, []), "commander_in": commands.get(pid, []),
                             "seated_by": [{"at": r["at"], "role": r["role"]} for r in card.get("roles") or []]}})
    level = traits.state_level(world)
    for sid in states:
        under = lambda e: sid in (e.get("ancestors") or []) or e.get("state") == sid  # noqa: E731
        held_to = C.bands(world, sid)
        ladders = [{"force": f.get("id"), "zh": (f.get("names") or {}).get("zh"), **{k: [r.get("zh") for r in f[k]] for k in ("ranks", "enlisted_ranks") if isinstance(f.get(k), list)}}
                   for f in world.forces if f.get("state") == sid and (isinstance(f.get("ranks"), list) or isinstance(f.get("enlisted_ranks"), list))]
        out["states"].append({
            **name(sid), "founded": founded.get(sid), "family": (held_to or {}).get("family"), "conditions": (held_to or {}).get("conditions"), "bands": held_to,
            "places": [{**name(i), "subtype": e.get("subtype"), **({"founded": founded[i]} if i in founded else {})} for i, e in ents.items() if e.get("kind") == "division" and i != sid and sid in (e.get("ancestors") or [])],
            # every place of the state that has a card, of whatever type (ministries, courts, schools, plants, bases …): a
            # `body` may name any of them, and the writer chooses; no list of types is kept here
            "sites": [{**name(i), "subtype": e.get("subtype"), **({"in": e["ancestors"][0]} if e.get("ancestors") else {})} for i, e in ents.items() if e.get("kind") == "place" and under(e)],
            "forces": [{**name(f.get("id")), "founded": f.get("founded"), "parent": f.get("parent")} for f in world.forces if f.get("state") == sid],
            "parties": [{**name(i), "founded": founded.get(i)} for i, e in ents.items() if e.get("kind") == "party" and e.get("state") == sid],
            "organisations": [{**name(i), **({"founded": founded[i]} if i in founded else {})} for i, e in ents.items() if e.get("kind") == "organization" and under(e)],
            "orders": [{**name(o.get("id")), **{k: o[k] for k in ("established", "award_years", "conflict") if k in o}} for o in world.orders if o.get("issuer") == sid],
            "ladders": ladders})
    sides = C.conflict_sides(world)
    for cid, c in wars.items():
        out["wars"].append({**name(cid), "start": c.get("start"), "end": c.get("end"), "a_side": sorted(s for s in states if cid in sides.get(s, set()))})
    own = {x for s in states for x in (s, *world.ancestors(s))} | {x for x in level if any(s in world.ancestors(x) for s in states)}
    out["abroad"] = {"states": [name(i) for i in sorted(level - own)], "blocs": [name(i) for i, e in ents.items() if e.get("kind") == "bloc"],
                     # every organisation that is not of the person's state, of whatever type (companies, media, churches,
                     # unions, international bodies), with its type and its state
                     "organisations_based_outside": [{**name(i), "subtype": e.get("subtype"), "state": e.get("state")} for i, e in ents.items()
                                                     if e.get("kind") == "organization" and e.get("state") not in own]}
    return out


def brief_careers(args: list[str]) -> str:
    """The writer's brief (pipeline/tools/briefs/careers.md) filled in for one state's files and their quota."""
    from atlas import careers as C
    from atlas import schema
    usage = "usage: people.py brief-careers <state id> <cards.yaml …> --quota <quota.json> --base <commit>"
    for name in ("--quota", "--base"):
        if name not in args or args.index(name) + 1 >= len(args):
            sys.exit(usage)
    at = args.index("--quota")
    quota_file, args = args[at + 1], args[:at] + args[at + 2:]
    at = args.index("--base")
    base, args = args[at + 1], args[:at] + args[at + 2:]
    state, paths = args[0], _files(args[1:])
    q = json.loads(Path(quota_file).read_text(encoding="utf-8"))
    world = _load_world()
    _not_private(world, paths)
    held_to = C.bands(world, state)
    if held_to is None or q.get("state") != state:
        sys.exit(f"{state} has no family of regime, or {quota_file} is another state's quota")
    template = (ROOT / "pipeline" / "tools" / "briefs" / "careers.md").read_text(encoding="utf-8")
    body = template.rsplit("<!-- BRIEF -->", 1)[1]
    per_family = lambda table: next((ln.split("|", 2)[2].strip().rstrip("|").strip() for ln in template.split(f"<!-- {table} -->", 1)[1].split("<!--", 1)[0].splitlines()  # noqa: E731
                                     if ln.startswith(f"| {held_to['family']} |")), None)
    flavour, reasons = per_family("FLAVOUR"), per_family("REASONS")
    if flavour is None or reasons is None:
        sys.exit(f"pipeline/tools/briefs/careers.md has no FLAVOUR or REASONS row for the family {held_to['family']}")
    rel = [p.relative_to(ROOT).as_posix() for p in paths]
    lines = "; ".join(f"{sec}: {', '.join(l for l, row in schema.names('career_line').items() if row['sector'] == sec)}" for sec in schema.values("career_sector"))
    rungs = lambda f, k: " < ".join(r["zh"] for r in f[k] if "until" not in r)  # noqa: E731
    ladders = "; ".join(f"{(f.get('names') or {}).get('zh')}: " + " | ".join(([rungs(f, "ranks")] if isinstance(f.get("ranks"), list) else [])
                                                                          + ([f"enlisted: {rungs(f, 'enlisted_ranks')}"] if isinstance(f.get("enlisted_ranks"), list) else []))
                        for f in world.forces if f.get("state") == state and (isinstance(f.get("ranks"), list) or isinstance(f.get("enlisted_ranks"), list)))
    ln = held_to["length"]
    length = (f"under 40: {ln['median']['to_39'][0]}–{ln['median']['to_39'][1]} entries; 40–59: {ln['median']['to_59'][0]}–{ln['median']['to_59'][1]}; 60 and over: "
              f"{ln['median']['from_60'][0]}–{ln['median']['from_60'][1]} (these are the medians your people of each age must land in; nobody under 30 has fewer than "
              f"{ln['least']['to_29']}, under 40 fewer than {ln['least']['to_39']}, under 60 fewer than {ln['least']['to_59']}, older fewer than {ln['least']['from_60']}; nobody more than {ln['most']})")
    mix = []
    for m, per in q["measures"].items():
        for pop, want in per.items():
            who = "" if pop == "all" else f" {pop}"
            rng = str(want["from"]) if want["from"] == want["to"] else f"{want['from']}–{want['to']}"
            if want["band"][1] >= 100:
                rng = f"at least {want['from']}"
            mix.append(f"  {m}{who}: {rng} of {want['of']}" + (f" (of those aged {want['from_age']} or more)" if want.get("from_age") else "")
                       + (f"; {want['forced']} of them already count by their closed rows of `posts`" if want.get("forced") else ""))
    e = world.entities[state]
    from atlas import filing
    key = filing.FOLDERS["person"].key
    in_files = [c.get("id") for p in paths for c in world.filed["person"][p].get(key) or []]
    ids = q.get("ids") or in_files
    whose = ("every person of these files" if set(ids) == set(in_files) else
             f"a pass of a long file: the {len(ids)} people from {ids[0]} to {ids[-1]} in file order, and nobody else. The other people of the file are another "
             f"pass's: do not touch their careers (whoever takes your work in compares them with a copy made before you began)")
    fill = {"WHOSE": whose,"FILES": "\n".join(f"  {r}" for r in rel), "FILES_ARGS": " ".join(rel), "STATE_ZH": e["names"]["zh"], "STATE_EN": e["names"]["en"], "STATE_ID": state,
            "FAMILY": held_to["family"], "CONDITIONS": "".join(f", {c}" for c in held_to["conditions"]), "LINES": lines, "LADDERS": ladders or "none (no force of the state has a ladder)",
            "LENGTH": length, "QUOTA": "\n".join(mix), "QUOTA_FILE": quota_file, "BASE": base, "LANE": str(q.get("lane") or state), "REGIME_NOTE": reasons, "FLAVOUR": flavour, "PEOPLE": str(q["people"])}
    for k, v in fill.items():
        body = body.replace("{" + k + "}", v)
    import re
    if left := re.findall(r"\{[A-Z_]+\}", body):
        sys.exit(f"pipeline/tools/briefs/careers.md: {', '.join(sorted(set(left)))} is not filled")
    return body.strip() + "\n"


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


def band_rows(world, ents: dict, state: str) -> dict[str, tuple[int, int, int, int, str]]:
    """label → (count, of how many, fewest people, most people, a note) for every band a state is held to, by the
    build's own code: the shares and the median lengths of its typed careers (atlas/careers.py share_errors), and its
    general officers (atlas/ranks.py). Fewest and most are in people, with the one person's grace the check gives."""
    import math
    from statistics import median

    from atlas import careers as C
    from atlas import ranks
    rows: dict[str, tuple[int, int, int, int, str]] = {}
    people = [p for p in world.person_cards if C.typed(p) and str(p.get("state")) == state]
    held_to = C.bands(world, state)
    if held_to is not None:
        for m, per in held_to["shares"].items():
            for pop, band in per.items():
                k, n = C.counted(world, ents, people, m, pop)
                lo, hi = max(math.ceil(band[0] * n / 100) - 1, 0), math.floor(band[1] * n / 100) + 1
                note = f"{band[0]}–{band[1]}%" + ("" if C.held(band, n) else "; not held at the state alone (it stands for under three people here): counted with its family's states")
                rows[f"{m}{'' if pop == 'all' else ' [' + pop + ']'}"] = (k, n, lo, hi, note)
        for name, lo, hi in C.MEDIAN_BANDS:
            group = [p for p in people if C._age_band(C.age(p)) == name]
            pair = held_to["length"]["median"][name]
            mid = median(len(p["career"]) for p in group) if group else 0
            rows[f"median entries, aged {C._ages(lo, hi)}"] = (mid, len(group), pair[0], pair[1], "entries, not people" + (
                "" if len(group) >= C.MEDIAN_FROM else f"; not held at the state alone (under {C.MEDIAN_FROM} people): counted with its family's states"))
    regime, active, _ = ranks.stated(world, state)
    band = ranks.band(regime, active) if regime and active is not None else None
    if band is not None:
        n = sum(len(v) for v in ranks.generals(world, state).values())
        rows["general officers"] = (n, active, band["generals"][0], band["generals"][1], f"{band['ratio'][0]}–{band['ratio'][1]} per thousand of {active:,} regulars")
    return rows


def _stale_portraits(world, ents: dict, cards: list[dict]) -> dict[str, list[str]]:
    """id → the inputs of its portrait that are not what its recipe was drawn from, for these cards."""
    from atlas import pictures
    recipes = pictures.read("portraits")[0]
    inputs = pictures.described("portraits", these_only(world, cards), ents)[0]
    return {pid: names for pid in sorted(inputs) if pid in recipes and (names := pictures.changed(recipes[pid]["fields"], inputs[pid]))}


def these_only(world, cards: list[dict]):
    """The world with these person cards and no others (a copy)."""
    import copy
    w = copy.copy(world)
    w.person_cards = cards
    return w


def bands(args: list[str]) -> int:
    """`bands <state id> [--diff]`: see the module's account."""
    import private_ids
    from atlas import ages, filing, traits
    from atlas.world import _TextDates
    diff = "--diff" in args
    args = [a for a in args if a != "--diff"]
    if len(args) != 1:
        sys.exit("usage: people.py bands <state id> [--diff]")
    state = args[0]
    world = _load_world()
    mine = [c for c in world.person_cards if str(c.get("state")) == state]
    if not mine:
        sys.exit(f"{state}: no person's card is of this state (give the state's id, div_…)\n1 problems")
    if {c.get("id") for c in mine} & private_ids.read():
        sys.exit(f"{state}: some of this state's people have private cards, and a count over the state would tell of them: "
                 "its bands are not shown here (the build's own checks hold them)\n1 problems")
    ents = json.loads(ENTITIES.read_text(encoding="utf-8"))
    now = band_rows(world, ents, state)
    print(f"{traits.name(world, state)}: {len(mine)} people. The seat each is filed under is the last build's.")
    problems = 0

    def line(label: str, row: tuple) -> str:
        k, n, lo, hi, note = row
        out = not lo <= k <= hi and "not held" not in note
        room = f"room: {k - lo:g} down, {hi - k:g} up" if not out else f"OUTSIDE by {lo - k if k < lo else k - hi:g}"
        return f"  {label}: {k:g} of {n:,}; held to {lo:g}–{hi:g} ({note}); {room}", out

    for label, row in now.items():
        text, out = line(label, row)
        problems += out
        print(text)
    key = filing.FOLDERS["person"].key
    too_old = ages.errors(world, {c.get("id") for c in mine})
    for m in too_old:
        print("  age:", m)
    problems += len(too_old)
    if diff:
        show, before, paths = _show("HEAD"), [], []
        for path, doc in world.filed["person"].items():
            if any(str(c.get("state")) == state for c in doc.get(key) or []):
                paths.append(path)
        for path in paths:
            text = show(path.relative_to(ROOT).as_posix())
            before += [c for c in ((yaml.load(text, Loader=_TextDates) or {}).get(key) or [] if text else []) if str(c.get("state")) == state]  # noqa: S506
        named = {p.resolve() for p in paths}
        old_world = these_only(world, before + [c for path, doc in world.filed["person"].items() if path.resolve() not in named for c in doc.get(key) or []])
        then = band_rows(old_world, ents, state)
        moved = [(label, then.get(label), row) for label, row in now.items() if then.get(label, (None, None))[:2] != row[:2]]
        print(f"against HEAD ({len(paths)} card files of the state): " + ("no band's count is moved by the edits not yet committed" if not moved else ""))
        for label, was, row in moved:
            print(f"  {label}: {'(no such band)' if was is None else format(was[0], 'g') + ' of ' + format(was[1], ',')} → {row[0]:g} of {row[1]:,}")
        stale_then, stale_now = _stale_portraits(world, ents, before), _stale_portraits(world, ents, mine)
        fresh = {pid: names for pid, names in stale_now.items() if stale_then.get(pid) != names}
        print(f"portraits the edits make stale: {len(fresh) or 'none'}" + (" (draw each again, or accept it: pipeline/tools/pictures.py)" if fresh else ""))
        for pid, names in fresh.items():
            print(f"  {pid}: {', '.join(names)}")
    print(f"{problems} problems")
    return 1 if problems else 0


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "bands":
        import private_ids
        private_ids.filter_output()
        sys.exit(bands(sys.argv[2:]))
    if cmd == "register":
        sys.exit(1 if register(sys.argv[2:]) else 0)
    if cmd == "lint":
        sys.exit(1 if lint(sys.argv[2:]) else 0)
    if cmd == "brief":
        print(json.dumps(brief(sys.argv[2]), ensure_ascii=False, indent=1))
        return
    if cmd == "careers":
        sys.exit(1 if careers_check(sys.argv[2:]) else 0)
    if cmd == "quota":
        sys.exit(quota(sys.argv[2:]))
    if cmd == "pack":
        print(json.dumps(pack(sys.argv[2:]), ensure_ascii=False, indent=1))
        return
    if cmd == "brief-careers":
        print(brief_careers(sys.argv[2:]), end="")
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
