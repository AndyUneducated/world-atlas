"""M324, once: ranks raised to fit each state's strength and regime, and what the new checks need written.

The decisions are data, in the files beside this script:

- m324_ranks.yaml   `states` (each armed state's `nation.regime`), `inflation` (the sentence of a state whose ranks are
                    inflated, `nation.military.rank_inflation`), `regular` (which top-level forces a state's regular
                    strength counts) and `active` (the figure that follows), `ladders` (the grade of each rung that
                    stands for a general officer; rungs added, renamed, and retired with the year), `ungraded` (a
                    ladder with no such rung), `promotions` (who holds which rank now, and the entries their career
                    gains, one a step), `rank_en` (a ladder's English names changed: the cards that bear those ranks
                    follow), `strengths` and `apart`, `commands` (the commands whose people are the services',
                    `under_command`), `fields` (a force's own line set: a branch or type corrected, people
                    said to be counted elsewhere), and `branches: derived` (a state's card no longer lists a force's branches:
                    the build writes them)
- m324_text.yaml    `edits`: card text that states a rank or a strength, one replacement inside one record each
                    (`{id, old, new}`, as m317_content.py)

    .venv/bin/python pipeline/tools/migrations/m324_ranks.py          # report
    .venv/bin/python pipeline/tools/migrations/m324_ranks.py --write
    M324_FROM=<folder with HEAD's world/> .venv/bin/python pipeline/tools/migrations/m324_ranks.py --write    # replay from a commit

Every step is made on the record's own text and is done already where the record says what the decision says, so on
converted data the script finds nothing to do. A step that does not find what it expects stops the script before any
file is written. Each file is then loaded both ways: outside the records the decisions name, the data must be what it
was. The script prints file names and counts, never a record's text."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m313_lib import ROOT, WORLD  # noqa: E402
from m317_content import _under, by_id, replace  # noqa: E402

HERE = Path(__file__).resolve().parent
ENTRY = re.compile(r"^( *)- id: ['\"]?([a-z]+[_:][0-9A-Za-z]+)['\"]?[ \t]*(#.*)?$", re.M)
PLAIN = re.compile(r"^[^\s\"'{}\[\],:#&*!|>%@`-][^\"'{}\[\],:#]*$")


def records(text: str) -> dict[str, tuple[int, int]]:
    """id → the span of each block record of a file (as m317_content.records, and the ids of the registered
    countries, which have a colon): from its `- id:` line to the next line indented no deeper than its dash."""
    out = {}
    for m in ENTRY.finditer(text):
        depth = len(m.group(1))
        end = len(text)
        for n in re.finditer(r"^( *)\S", text[m.end():], re.M):
            if len(n.group(1)) <= depth:
                end = m.end() + n.start()
                break
        out.setdefault(m.group(2), (m.start(), end))
    return out


def scalar(s: str, quoted: bool = False) -> str:
    """A string as a YAML flow scalar: plain where the files write such a word plain, else in double quotes."""
    return s if not quoted and PLAIN.match(s) and s.strip() == s else json.dumps(s, ensure_ascii=False)


def stop(msg: str):
    sys.exit(f"{msg}; nothing written")


class Files:
    def __init__(self):
        # M324_FROM: a folder holding world/ as another commit has it (`git archive HEAD world | tar -x -C <folder>`): the
        # decisions are then replayed on that commit's text and the result written into this tree, so that a changed
        # decision file is applied from the start without the tree ever standing at the old commit's text
        src = Path(os.environ["M324_FROM"]) / "world" if os.environ.get("M324_FROM") else WORLD
        self.old = {WORLD / p.relative_to(src): p.read_text(encoding="utf-8") for p in sorted(src.rglob("*.yaml"))}
        self.new = dict(self.old)
        self.where: dict[str, list[Path]] = {}
        for p, text in self.old.items():
            for i in records(text):
                self.where.setdefault(i, []).append(p)
        self.counts: dict[Path, int] = {}
        self.touched: dict[Path, set[str]] = {}

    def record(self, rid: str, what: str, key: str | None = None, file: str | None = None) -> tuple[Path, int, int, str]:
        """(file, start, end, indent of the record's keys) of the one record with this id; `key`: of the one that
        has this key (a state's id also heads its rows in the registries: its record is the one with its `nation`);
        `file`: of the one in this file."""
        files = self.where.get(rid, [])
        if key is not None:
            files = [p for p in files if re.search(rf"^ +{key}:", self.new[p][slice(*records(self.new[p])[rid])], re.M)]
        if file is not None:
            files = [p for p in files if p == WORLD / file]
        if len(files) != 1:
            stop(f"{what}: {len(files)} files hold a record with the id {rid}")
        a, b = records(self.new[files[0]])[rid]
        dash = re.match(r" *", self.new[files[0]][a:]).group(0)
        return files[0], a, b, dash + "  "

    def put(self, path: Path, a: int, b: int, body: str, rid: str | None, n: int = 1) -> None:
        if self.new[path][a:b] == body:
            return
        self.new[path] = self.new[path][:a] + body + self.new[path][b:]
        self.counts[path] = self.counts.get(path, 0) + n
        if rid:
            self.touched.setdefault(path, set()).add(rid)

    def edit(self, rid: str, what: str, fn, key: str | None = None) -> None:
        """Apply fn(body, indent) → (body, edits made) to a record."""
        path, a, b, ind = self.record(rid, what, key)
        body, n = fn(self.new[path][a:b], ind)
        if n:
            self.put(path, a, b, body, rid, n)


def own_line(body: str, ind: str, key: str, what: str) -> re.Match:
    """The record's own line `key: …` (at the indent of its keys; the first)."""
    m = re.search(rf"^{ind}{key}:[^\n]*$", body, re.M)
    if not m:
        stop(f"{what}: the record has no `{key}:` line of its own")
    return m


def nation_line(body: str, key: str, value: str, what: str, inside: bool) -> tuple[str, int]:
    """A state's record states `key: value` in its nation block: before `military:` (a key of `nation`), or, `inside`,
    as the first key of `military:`."""
    m = re.search(r"^( +)military:[ \t]*\n", body, re.M)
    if not m:
        stop(f"{what}: its record has no `military:` block")
    ind = m.group(1) + ("  " if inside else "")
    said = re.search(rf"^{ind}{key}: (.*?)[ \t]*$", body, re.M)
    if said:
        if said.group(1) != value:
            stop(f"{what}: its {key} is not as decided")
        return body, 0
    at = m.end() if inside else m.start()
    return body[:at] + f"{ind}{key}: {value}\n" + body[at:], 1


def top_line(body: str, ind: str, key: str, value: str, after: str, what: str) -> tuple[str, int]:
    """A record states `key: value` on a line of its own, after its `after:` line."""
    said = re.search(rf"^{ind}{key}: (.*?)[ \t]*$", body, re.M)
    if said:
        if said.group(1) != value:
            stop(f"{what}: its {key} is {said.group(1)}, decided {value}")
        return body, 0
    m = own_line(body, ind, after, what)
    return body[:m.end()] + f"\n{ind}{key}: {value}" + body[m.end():], 1


RUNG = re.compile(r"^( *)- (\{.*\})[ \t]*$")


def ladder(body: str, ind: str, d: dict, why: str | None, what: str) -> tuple[str, int]:
    """Rewrite a force's `ranks:` block as the decision says (a rung a reform took off stays, with `until`); `why`
    adds `ranks_ungraded` before it."""
    m = re.search(rf"^{ind}ranks:[ \t]*\n((?:{ind}  - \{{.*\}}[ \t]*\n)+)", body, re.M)
    if not m:
        stop(f"{what}: no `ranks:` block of one rung a line")
    lines = m.group(1).splitlines()
    rungs = [(RUNG.match(x).group(2), yaml.safe_load(RUNG.match(x).group(2))) for x in lines]
    names = [r["zh"] for _, r in rungs]
    grades, en, retire, adds = d.get("grades") or {}, d.get("en") or {}, d.get("retire") or {}, d.get("add") or []
    added = [a["zh"] for a in adds]
    for z in [*grades, *en, *retire]:
        if z not in names and z not in added:
            stop(f"{what}: the ladder has no rung {z}")
    out: list[tuple[str, dict]] = []
    for text, r in rungs:
        new = dict(r)
        if r["zh"] in en:
            new["en"] = en[r["zh"]]
        if r["zh"] in grades:
            new["grade"] = grades[r["zh"]]
        if r["zh"] in retire:
            new["until"] = retire[r["zh"]]
        out.append((text if new == r else None, new))
    for a in adds:
        if a["zh"] in names:
            continue
        new = {k: a[k] for k in ("zh", "en", "grade", "personal", "uniform") if k in a}
        at = next((i + 1 for i, (_, r) in enumerate(out) if r["zh"] == a.get("after")), len(out))
        if "after" in a and at == len(out) and (not out or out[-1][1]["zh"] != a["after"]):
            stop(f"{what}: no rung {a['after']} to add {a['zh']} after")
        out.insert(at, (None, new))
    quoted = lines[0].count('"') >= 2  # the block's own style: every text in quotes, or plain where it can be

    def write(text: str | None, r: dict) -> str:
        if text is not None:
            return text
        parts = [f"zh: {scalar(r['zh'], quoted)}", f"en: {scalar(r['en'], quoted)}"] + ([f"grade: {r['grade']}"] if "grade" in r else [])
        parts += ["personal: true"] if r.get("personal") else []
        parts += [f"until: {r['until']}"] if "until" in r else []
        if "uniform" in r:
            parts.append("uniform: {" + ", ".join(f"{k}: {scalar(r['uniform'][k], True)}" for k in ("zh", "en", "prompt")) + "}")
        return "{" + ", ".join(parts) + "}"
    block = "".join(f"{ind}  - {write(t, r)}\n" for t, r in out)
    head = f"{ind}ranks:\n"
    n = int(block != m.group(1))
    start = m.start()
    if why is not None:
        said = re.search(rf"^{ind}ranks_ungraded: (\S+)[ \t]*\n", body, re.M)
        if said and said.group(1) != why:
            stop(f"{what}: ranks_ungraded is {said.group(1)}, decided {why}")
        if not said:
            head, n = f"{ind}ranks_ungraded: {why}\n" + head, n + 1
    return body[:start] + head + block + body[m.end():], n


def promote(body: str, ind: str, rank: dict, entries: list[dict], was: dict | None, what: str) -> tuple[str, int]:
    """The card's rank becomes `rank`; each of `entries` (when, zh, en) joins its career where its year falls."""
    n = 0
    body, k = promote_one(body, ind, rank, None, was, what)
    n += k
    for entry in entries:
        body, k = promote_one(body, ind, rank, entry, None, what)
        n += k
    return body, n


def promote_one(body: str, ind: str, rank: dict, entry: dict | None, was: dict | None, what: str) -> tuple[str, int]:
    m = own_line(body, ind, "rank", what)
    line = f"{ind}rank: {{zh: {scalar(rank['zh'], True)}, en: {scalar(rank['en'], True)}}}"
    n = 0
    if m.group(0).rstrip() != line:
        now = yaml.safe_load(m.group(0).strip())["rank"]
        if was is not None and now != was and now != rank:
            stop(f"{what}: the card's rank is neither the one the decision was taken on nor the one decided")
        body, n = body[:m.start()] + line + body[m.end():], 1
    if entry is None:
        return body, n
    new = f"{ind}  - {{when: {scalar(str(entry['when']), True)}, zh: {scalar(entry['zh'], True)}, en: {scalar(entry['en'], True)}}}\n"
    c = re.search(rf"^{ind}career:[ \t]*\n((?:{ind}  - \{{.*\}}[ \t]*\n)+)", body, re.M)
    if not c:
        stop(f"{what}: no `career:` block of one entry a line")
    if new in c.group(1):
        return body, n
    year = int(str(entry["when"])[:4])
    at = c.start(1)
    for row in re.finditer(r"^.*\n", c.group(1), re.M):
        start = yaml.safe_load(RUNG.match(row.group(0).rstrip("\n")).group(2))["when"]
        if int(str(start)[:4]) > year:
            break
        at = c.start(1) + row.end()
    return body[:at] + new + body[at:], n + 1


def number(body: str, ind: str, key: str, value: int, was: int | None, what: str) -> tuple[str, int]:
    m = own_line(body, ind, key, what)
    now = yaml.safe_load(m.group(0).strip())[key]
    if now == value:
        return body, 0
    if was is not None and now != was:
        stop(f"{what}: {key} is {now}, neither {was} (what the decision was taken on) nor {value}")
    return body[:m.start()] + f"{ind}{key}: {value}" + body[m.end():], 1


def main() -> None:
    write = "--write" in sys.argv
    d = yaml.safe_load((HERE / "m324_ranks.yaml").read_text(encoding="utf-8"))
    text = yaml.safe_load((HERE / "m324_text.yaml").read_text(encoding="utf-8"))
    f = Files()
    for sid, family in d["states"].items():
        f.edit(sid, f"states {sid}", lambda b, i, v=family, s=sid: nation_line(b, "regime", v, f"states {s}", False), key="nation")
    for sid, said in (d.get("inflation") or {}).items():
        line = "{zh: " + scalar(said["zh"], True) + ", en: " + scalar(said["en"], True) + "}"
        f.edit(sid, f"inflation {sid}", lambda b, i, v=line, s=sid: nation_line(b, "rank_inflation", v, f"inflation {s}", True), key="nation")
    for sid, row in (d.get("active") or {}).items():
        def active(body: str, ind: str, row=row, sid=sid) -> tuple[str, int]:
            m = re.search(r"^( +)military:[ \t]*\n(?:\1  \S[^\n]*\n)*?\1  active: (\d+)[ \t]*\n", body, re.M)
            if not m or int(m.group(2)) not in (row["from"], row["to"]):
                stop(f"active {sid}: nation.military.active is neither {row['from']} nor {row['to']}")
            if int(m.group(2)) == row["to"]:
                return body, 0
            return body[:m.start(2)] + str(row["to"]) + body[m.end(2):], 1
        f.edit(sid, f"active {sid}", active, key="nation")
    for fid, row in (d.get("fields") or {}).items():  # a force's own line: a branch or a type corrected, people said to be counted elsewhere
        for key, value in row.items():
            def field(body: str, ind: str, key=key, value=str(value), fid=fid) -> tuple[str, int]:
                said = re.search(rf"^{ind}{key}: (.*?)[ \t]*(?:#.*)?$", body, re.M)
                if said and said.group(1) == value:
                    return body, 0
                if said:
                    return body[:said.start(1)] + value + body[said.end(1):], 1
                return top_line(body, ind, key, value, "strength" if key == "strength_apart" else "type", f"fields {fid}")
            f.edit(fid, f"fields {fid}", field)
    for fid, value in (d.get("regular") or {}).items():
        f.edit(fid, f"regular {fid}", lambda b, i, v=value, x=fid: top_line(b, i, "regular", "true" if v else "false", "state", f"regular {x}"))
    ungraded = d.get("ungraded") or {}
    for fid in sorted({*d["ladders"], *ungraded}):
        f.edit(fid, f"ladders {fid}", lambda b, i, x=fid: ladder(b, i, d["ladders"].get(x) or {}, ungraded.get(x), f"ladders {x}"))
    for p in d["promotions"]:
        f.edit(p["id"], f"promotions {p['id']}", lambda b, i, p=p: promote(b, i, p["rank"], p["steps"], p.get("was"), f"promotions {p['id']}"))
    # a ladder's English names changed: every card of the state that bears exactly that rank follows (none is promoted)
    promoted = {p["id"] for p in d["promotions"]}
    for sid, names in (d.get("rank_en") or {}).items():
        for path, textnow in list(f.new.items()):
            if path.parent.name != "cards":
                continue
            for rid, (a, b) in records(textnow).items():
                body = textnow[a:b]
                m = re.search(r"^( +)state: (\S+)", body, re.M)
                if not m or m.group(2) != sid or rid in promoted:
                    continue
                r = re.search(rf"^{m.group(1)}rank: (\{{.*\}})[ \t]*$", body, re.M)
                if not r:
                    continue
                now = yaml.safe_load(r.group(1))
                if now["zh"] in names and now["en"] != names[now["zh"]]:
                    f.edit(rid, f"rank_en {rid}", lambda bd, i, z=now["zh"], e=names[now["zh"]], rid=rid: promote(bd, i, {"zh": z, "en": e}, [], None, f"rank_en {rid}"))
    for fid, row in (d.get("strengths") or {}).items():
        f.edit(fid, f"strengths {fid}", lambda b, i, r=row, x=fid: number(b, i, "strength", r["to"], r["from"], f"strengths {x}"))
    for fid in d.get("commands") or []:
        def command(body: str, ind: str, fid=fid) -> tuple[str, int]:
            m = own_line(body, ind, "strength_apart", f"commands {fid}")
            if "as: under_command" in m.group(0):
                return body, 0
            if m.group(0).count("as: double_counted") != 1:
                stop(f"commands {fid}: its strength_apart is neither double_counted nor under_command")
            return body[:m.start()] + m.group(0).replace("as: double_counted", "as: under_command") + body[m.end():], 1
        f.edit(fid, f"commands {fid}", command)
    for fid, row in (d.get("apart") or {}).items():  # a count that follows its force's strength
        def count(body: str, ind: str, fid=fid, row=row) -> tuple[str, int]:
            m = own_line(body, ind, "strength_apart", f"apart {fid}")
            if f"count: {row['to']}," in m.group(0):
                return body, 0
            if f"count: {row['from']}," not in m.group(0):
                stop(f"apart {fid}: strength_apart.count is neither {row['from']} nor {row['to']}")
            return body[:m.start()] + m.group(0).replace(f"count: {row['from']},", f"count: {row['to']},") + body[m.end():], 1
        f.edit(fid, f"apart {fid}", count)
    if d.get("branches") == "derived":
        # the branches a state's card listed under each of its forces: the build now writes them from the force cards
        line = re.compile(r"^( +)(- )?names: \{[^\n]*\}[ \t]*\n\1(?(2)  )branches: \[[a-z_\", ]+\][ \t]*\n", re.M)
        for path, textnow in list(f.new.items()):
            if "branches: [" not in textnow or path.parent.name == "military":
                continue
            new, k = line.subn(lambda m: m.group(0).split("\n")[0] + "\n", textnow)
            if k:
                f.new[path] = new
                f.counts[path] = f.counts.get(path, 0) + k
                f.touched.setdefault(path, set()).update(i for i, (a, b) in records(textnow).items() if "branches: [" in textnow[a:b])
    for n, e in enumerate(text["edits"]):
        what = f"edit {n} ({e.get('id') or e.get('file')})"
        if "id" in e:
            # an id that heads rows of several files (a state's, in the registries): the record that holds the text
            held = [p.relative_to(WORLD).as_posix() for p in f.where.get(e["id"], [])
                    if any(t in f.new[p][slice(*records(f.new[p])[e["id"]])] for t in (e["old"], e["new"]) if t)]
            path, a, b, _ = f.record(e["id"], what, file=e.get("file") or (held[0] if len(held) == 1 else None))
            body, k = replace(f.new[path][a:b], e["old"], e["new"], what)
            if k:
                f.put(path, a, b, body, e["id"], k)
        else:
            path = WORLD / e["file"]
            body, k = replace(f.new[path], e["old"], e["new"], what)
            if k:
                f.put(path, 0, len(f.new[path]), body, None, k)
                f.touched.setdefault(path, set())
    total = 0
    for path, k in sorted(f.counts.items()):
        if not k:
            continue
        before, after = by_id(yaml.safe_load(f.old[path])), by_id(yaml.safe_load(f.new[path]))
        named = f.touched.get(path, set())
        if set(before) != set(after) or any(before[i] != after[i] for i in before if not _under(i, named, before, after)):
            stop(f"{path.relative_to(ROOT)}: a record the decisions do not name would change")
        print(f"{path.relative_to(ROOT)}: {k}")
        total += k
    if write:
        for path, k in f.counts.items():
            if k and (not path.exists() or path.read_text(encoding="utf-8") != f.new[path]):
                path.write_text(f.new[path], encoding="utf-8")
    print(f"{total} {'edits made' if write else 'edits to make (run with --write)'}")


if __name__ == "__main__":
    main()
