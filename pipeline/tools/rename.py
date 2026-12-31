"""Rename people (M256; rules in docs/names.md 第七节): change a person's name in the registry and everywhere the world's
data writes it, all or nothing.

    python pipeline/tools/rename.py apply renames.yaml [--dry]   # renames: a list of {id, zh, en}

The plans of the two renamings of 2026-12 (which names to give whom, by the rules of that time, states and languages
named) are one-off conversions: pipeline/tools/migrations/m256_plans.py.

What `apply` changes:
- world/people/registry.yaml: the person's zh and en.
- Every world/**/*.yaml file (the villa card file is never opened): the old full name in Chinese and in English,
  wherever it stands as a whole name (not inside a longer name: 法拉·拉科托 is left alone in 法拉·拉科托马拉拉; a name
  followed by more of a name, or by a middle dot, is skipped and reported).
- On a line that names the person (their [[per_…]] link, their old or new full name) or lies in their own card, a
  transcribed family name standing alone (拉科托马拉拉上校, Colonel Rakotomalala) becomes the new one, unless another
  person on that line has the same family name (then it is reported).
It reports, per person, what was changed and every line where the old given or family name is still written alone.
"""
from __future__ import annotations

import argparse
import collections
import re
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas import languages  # noqa: E402
REGISTRY = ROOT / "world" / "people" / "registry.yaml"
VILLA_FILE = "democratic-people-s-republic-3.yaml"  # never read by anyone; apply only swaps names in it, silently
CJK = r"\u3400-\u9fff"


def villa_ids() -> set[str]:
    p = ROOT / "scratch" / "m248" / "villa-ids.txt"
    return set(p.read_text().split()) if p.exists() else set()


def world_files(villa: bool = False) -> list[Path]:
    """The world's data files but the registry; the villa card file only when asked (its names are replaced
    mechanically and nothing of its text is ever printed or reported: user 2026-12-21)."""
    return [p for p in sorted((ROOT / "world").rglob("*.yaml")) if (villa or p.name != VILLA_FILE) and p != REGISTRY]


def parts(zh: str, en: str) -> tuple[str | None, str | None, str | None, str | None]:
    """(zh given, zh family, en given, en family) of a transcribed name (with a dot); Chinese-style names give None
    for the parts, since their one-character surnames cannot be told from text."""
    if "·" not in zh:
        return None, None, None, None
    zs, es = zh.split("·"), en.split()
    return zs[0], zs[-1], es[0] if es else None, es[-1] if len(es) > 1 else None


def scalar(s: str) -> str:
    """A registry value written so that YAML reads it back unchanged in a flow mapping."""
    return s if re.fullmatch(r"[^\s,\[\]{}:#'\"&*!|>%@`][^,\[\]{}:#\"]*", s) and s.strip() == s else '"' + s.replace('"', '\\"') + '"'


def local_spelling(en: str, lang: str) -> str:
    """A name in its own language's spelling, by the rule the language's row names (world/names/languages.yaml
    person.spelling; SPELLINGS below), else as in English; a monk's dharma name without the English 'Venerable'."""
    en = en.removeprefix("Venerable ")
    rule = languages.row(lang)["person"]["spelling"]
    return SPELLINGS[rule](en) if rule else en


def _south_slavic_latin(en: str) -> str:
    """The Latin orthography of the South Slavic kind (Ognyanich → Ognjanić, Tsvetko → Cvetko, Shuster → Šuster)."""
    def word(w: str) -> str:
        for a, b in (("shch", "šč"), ("Shch", "Šč"), ("dzh", "dž"), ("Dzh", "Dž")):
            w = w.replace(a, b)
        w = re.sub(r"ich$", "ić", w)
        for a, b in (("ch", "č"), ("Ch", "Č"), ("sh", "š"), ("Sh", "Š"), ("zh", "ž"), ("Zh", "Ž"), ("ts", "c"), ("Ts", "C"),
                     ("kh", "h"), ("Kh", "H"), ("y", "j"), ("Y", "J")):
            w = w.replace(a, b)
        return w
    return " ".join(word(w) for w in en.split())


SPELLINGS = {"south_slavic_latin": _south_slavic_latin}  # the rules a language's row may name


def card_ranges(text: str) -> dict[str, tuple[int, int]]:
    """Line ranges [start, end) of each card (a `  - id: per_…` block) in a card file."""
    lines = text.split("\n")
    starts = [(i, m.group(1)) for i, l in enumerate(lines) if (m := re.match(r"\s*- id: (per_[0-9a-z]{6})", l))]
    return {pid: (i, starts[k + 1][0] if k + 1 < len(starts) else len(lines)) for k, (i, pid) in enumerate(starts)}


def apply(renames: list[dict], dry: bool = False) -> dict:
    reg_text = REGISTRY.read_text(encoding="utf-8")
    reg = yaml.safe_load(reg_text)["people"]
    by_id = {p["id"]: p for p in reg}
    villa = villa_ids()
    report: dict = {"people": {}, "skipped": [], "ambiguous": [], "left": []}
    # checks: known ids, no villa, new names free and unique
    new_zh, new_en = collections.Counter(r["zh"] for r in renames), collections.Counter(r["en"] for r in renames)
    renamed = {r["id"] for r in renames}
    taken_zh = {p["zh"] for p in reg if p["id"] not in renamed}
    taken_en = {p["en"] for p in reg if p["id"] not in renamed}
    errs = []
    for r in renames:
        if r["id"] not in by_id:
            errs.append(f"{r['id']}: not in the registry")
        elif r["id"] in villa:
            errs.append(f"{r['id']}: excluded (villa)")
        if new_zh[r["zh"]] > 1 or new_en[r["en"]] > 1 or r["zh"] in taken_zh or r["en"] in taken_en:
            errs.append(f"{r['id']}: {r['zh']} / {r['en']} is already someone's name")
    if errs:
        raise SystemExit("\n".join(errs))
    old = {r["id"]: (by_id[r["id"]]["zh"], by_id[r["id"]]["en"]) for r in renames}
    new = {r["id"]: (r["zh"], r["en"]) for r in renames}
    # registry
    out_reg = reg_text
    for pid, (zh, en) in new.items():
        pat = re.compile(r"^(  - \{id: " + pid + r", zh: )(.*?)(, en: )(.*?)(, (?:keys|written):|\}$)", re.M)
        m = pat.search(out_reg)
        if not m:
            raise SystemExit(f"{pid}: registry line not understood")
        out_reg = out_reg[:m.start()] + m.group(1) + scalar(zh) + m.group(3) + scalar(en) + m.group(5) + out_reg[m.end():]
    # full names: every registered name is in the alternation, longest first, so a longer name wins at a position;
    # unchanged names map to themselves
    zh_map = {p["zh"]: p["zh"] for p in reg if len(p["zh"]) >= 2}
    en_map = {p["en"]: p["en"] for p in reg if " " in p["en"]}
    for pid in new:
        zh_map[old[pid][0]], en_map[old[pid][1]] = new[pid][0], new[pid][1]
    zh_alt = re.compile("|".join(re.escape(k) for k in sorted(zh_map, key=len, reverse=True)))
    en_alt = re.compile(r"(?<![\w'’-])(?:" + "|".join(re.escape(k) for k in sorted(en_map, key=len, reverse=True)) + r")(?![\w'’-])")
    fams = {p[1] for p in (parts(x["zh"], x["en"]) for x in reg) if p[1]}  # every transcribed family name, for the guard
    fam_prefixes = {f[:i] for f in fams for i in range(2, len(f) + 1)}
    ids_of_zh = collections.defaultdict(set)
    for x in reg:
        ids_of_zh[x["zh"]].add(x["id"])
    hit: set[str] = set()  # the renamed people whose full name the current line wrote
    count = collections.Counter()
    changed_files: dict[Path, str] = {}
    old_zh_names = {old[pid][0]: pid for pid in new}
    old_en_names = {old[pid][1]: pid for pid in new}

    def zh_sub(text: str, where: str) -> str:
        def f(m):
            s = m.group(0)
            if s not in old_zh_names or zh_map[s] == s:
                return s
            a, b = text[m.start() - 1:m.start()], text[m.end():m.end() + 1]
            fam = s.split("·")[-1] if "·" in s else ""
            if a == "·" or b == "·" or (fam and b and re.match(f"[{CJK}]", b) and (fam + b) in fam_prefixes):
                report["skipped"].append(f"{where}: {s}{text[m.end():m.end() + 6]}")
                return s
            count[old_zh_names[s]] += 1
            hit.add(old_zh_names[s])
            return zh_map[s]
        return zh_alt.sub(f, text)

    def en_sub(text: str) -> str:
        def f(m):
            s = m.group(0)
            if s in old_en_names and en_map[s] != s:
                count[old_en_names[s]] += 1
                hit.add(old_en_names[s])
                return en_map[s]
            return s
        return en_alt.sub(f, text)

    def zh_sub_quiet(text: str) -> str:
        def f(m):
            s = m.group(0)
            if s not in old_zh_names or zh_map[s] == s:
                return s
            a, b = text[m.start() - 1:m.start()], text[m.end():m.end() + 1]
            fam = s.split("·")[-1] if "·" in s else ""
            if a == "·" or b == "·" or (fam and b and re.match(f"[{CJK}]", b) and (fam + b) in fam_prefixes):
                return s
            return zh_map[s]
        return zh_alt.sub(f, text)

    def en_sub_quiet(text: str) -> str:
        return en_alt.sub(lambda m: en_map[m.group(0)] if m.group(0) in old_en_names else m.group(0), text)

    for path in world_files(villa=True):
        text = path.read_text(encoding="utf-8")
        if path.name == VILLA_FILE:  # full names only, nothing reported
            out = en_sub_quiet(zh_sub_quiet(text))
            if out != text:
                changed_files[path] = out
            continue
        if not (any(o[0] in text or o[1] in text for o in old.values()) or any(f"[[{pid}]]" in text for pid in new)):
            continue
        rel = str(path.relative_to(ROOT))
        ranges = card_ranges(text) if "/people/cards/" in rel else {}
        owner = {}
        for pid, (a, b) in ranges.items():
            if pid in new:
                for j in range(a, b):
                    owner[j] = pid
        lines = text.split("\n")
        for i, line in enumerate(lines):
            if not line:
                continue
            hit.clear()
            l2 = en_sub(zh_sub(line, f"{rel}:{i + 1}"))
            linked = set(re.findall(r"\[\[(per_[0-9a-z]{6})\]\]", line))
            about_ids = (hit | (linked & set(new)) | ({owner[i]} if i in owner else set()))
            if not about_ids:
                if l2 != line:
                    lines[i] = l2
                continue
            named = linked | {x for z in zh_alt.findall(l2) for x in ids_of_zh.get(z, ())}
            # family names standing alone, on lines about the person
            for pid in about_ids:
                ozg, ozf, oeg, oef = parts(*old[pid])
                nzg, nzf, neg, nef = parts(*new[pid])
                others = [by_id[x] for x in named if x != pid and x in by_id]
                for o_part, n_part, is_en in ((ozf, nzf, False), (oef, nef, True)):
                    if not o_part or not n_part or o_part == n_part or len(o_part) < 2:
                        continue
                    pat = re.compile(r"(?<![\w-])" + re.escape(o_part) + r"(?![\w-])") if is_en else \
                        re.compile(f"(?<![{CJK}·])" + re.escape(o_part) + f"(?![·])")
                    if not pat.search(l2):
                        continue
                    same = [p for p in others if parts(p["zh"], p["en"])[3 if is_en else 1] == o_part]
                    if same:
                        report["ambiguous"].append(f"{rel}:{i + 1}: {o_part} ({pid}; also {', '.join(p['id'] for p in same)})")
                        continue
                    l2, k = pat.subn(n_part, l2)
                    count[pid] += k
                for o_part in (ozg, oeg):
                    if o_part and len(o_part) >= 2 and re.search((r"(?<![\w-])" + re.escape(o_part) + r"(?![\w-])") if o_part.isascii()
                                                                 else f"(?<![{CJK}·])" + re.escape(o_part) + f"(?![{CJK}·])", l2):
                        report["left"].append(f"{rel}:{i + 1}: given name {o_part} ({pid})")
            if l2 != line:
                lines[i] = l2
        out = "\n".join(lines)
        if out != text:
            changed_files[path] = out
    for pid in new:
        report["people"][pid] = {"old": old[pid], "new": new[pid], "mentions": count[pid]}
    report["files"] = len(changed_files)
    # a renamed card holder's local spelling (local: {language: …}) follows the new name; Vanian is written in its own
    # Latin orthography (ić, č, š, ž, c, j), as half the cards already did
    for path in list(changed_files) + [p for p in world_files() if "/people/cards/" in str(p) and p not in changed_files]:
        text = changed_files.get(path) or path.read_text(encoding="utf-8")
        ranges = card_ranges(text)
        if not set(ranges) & set(new):
            continue
        lines = text.split("\n")
        for pid in set(ranges) & set(new):
            a, b = ranges[pid]
            for j in range(a, b):
                m = re.match(r'^(\s*local: \{)([\w-]+)(: )"?(.*?)"?(\}\s*)$', lines[j])
                if m:
                    lines[j] = f'{m.group(1)}{m.group(2)}{m.group(3)}"{local_spelling(new[pid][1], m.group(2))}"{m.group(5)}'
        out = "\n".join(lines)
        if out != text:
            changed_files[path] = out
    if not dry:
        REGISTRY.write_text(out_reg, encoding="utf-8")
        for path, out in changed_files.items():
            path.write_text(out, encoding="utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("apply")
    a.add_argument("file")
    a.add_argument("--dry", action="store_true")
    a.add_argument("--report")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    renames = yaml.safe_load(open(args.file, encoding="utf-8"))
    rep = apply([{k: r[k] for k in ("id", "zh", "en")} for r in renames], dry=args.dry)
    tot = sum(v["mentions"] for v in rep["people"].values())
    print(f"{len(rep['people'])} people, {tot} mentions changed in {rep['files']} files"
          f"{' (dry run)' if args.dry else ''}; skipped {len(rep['skipped'])}, ambiguous {len(rep['ambiguous'])}, "
          f"given names left alone {len(rep['left'])}")
    if args.report:
        yaml.safe_dump(rep, open(args.report, "w", encoding="utf-8"), allow_unicode=True, sort_keys=False, width=200)


if __name__ == "__main__":
    main()
