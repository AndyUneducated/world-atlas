"""M311, once: every post on a person's card names the body it is held in (`body: <id>`), and a person who is named
only as a former holder gets that post, closed (`until`).

Until M311 a seat (a card naming a person: a minister on a state's card, a commander on a force's) and the person's
own post were tied by a substring test of the seat's title in the post's text, with special cases for judges and
leaders of the opposition, and the line after a person's name was the seat's title. From M311 the tie is the post's
`body` and the line is the person's own post (docs/engineering.md, one source per fact). This script works the bodies
out once, from the built data, and writes them into world/people/cards/*.yaml; from then on they are data, and the
build checks them (atlas/people.py).

The body of a post, in this order: the force, organisation, party or bloc that seats the person under a title the
text holds (the one the text names, the deepest first); the force, organisation, party or bloc the text links; the
state, territory or city that seats them under such a title; the card that seats them as a judge or leader of the
opposition, for a post that says so; the person's state. m311_by_hand.json settles the rest: a body the rules get
wrong, the years of a former holder, and `also`, the other cards one post seats them on (a commander who is by that
post the city's head; a column that has a card as a force and as an organisation).

    .venv/bin/python pipeline/tools/migrations/m311_posts.py          # report
    .venv/bin/python pipeline/tools/migrations/m311_posts.py --write  # edit the card files

It prints nothing from QUIET, a file whose text is never shown: its lines are edited by the same rules, unseen.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CARDS = ROOT / "world" / "people" / "cards"
QUIET = "democratic-people-s-republic-3.yaml"
TOK = re.compile(r"\[\[([a-z]+_[0-9a-z]+|country:[A-Z]+|bloc:[a-z]+|intl:[a-z]+)\]\]")
ORGANS = ("force", "organization", "party", "bloc")
HAND = Path(__file__).with_name("m311_by_hand.json")  # {"<person> <post index>": {body?, also?}, "<person> former": {since, until}}
YEARS = re.compile(r"(?<!\d)((?:1[89]|20)\d\d)(?:\.\d\d)?\s*[–—-]\s*((?:1[89]|20)\d\d)(?:\.\d\d)?(?!\d)")


def chain(ents: dict, b: str) -> set[str]:
    """b and every card it lies under: its parents, its state, and what those lie under."""
    seen, todo = set(), [b]
    while todo:
        i = todo.pop()
        if not i or i in seen:
            continue
        seen.add(i)
        e = ents.get(i) or {}
        todo += [*(e.get("ancestors") or []), e.get("state"), (e.get("force") or {}).get("parent"), e.get("based"), e.get("home"),
                 e.get("seated"), (e.get("company") or {}).get("parent")]
    return seen


def main() -> None:
    write = "--write" in sys.argv
    ents = json.loads((ROOT / "public" / "data" / "entities.json").read_text(encoding="utf-8"))
    hand = json.loads(HAND.read_text(encoding="utf-8")) if HAND.exists() else {}
    name = lambda i: (ents.get(i) or {}).get("names", {}).get("zh", i)  # noqa: E731
    short = lambda i: (ents.get(i) or {}).get("short_names", (ents.get(i) or {}).get("names", {})).get("zh", i)  # noqa: E731
    where = {m.group(1): f.name for f in sorted(CARDS.glob("*.yaml")) for m in re.finditer(r"(?m)^  - id: (per_\w+)", f.read_text(encoding="utf-8"))}
    bodies: dict[str, list[str]] = {}
    also: dict[tuple[str, int], list[str]] = {}
    former: dict[str, str] = {}
    open_: list[tuple[str, str]] = []
    for pid, src in where.items():
        e = ents[pid]
        posts = e["person"].get("posts") or []
        seats = [r for r in e.get("roles") or [] if r["role"] != "former"]
        out = []
        for k, p in enumerate(posts):
            zh = p.get("zh", "")
            plain = TOK.sub(lambda m: short(m.group(1)), zh)
            linked = [i for i in TOK.findall(zh) if (ents.get(i) or {}).get("kind") in ORGANS]
            titled = sorted({r["at"] for r in seats if (t := (r.get("title") or {}).get("zh", "").split("（")[0]) and t in plain},
                            key=lambda a: (name(a) not in plain and short(a) not in plain, -len(chain(ents, a))))
            organs = [a for a in titled if (ents.get(a) or {}).get("kind") in ORGANS]
            said = [r["at"] for r in seats if not (r.get("title") or {}).get("zh") and
                    {"judge": "法官", "opposition": "反对党领袖"}.get(r["role"], "\0") in zh]
            h = hand.get(f"{pid} {k}") or {}
            out.append(h.get("body") or (organs or linked or titled or said or [e.get("state")])[0])
            if h.get("also"):
                also[pid, k] = h["also"]
        bodies[pid] = out
        for r in e.get("roles") or []:
            past = r["role"] == "former"
            if past and not posts:
                title = r.get("title") or {}
                career = e["person"].get("career") or []
                key = title.get("zh", "").split("（")[0]
                spans = [YEARS.search(c.get("when", "")) for c in career if key and key in TOK.sub(lambda m: short(m.group(1)), c.get("zh", ""))]
                spans = [m for m in spans if m] or [m for c in career if (m := YEARS.search(c.get("when", ""))) and "任" in c.get("zh", "")][-1:]
                h = hand.get(f"{pid} former")
                if h or len(spans) == 1:
                    since, until = (h["since"], h["until"]) if h else (spans[0].group(1), spans[0].group(2))
                    former[pid] = (f'      - {{body: {r["at"]}, zh: {json.dumps(title["zh"], ensure_ascii=False)}, en: {json.dumps(title["en"], ensure_ascii=False)}, '
                                   f'since: "{since}", until: "{until}"}}')
                else:
                    open_.append((src, f"{pid} {name(pid)}: former {title.get('zh')} at {name(r['at'])}: {len(spans)} career lines give the years: "
                                       f"{[(c.get('when'), c.get('zh', '')[:26]) for c in career][-4:]}"))
            elif not past and not any(r["at"] in chain(ents, b) or r["at"] in also.get((pid, k), []) for k, b in enumerate(out) if b):
                open_.append((src, f"{pid} {name(pid)}: {r['role']} at {r['at']} {name(r['at'])} ({(r.get('title') or {}).get('zh') or '-'}): "
                                   f"no post in or under it: {[(p['zh'][:24], name(b)) for p, b in zip(posts, out)]}"))
    n = sum(len(v) for v in bodies.values())
    print(f"{n} posts on {sum(1 for v in bodies.values() if v)} cards get a body; {len(former)} former holders get a closed post; {len(open_)} open")
    print("\n".join(t for s, t in open_ if s != QUIET))
    if (q := sum(1 for s, _ in open_ if s == QUIET)):
        print(f"{q} open in {QUIET}")
    if not write:
        return
    if open_:
        sys.exit("nothing written: settle the open ones in m311_by_hand.json first")
    changed = added = 0
    for f in sorted(CARDS.glob("*.yaml")):
        lines, pid, in_posts, k, out = f.read_text(encoding="utf-8").split("\n"), None, False, 0, []
        for line in lines:
            if m := re.match(r"  - id: (per_\w+)", line):
                pid, in_posts = m.group(1), False
            elif re.match(r"    posts:\s*$", line):
                in_posts, k = True, 0
            elif in_posts and (m := re.match(r"(\s+- \{)(?!body:)", line)):
                more = f"also: [{', '.join(also[pid, k])}], " if (pid, k) in also else ""
                line = f"{m.group(1)}body: {bodies[pid][k]}, {more}{line[m.end():]}"
                changed += 1
                k += 1
            elif re.match(r"    \S", line):
                if in_posts and k != len(bodies[pid]):
                    sys.exit(f"{pid}: {k} post lines in the file, {len(bodies[pid])} in the built data")
                in_posts = False
                if line.startswith("    career:") and pid in former:
                    out += ["    posts:", former.pop(pid)]
                    added += 1
            out.append(line)
        f.write_text("\n".join(out), encoding="utf-8")
    print(f"{changed} post lines given a body, {added} closed posts added")


if __name__ == "__main__":
    main()
