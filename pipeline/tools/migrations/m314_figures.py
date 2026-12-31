"""M314, once: figures and records in card text become tokens the build fills (atlas/figures.py).

Until M314 a route's, a natural feature's or a city's text typed the figures the build measures (全长约 2160 公里),
claimed records in words (世界最长的桥梁) that verify.py and cardcheck.py looked for with regular expressions, and a
force's text typed its strength beside the `strength` field. This script reads the prose that way one last time and
rewrites it:

- a record claimed in words (a scope's words and a record's name, as figures.Speech reads them)
    in the text of the card that holds it  → `records: [{record, scope}]` on the card and `{{record:key@scope}}`
    in another card's text                 → `{{<holder>.record:key@scope}}`, the holder being the card the build
                                             measures as holding it, named in the same sentence (or given by hand)
  The token writes the scope's words too, in the form the text used (@region, @region:name).
- a plain figure that quotes a field of its own card (figures.quotes: the wordings, and what they are sure of)
  → `{{field~step}}`, with the scale, the step and the way of rounding that print the number as it was written
- a line's longest bridge, tunnel or snow shed named in its own text → `{{structures.<kind>.names}}`
- a head-count that is a force's strength (figures.headcounts) → `{{force.strength}}`, `{{mil_….force.strength}}`

Where the number written is not the field's value at its own precision: within figures.NEAR (15%) the field is
taken (the build measured it; the number shown changes), further off the number is left as it is for an author
(world/registry/debt.yaml, figure_in_prose). Both are listed, with every record claim that could not be settled, in
the file --conflicts names (default: m314-figure-conflicts.txt in the system's temporary directory; written when
there is anything to migrate).

The cards of lines, natural features, divisions and places are rewritten from their text in the last commit (git
HEAD; the file itself where there is no repository): the result is a function of that prose and of this script, so
a replay from HEAD gives the same files, and once the result is committed there is nothing left to do (the records a
card declares are kept as they stand). Force records
are edited where they stand. The figures are those of the last build on this machine, except where
m314_figures_by_hand.json gives the Linux build's (the build CI deploys, which the text was written from).

    .venv/bin/python pipeline/tools/migrations/m314_figures.py          # report
    .venv/bin/python pipeline/tools/migrations/m314_figures.py --write
        [--conflicts FILE]

On migrated sources it finds nothing to do.
"""
import copy
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import yaml

import m313_lib as lib

sys.path.insert(0, str(lib.ROOT / "pipeline"))

from atlas import figures  # noqa: E402
from atlas.world import World  # noqa: E402

HAND = json.loads((Path(__file__).parent / "m314_figures_by_hand.json").read_text(encoding="utf-8"))
KINDS = ("route", "natural", "division", "place")
ALL_MODES = ("any", "named", "near", "exact")


def head(rel: str) -> str | None:
    """A file as the last commit has it, or None (no repository, or a file the commit does not have)."""
    try:
        got = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=lib.ROOT, capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return got.stdout.decode("utf-8") if got.returncode == 0 else None


def card_nodes(node):
    """Every mapping of a composed file that is a record with an id."""
    if isinstance(node, yaml.MappingNode):
        for k, v in node.value:
            if k.value == "id" and isinstance(v, yaml.ScalarNode):
                yield v.value, node
        for _, v in node.value:
            yield from card_nodes(v)
    elif isinstance(node, yaml.SequenceNode):
        for v in node.value:
            yield from card_nodes(v)


def node_at(node, path):
    for step in path:
        node = node.value[step] if isinstance(step, int) else next((v for k, v in node.value if k.value == step), None)
        if node is None:
            return None
    return node


def records_in(data) -> dict:
    """Every record with an id in a loaded file."""
    out = {}

    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get("id"), str):
                out[o["id"]] = o
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(data)
    return out


def boxes(card: dict):
    """(path, lang, text) of every zh / en text of a record but its names."""
    def walk(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and k in figures.LANGS:
                    yield (*path, k), k, v
                elif isinstance(v, (dict, list)):
                    yield from walk(v, (*path, k))
        elif isinstance(o, list):
            for n, v in enumerate(o):
                if isinstance(v, (dict, list)):
                    yield from walk(v, (*path, n))
    for k, v in card.items():
        if not str(k).startswith("_") and k not in ("names", "short_names", "structure_names", "records") and isinstance(v, (dict, list)):
            yield from walk(v, (k,))


def get(card: dict, path):
    for step in path:
        card = card[step]
    return card


def put(card: dict, path, value) -> None:
    get(card, path[:-1])[path[-1]] = value


def replace(text: str, edits: list[tuple[int, int, str]]) -> str:
    last = len(text) + 1
    for start, end, new in sorted(set(edits), reverse=True):
        if end > last:
            raise SystemExit(f"two edits overlap in one text: {text[start:end]!r}")
        text, last = text[:start] + new + text[end:], start
    return text


def sentence_of(text: str, at: int, lang: str) -> str:
    cuts = [0, *(m.end() for m in re.finditer(r"[。；\n]" if lang == "zh" else r"[.;](?:\s|$)|\n", text)), len(text)]
    return text[max(c for c in cuts if c <= at):min(c for c in cuts if c > at)]


def token(key: str, scope: str, form: str, holder: str | None = None) -> str:
    return "{{" + (f"{holder}." if holder else "") + f"record:{key}@{scope}" + ("" if form == "word" else f":{form}") + "}}"


class Plan:
    """What the migration means the sources to hold: per record its text boxes (path → string) and, for the cards
    it rewrites whole, its records (a list, or None for none)."""

    def __init__(self):
        self.texts: dict[str, dict[tuple, str]] = {}
        self.records: dict[str, list | None] = {}
        self.log: list[str] = []
        self.count: Counter = Counter()


def names_of(e: dict, lang: str, key: str) -> list[str]:
    """What a sentence may call a record's holder: its names, and for a structure's record the structure's."""
    out = [(e.get(k) or {}).get(lang) for k in ("names", "short_names")]
    if lang == "en" and out[0]:  # "the Hanusiru" for the Hanusiru River, "Tirrujuaq" for Mount Tirrujuaq
        out.append(re.sub(r"^(?:Mount|Lake|Cape|The) | (?:River|Lake|Island|Isle|Peak|Massif|Range|Glacier|Ice Cap|Expressway|Railway)$", "", out[0]))
    fig = figures.RECORDS[key].figure.split(".")
    if fig[0] == "structures":
        out.append((((e.get("structures") or {}).get(fig[1]) or {}).get("names") or {}).get(lang))
    return [n for n in out if n]


def claims(p: Plan, world, standing, eid: str, e: dict, work: dict, speech) -> None:
    """Records claimed in words → tokens, and the card's `records`."""
    declared: dict[tuple[str, str], set] = {}
    edits: dict[tuple, list] = {}
    for path, lang, text in list(boxes(work)):
        for c in speech.claims(text, lang):
            at = ".".join(map(str, path))
            said = text[c.start:c.end]
            if figures.hedged(text, c.start, c.end, lang):
                p.log.append(f"record  hedged {eid} {at}: {said}: not a claim to the record; left as prose")
                continue
            given = HAND["holders"].get(f"{eid} {c.key}@{c.scope}")
            if given is None and standing.against(e, c.key, c.scope) is None:
                holder = None
                declared.setdefault((c.key, c.scope), set()).add(lang)
            else:
                top = standing.holder(c.key, c.scope, standing.regions(e))
                where = sentence_of(text, c.start, lang)
                named = [x for x in top if any(n in where for n in names_of(x, lang, c.key))]
                if given is None and len(named) != 1 and len(top) == 1 and any(n in text for n in names_of(top[0], lang, c.key)):
                    named = top  # the one holder, named elsewhere in this text
                    p.log.append(f"record  LOOSE  {eid} {at}: 「{said}」 taken as {top[0]['id']} {top[0]['names']['zh']}'s, which the text names in another sentence")
                if given is None and len(named) != 1:
                    why = standing.against(e, c.key, c.scope) if e.get("kind") == figures.RECORDS[c.key].kind else "the card does not compete for it"
                    p.log.append(f"record  UNSETTLED {eid} {e['names']['zh']} {at}: 「{said}」 ({c.key}@{c.scope}): {why}; "
                                 f"the build's holder ({', '.join(x['id'] + ' ' + x['names']['zh'] for x in top) or 'none'}) is not named in the sentence; left as prose")
                    continue
                holder = given or named[0]["id"]
                if why := standing.against(standing.entities[holder], c.key, c.scope):
                    p.log.append(f"record  UNSETTLED {eid} {at}: 「{said}」: {holder} given by hand: {why}; left as prose")
                    continue
                p.count["record of another card", lang] += 1
            new = token(c.key, c.scope, c.form, holder)
            edits.setdefault(path, []).append((c.start, c.end, new))
            if not c.exact:
                shown = figures.phrase(world, figures.Claim(holder, c.key, c.scope, c.form), standing.entities[holder or eid], lang)[0]
                p.log.append(f"record  WORDING {eid} {e['names']['zh']} {at}: {said} → {shown}")
    for (key, scope), langs in sorted(declared.items()):
        if langs != set(figures.LANGS):
            p.log.append(f"record  UNSETTLED {eid} {e['names']['zh']}: {key}@{scope} is the card's own but only its {'/'.join(sorted(langs))} text says so in words the migration knows")
        p.count["record declared", "-"] += 1
    for path, ed in edits.items():
        put(work, path, replace(get(work, path), ed))
    work["records"] = [{"record": k, "scope": s} for k, s in sorted(declared)]


def quotes(p: Plan, eid: str, e: dict, work: dict) -> None:
    """A line's longest structures named in its text, and plain figures that quote a field of the card → tokens."""
    for kind, s in (e.get("structures") or {}).items():  # first the names: a typed length is then found beside the name's token
        for key in figures.TEXTS:
            for lang in figures.LANGS:
                t = (work.get(key) or {}).get(lang) if isinstance(work.get(key), dict) else None
                if t and s["names"][lang] in t:
                    work[key][lang] = t.replace(s["names"][lang], f"{{{{structures.{kind}.names}}}}")
                    p.count[f"route structures.{kind}.names", lang] += t.count(s["names"][lang])
    todo: dict[tuple, list] = {}
    said: dict[tuple[str, str], dict] = {}  # (key, field) → lang → the numbers written
    corrected: set[tuple[str, str]] = set()
    for key, lang, m, quote in figures.found(e, work, ALL_MODES):
        v = figures._value(e, tuple(quote.field.split(".")))
        tail = figures.reproduce(v, m)
        written = figures.read_number(m)
        off = abs(written - v) / max(abs(v), 1e-9)
        fam = f"{e['kind']} {quote.field}"
        if tail is None and off > figures.NEAR:
            p.count[fam + " left for an author", lang] += 1
            p.log.append(f"figure  DEBT   {eid} {e['names']['zh']} {key}.{lang} {quote.field}: written {m['n']}, built {v:g} ({off:.0%} off); left")
            continue
        if tail is None:
            tail = figures.tail_for(m)
            now = figures.number(v, figures.parse(f"x{tail}", lambda _: False), lang)
            p.count[fam + " corrected", lang] += 1
            corrected.add((key, quote.field))
            p.log.append(f"figure  FIXED  {eid} {e['names']['zh']} {key}.{lang} {quote.field}: written {m['n']}, built {v:g} ({off:.1%} off); now shows {now}")
        else:
            now = figures.number(v, figures.parse(f"x{tail}", lambda _: False), lang)
            if now != m["n"]:  # the same number, written the other language's way (2,460 米)
                p.count[fam + " same number, separators changed", lang] += 1
                p.log.append(f"figure  FORMAT {eid} {e['names']['zh']} {key}.{lang} {quote.field}: written {m['n']}, now shows {now}")
            else:
                p.count[fam + " as written", lang] += 1
        todo.setdefault((key, lang), []).append((*m.span("n"), f"{{{{{quote.field}{tail}}}}}"))
        said.setdefault((key, quote.field), {}).setdefault(lang, []).append(written)
    # the other language's copy of a corrected figure: the same number, in the field's unit, typed there too
    for (key, field), by_lang in said.items():
        for lang in figures.LANGS:
            other = figures.LANGS[1 - figures.LANGS.index(lang)]
            if lang in by_lang or other not in by_lang:
                continue
            pattern = re.compile(figures.NUM + figures.UNITS[figures.unit_of(field)][figures.LANGS.index(lang)])
            for m in pattern.finditer(work[key][lang]):
                if any(abs(figures.read_number(m) - w) <= 0.005 * w for w in by_lang[other]) and not any(s <= m.start("n") < t for s, t, _ in todo.get((key, lang), [])):
                    v = figures._value(e, tuple(field.split(".")))
                    tail = figures.reproduce(v, m) or figures.tail_for(m)
                    todo.setdefault((key, lang), []).append((*m.span("n"), f"{{{{{field}{tail}}}}}"))
                    p.count[f"{e['kind']} {field} the other language's copy", lang] += 1
                    break
            else:
                # the figure in Chinese numerals: left as written where the two languages agree with the build; where the
                # English one is corrected, the Chinese follows it as the token
                unit = {"km": "公里", "km2": "平方公里", "m": "米"}.get(figures.unit_of(field))
                spelt = re.search(rf"(?:全长|总面积|面积|长|海拔)(?:约|近)?(?P<n>[零〇一二两三四五六七八九十百千万]+)(?:多)?{unit}", work[key]["zh"]) if lang == "zh" and unit else None
                tail = next((t.split(field, 1)[1][:-2] for _, _, t in todo.get((key, other), []) if t.startswith("{{" + field)), None)
                if spelt and (key, field) in corrected and tail is not None:
                    todo.setdefault((key, "zh"), []).append((*spelt.span("n"), f" {{{{{field}{tail}}}}} "))
                    p.count[f"{e['kind']} {field} corrected, was in Chinese numerals", "zh"] += 1
                    p.log.append(f"figure  FIXED  {eid} {e['names']['zh']} {key}.zh {field}: written {spelt['n']} (as the en text's figure, which the build corrects); now the token")
                else:
                    p.log.append(f"figure  ONE    {eid} {e['names']['zh']} {key} {field}: a token in {other} only (the {lang} text does not give the figure in numerals)")
    for (key, lang), ed in todo.items():
        work[key][lang] = replace(work[key][lang], ed)


def headcounts(p: Plan, kind: str, rid: str, name: str, work: dict, strength: dict) -> None:
    """Head-counts that are a force's strength → tokens."""
    todo: dict[tuple, list] = {}
    for at, lang, m, of in figures.headcounts(kind, rid, work, strength):
        path = tuple(int(s) if s.isdigit() else s for s in re.findall(r"[^.\[\]]+", at))
        v = strength[of or rid]
        if figures.read_number(m) != v:
            p.log.append(f"figure  DEBT   {rid} {name} {at} force.strength: written {m['n']}, the field {v}; left")
            p.count["force strength left for an author", lang] += 1
            continue
        wan = m.groupdict().get("wan")
        new = "{{" + (f"{of}." if of else "") + "force.strength" + (figures.reproduce(v, m) if wan else "") + "}}"
        shown = figures.number(v, figures.parse("x" + (figures.reproduce(v, m) if wan else ""), lambda _: False), lang)
        if shown != m["n"]:
            p.log.append(f"figure  FORMAT {rid} {name} {at} force.strength: written {m['n']}, now shows {shown}")
            p.count["force strength, separators changed", lang] += 1
        else:
            p.count["force strength as written" if not of else "another force's strength as written", lang] += 1
        todo.setdefault(path, []).append((*m.span("n"), new))
    for path, ed in todo.items():
        put(work, path, replace(get(work, path), ed))


def plan(world, entities: dict) -> tuple[Plan, dict]:
    p = Plan()
    standing = figures.Standing(world, entities)
    strength = figures.strengths(world)
    speech: dict[frozenset, figures.Speech] = {}
    then: dict[str, dict] = {}  # rel path → {id: record} in the last commit
    on_disk: dict[str, dict] = {}
    heads: dict[str, str | None] = {}
    for eid, now in world.entities.items():
        e = entities.get(eid)
        if e is None or e.get("kind") not in KINDS:
            continue
        rel = now["_source"]
        if rel not in then:
            heads[rel] = head(rel)
            then[rel] = records_in(yaml.safe_load(heads[rel])) if heads[rel] is not None else {}
            on_disk[rel] = records_in(yaml.safe_load((lib.ROOT / rel).read_text(encoding="utf-8")))
        current = on_disk[rel][eid]  # the record as its file has it (the loader lays a flag's notes over the card's)
        was = then[rel].get(eid) or current
        work = copy.deepcopy({k: v for k, v in was.items() if k != "records"})
        for row in HAND["rewrites"]:  # by hand, on the prose as it was
            if row["id"] == eid and row["old"] in work[row["key"]][row["lang"]]:
                work[row["key"]][row["lang"]] = work[row["key"]][row["lang"]].replace(row["old"], row["new"])
                p.log.append(f"text    BY HAND {eid} {e['names']['zh']} {row['key']}.{row['lang']}: {row['old']} → {row['new']}")
        home = standing.regions(e)
        if home not in speech:
            speech[home] = figures.Speech(world, home)
        claims(p, world, standing, eid, e, work, speech[home])
        # a record the card already declares stands (M315 fix: on text that is already migrated, which is what HEAD
        # holds once the migration is committed, no claim is left in words to find it by, and the script took the
        # declaration for gone and struck all 44 of them off)
        work["records"] = [*(was.get("records") or []), *(r for r in work["records"] if r not in (was.get("records") or []))]
        quotes(p, eid, {**e, "records": work["records"]}, work)
        headcounts(p, e["kind"], eid, e["names"]["zh"], work, strength)
        for path, _, text in boxes(work):
            try:
                same = get(current, path) == text
            except (KeyError, IndexError, TypeError):
                continue
            if not same:
                p.texts.setdefault(eid, {})[path] = text
        if (work["records"] or None) != (current.get("records") or None):
            p.records[eid] = work["records"] or None
    for f in world.forces:  # force records are edited where they stand
        work = copy.deepcopy({k: v for k, v in f.items() if not str(k).startswith("_")})
        headcounts(p, "force", f["id"], (f.get("names") or {}).get("zh", ""), work, strength)
        for path, _, text in boxes(work):
            if get(f, path) != text:
                p.texts.setdefault(f["id"], {})[path] = text
    return p, heads


def records_text(rows: list[dict]) -> str:
    return "[" + ", ".join(f"{{record: {r['record']}, scope: {r['scope']}}}" for r in rows) + "]"


def main() -> None:
    world = World()
    entities = json.loads((lib.ROOT / "public" / "data" / "entities.json").read_text(encoding="utf-8"))
    for eid, fields in HAND["linux"].items():  # the figures of the build CI deploys, where this machine's differ
        for path, value in fields.items():
            box = entities[eid]
            *steps, last = path.split(".")
            for step in steps:
                box = box[step]
            box[last] = value
    p, heads = plan(world, entities)
    source = {eid: r["_source"] for eid, r in world.entities.items()}
    for path in sorted((lib.ROOT / "world" / "military").glob("*.yaml")):  # a force record does not say which file it is in
        rel = str(path.relative_to(lib.ROOT))
        source.update({i: rel for i in re.findall(r"^\s*-?\s*id:\s*(mil_[0-9a-z]{6})\s*$", path.read_text(encoding="utf-8"), re.M)})
    raw_then: dict[str, dict] = {}

    def as_it_was(rel: str, eid: str, path, value: str) -> str | None:
        """The scalar as the last commit writes it, if it holds this very text there (so an untouched text keeps its form)."""
        if heads.get(rel) is None:
            return None
        if rel not in raw_then:
            raw_then[rel] = (heads[rel], dict(card_nodes(yaml.compose(heads[rel], Loader=yaml.SafeLoader))))
        text, nodes = raw_then[rel]
        node = node_at(nodes[eid], path) if eid in nodes else None
        return text[slice(*lib.span(node))] if node is not None and node.value == value else None

    def edits_of_file(rel: str):
        def edits_of(root, text):
            for eid, node in card_nodes(root):
                if source.get(eid) != rel:
                    continue
                for path, new in (p.texts.get(eid) or {}).items():
                    at = node_at(node, path)
                    if at is None:
                        raise SystemExit(f"{rel}: {eid} has no {'.'.join(map(str, path))} to rewrite")
                    yield (*lib.span(at), as_it_was(rel, eid, path, new) or json.dumps(new, ensure_ascii=False))
                if eid in p.records:
                    have = next(((k, v) for k, v in node.value if k.value == "records"), None)
                    if have and p.records[eid]:
                        yield (*lib.span(have[1]), records_text(p.records[eid]))
                    elif have:
                        line = text.rfind("\n", 0, have[0].start_mark.index) + 1
                        yield (line, text.index("\n", have[1].end_mark.index) + 1, "")
                    else:
                        before = next(k for k, _ in node.value if k.value in ("wonder", "notes"))
                        at = before.start_mark.index
                        yield (at, at, f"records: {records_text(p.records[eid])}\n{' ' * before.start_mark.column}")
        return edits_of

    def expect(data):
        data = copy.deepcopy(data)
        for rid, o in records_in(data).items():
            for path, new in (p.texts.get(rid) or {}).items():
                put(o, path, new)
            if rid in p.records:
                if p.records[rid]:
                    o["records"] = p.records[rid]
                else:
                    o.pop("records", None)
        return data

    write = "--write" in sys.argv
    total = 0
    for rel in sorted({row["file"] for row in HAND["elsewhere"]}):  # by hand: a record said in a text that is not a line's, a feature's, a division's or a place's own
        rows = [row for row in HAND["elsewhere"] if row["file"] == rel]

        def elsewhere(root, text, rows=rows):
            nodes = dict(card_nodes(root))
            for row in rows:
                at = node_at(nodes[row["id"]], row["path"])
                if row["old"] in at.value:
                    yield (*lib.span(at), json.dumps(at.value.replace(row["old"], row["new"]), ensure_ascii=False))

        def meant(data, rows=rows):
            data = copy.deepcopy(data)
            found = records_in(data)
            for row in rows:
                put(found[row["id"]], row["path"], get(found[row["id"]], row["path"]).replace(row["old"], row["new"]))
            return data

        n = lib.rewrite(lib.ROOT / rel, elsewhere, meant, write)
        if n:
            print(f"{rel}: {n} (by hand)")
        total += n
    for rel in sorted({source[i] for i in {*p.texts, *p.records}}):
        n = lib.rewrite(lib.ROOT / rel, edits_of_file(rel), expect, write)
        if n:
            print(f"{rel}: {n}")
        total += n
    print(f"{total} {'edits made' if write else 'edits to make (run with --write)'}")
    for (what, lang), n in sorted(p.count.items()):
        print(f"  {n:5d}  {what} {lang}")
    if p.log and total:
        out = lib.option("--conflicts", Path(tempfile.gettempdir()) / "m314-figure-conflicts.txt")
        out.write_text("\n".join(sorted(p.log)) + "\n", encoding="utf-8")
        print(f"{len(p.log)} lines in {out}")


if __name__ == "__main__":
    main()
