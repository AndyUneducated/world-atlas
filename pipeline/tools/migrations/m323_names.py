"""M323, once: five states' names are brought into line (owner, 2026-12-30; DECISIONS.md M323).

1. div_q7nhd9: the full name is 大天使米迦勒民族军团国 / National Legionary State of the Archangel Michael, which
   the short name 大天使国 / Archangel State is now made from. 民族军团国 / National Legionary State stays wherever
   it is written (a correct shorter form): only the state's `names`, the first sentence of its own notes and its
   name in the local language change.
2. div_zw79v9: the short name 转轮王国 is 法王国 (Dharma Kingdom stays), wherever it is written.
3. div_nyhhhg: the full name is 最后黎明之至圣千年神国暨新天新地 / Most Holy Millennial Realm of the Last Dawn and of
   the New Heaven and New Earth, in the state's `names` and the first sentence of its own notes only. Everywhere else
   the old full name, 黎明千年国 and 千年国 are 黎明国, and (the) Most Holy Millennial Realm of the Dawn and (the)
   Millennial Realm are (the) Dawn Realm.
4. div_0cazhp: in English, Federation of the Free Communes of Ivalo (the Chinese name has 联合会), every use; the
   two sentences whose verb agreed with "Communes" agree with "Federation".
5. div_dmf47n: in English, National Salvation Republic of Menavaly (the Chinese name has 国家), every use.

    .venv/bin/python pipeline/tools/migrations/m323_names.py          # report
    .venv/bin/python pipeline/tools/migrations/m323_names.py --write

Every source file of world/ (each YAML file, and quotes.json; not the record of the Linux build, which a build
writes) is rewritten by the same rules (RULES), after the few edits that belong to one record (OWN);
the docs that state today's canon by the same RULES (history entries in DECISIONS.md, ROADMAP.md and docs/regions are
not rewritten). Each YAML file is loaded both ways: the new file must hold exactly what the rules make of the old
data. A rule never fits its own result, so on converted data the script finds nothing to do. It prints file names
and counts, never a file's text."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m313_lib import ROOT, WORLD  # noqa: E402
from m317_content import records, replace  # noqa: E402

FULL_ZH, FULL_EN = "最后黎明之至圣千年神国暨新天新地", "Most Holy Millennial Realm of the Last Dawn and of the New Heaven and New Earth"
# the edits that belong to one record: (file under world/, record id, old, new), made before the rules
OWN = [
    ("divisions/ranova.yaml", "div_q7nhd9", "names: {zh: 民族军团国, en: National Legionary State, art-x-ranova: Fanjakana Nasionaly Legionera}",
     "names: {zh: 大天使米迦勒民族军团国, en: National Legionary State of the Archangel Michael, art-x-ranova: \"Fanjakana Nasionaly Legionera an'i Arkanjely Misely\"}"),
    ("divisions/ranova.yaml", "div_q7nhd9", "notes: {zh: '民族军团国位于拉诺瓦岛西海岸南段", "notes: {zh: '大天使米迦勒民族军团国位于拉诺瓦岛西海岸南段"),
    ("divisions/ranova.yaml", "div_q7nhd9", "The National Legionary State lies on the southern part of Ranova", "The National Legionary State of the Archangel Michael lies on the southern part of Ranova"),
    ("divisions/ranova.yaml", "div_nyhhhg", "names: {zh: 最神圣的黎明千年国, en: Most Holy Millennial Realm of the Dawn, art-x-ranova: Fanjakana Masina Indrindra Arivo Taona ny Maraina}",
     f"names: {{zh: {FULL_ZH}, en: {FULL_EN}, art-x-ranova: Fanjakana Masina Indrindra Arivo Taona ny Maraina Farany sy ny Lanitra Vaovao sy ny Tany Vaovao}}"),
    ("divisions/ranova.yaml", "div_nyhhhg", 'zh: "最神圣的黎明千年国位于拉诺瓦岛东海岸', f'zh: "{FULL_ZH}位于拉诺瓦岛东海岸'),
    ("divisions/ranova.yaml", "div_nyhhhg", "The Most Holy Millennial Realm of the Dawn lies on Ranova's east coast", f"The {FULL_EN} lies on Ranova's east coast"),
    ("divisions/ranova.yaml", "div_0cazhp", "art-x-ranova: Kaominina Malalaka Ivalo}", "art-x-ranova: \"Federasionan'ny Kaominina Malalaka Ivalo\"}"),
    ("divisions/ranova.yaml", "div_0cazhp", "The Free Communes of Ivalo lie inland", "The Federation of the Free Communes of Ivalo lies inland"),
    ("divisions/ranova.yaml", "div_0cazhp", "to the west; they cover some 10,000 km²", "to the west; it covers some 10,000 km²"),
    ("places/ranova-places.yaml", None, "The Free Communes of Ivalo have no professional judges", "The Federation of the Free Communes of Ivalo has no professional judges"),
]
# (the old writing, the new): each fits no text it has made
RULES = [
    (re.compile("转轮王国"), "法王国"),
    (re.compile("最神圣的黎明千年国|黎明千年国|千年国"), "黎明国"),
    (re.compile(r"(?:Most Holy )?Millennial Realm of the Dawn|(?<!Most Holy )Millennial Realm(?! of the (?:Last )?Dawn)"), "Dawn Realm"),
    (re.compile(r"(?<!Federation of the )Free Communes of Ivalo"), "Federation of the Free Communes of Ivalo"),
    (re.compile(r"(?<!National )Salvation Republic of Menavaly"), "National Salvation Republic of Menavaly"),
]
# the docs that state today's canon (not the entries of what was decided when)
DOCS = ("docs/names.md", "docs/people-research.md", "docs/flags-research.md", "docs/military.md", "docs/writing.md", "docs/adding-a-region.md", "docs/companies.md", "README.md")


def ruled(text: str) -> tuple[str, int]:
    n = 0
    for pattern, new in RULES:
        text, k = pattern.subn(new, text)
        n += k
    return text, n


def own(text: str, rel: str) -> tuple[str, int, list[tuple[str | None, bool, str, str]]]:
    """The record edits of one file → (the text after, how many made, the edits made as the data shows them:
    (record, whether a whole value, old, new))."""
    n, made = 0, []
    for file, rid, old, new in OWN:
        if file != rel:
            continue
        what = f"{rel} {rid or ''}"
        if rid is None:
            text, k = replace(text, old, new, what)
        else:
            a, b = records(text)[rid]
            body, k = replace(text[a:b], old, new, what)
            text = text[:a] + body + text[b:]
        n += k
        if k:
            made += [(rid, *x) for x in _scalars(old, new)]
    return text, n, made


def meant(o, made: list[tuple[str | None, bool, str, str]], inside: str | None = None):
    """The data the new file must hold: every string (a key too) as the rules leave it, after the record edits
    made in the record it stands in (a whole value of `names` where the edit is of one, else the words of a
    sentence)."""
    if isinstance(o, dict):
        inside = o["id"] if isinstance(o.get("id"), str) and any(m[0] == o["id"] for m in made) else inside
        return {meant(k, made, inside): meant(v, made, inside) for k, v in o.items()}
    if isinstance(o, list):
        return [meant(v, made, inside) for v in o]
    if isinstance(o, str):
        for rid, whole, old, new in made:
            if rid in (None, inside):
                o = (new if o == old else o) if whole else o.replace(old, new)
        return ruled(o)[0]
    return o


def main() -> None:
    write, total = "--write" in sys.argv, 0
    out: dict[Path, str] = {}
    for path in sorted(WORLD.rglob("*.yaml")) + [WORLD / "quotes.json"] + [ROOT / d for d in DOCS]:
        old = path.read_text(encoding="utf-8")
        rel = path.relative_to(WORLD).as_posix() if WORLD in path.parents else ""
        text, n, made = own(old, rel) if rel else (old, 0, [])
        text, k = ruled(text)
        if not n + k:
            continue
        if path.suffix == ".yaml" and yaml.safe_load(text) != meant(yaml.safe_load(old), made):
            sys.exit(f"{path.relative_to(ROOT)}: the edited file would not hold what the migration means; nothing written")
        if path.suffix == ".json" and json.loads(text) != meant(json.loads(old), []):
            sys.exit(f"{path.relative_to(ROOT)}: the edited file would not hold what the migration means; nothing written")
        print(f"{path.relative_to(ROOT)}: {n + k}")
        total += n + k
        out[path] = text
    if write:
        for path, text in out.items():
            path.write_text(text, encoding="utf-8")
    print(f"{total} {'edits made' if write else 'edits to make (run with --write)'}")


def _scalars(old: str, new: str) -> list[tuple[bool, str, str]]:
    """A record edit as it shows in the loaded data, (whether a whole value, old, new): a `names: {…}` line is the
    values it changes, each whole; a sentence is its words, without the key and quote the edit takes in to find it."""
    if old.startswith("names: {"):
        a, b = yaml.safe_load("{" + old + "}")["names"], yaml.safe_load("{" + new + "}")["names"]
        return [(True, a[k], b[k]) for k in a if a[k] != b[k]]
    if old.startswith("art-x-ranova: "):
        return [(True, yaml.safe_load("{" + old)["art-x-ranova"], yaml.safe_load("{" + new)["art-x-ranova"])]
    for lead in ("notes: {zh: '", 'zh: "'):
        if old.startswith(lead) and new.startswith(lead):
            return [(False, old[len(lead):], new[len(lead):])]
    return [(False, old, new)]


if __name__ == "__main__":
    main()
