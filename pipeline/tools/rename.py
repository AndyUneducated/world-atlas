"""Rename people (M256; rules in docs/names.md 第七节): change a person's name in the registry and everywhere the world's
data writes it, all or nothing.

    python pipeline/tools/rename.py apply renames.yaml [--dry]   # renames: a list of {id, zh, en}
    python pipeline/tools/rename.py plan-drawn out.yaml          # new names for every drawn person with no card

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
    """A name in its own language's spelling: Vanian in its Latin orthography (Ognyanich → Ognjanić, Tsvetko →
    Cvetko, Shuster → Šuster); a monk's dharma name without the English 'Venerable'; others as in English."""
    en = en.removeprefix("Venerable ")
    if lang != "art-x-vanian":
        return en
    def word(w: str) -> str:
        for a, b in (("shch", "šč"), ("Shch", "Šč"), ("dzh", "dž"), ("Dzh", "Dž")):
            w = w.replace(a, b)
        w = re.sub(r"ich$", "ić", w)
        for a, b in (("ch", "č"), ("Ch", "Č"), ("sh", "š"), ("Sh", "Š"), ("zh", "ž"), ("Zh", "Ž"), ("ts", "c"), ("Ts", "C"),
                     ("kh", "h"), ("Kh", "H"), ("y", "j"), ("Y", "J")):
            w = w.replace(a, b)
        return w
    return " ".join(word(w) for w in en.split())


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


# ---- planning new names for drawn people with no card

def plan_drawn(out: Path) -> None:
    import json
    from atlas.common import OUT
    from atlas.naming import Namer, build_profile
    from tools.namestats import state_of
    from atlas.politics import _family, _given
    reg = yaml.safe_load(open(REGISTRY, encoding="utf-8"))["people"]
    ents = json.load(open(OUT / "entities.json", encoding="utf-8"))
    nations = {e["state"] for e in ents.values() if e.get("kind") == "person" and e.get("state")}
    namer = Namer()
    villa = villa_ids()
    # which language and sex an old name is in, from the pools
    given_of: dict[str, list[tuple[str, str]]] = collections.defaultdict(list)
    family_of: dict[str, set[str]] = collections.defaultdict(set)
    for (lang, kind, _layer), xs in namer.lists.items():
        for e in xs:
            if kind == "given":
                given_of[e["o"]].append((lang, e.get("sex", "u")))
                given_of[e["zh"]].append((lang, e.get("sex", "u")))
            else:
                family_of[e["o"]].add(lang)
    text_all = "\n".join(p.read_text(encoding="utf-8") for p in world_files())
    taken = {p["en"] for p in reg} | {p["zh"] for p in reg}
    drawn = [p for p in reg if p.get("keys") and p["id"] not in ents and p["id"] not in villa]
    groups: dict[str, tuple[set, set]] = collections.defaultdict(lambda: (set(), set()))
    for p in reg:
        for k in p.get("keys") or []:
            ps = k.split(":")
            g = ":".join(ps[1:3]) if ps[1:2] == ["country"] else ps[1] if len(ps) > 1 else k
            if p not in drawn:
                groups[g][0].add(_given(p)), groups[g][1].add(_family(p))
    plan = []
    for p in sorted(drawn, key=lambda x: x["id"]):
        rng = np.random.default_rng(int(__import__("hashlib").sha1(("rename:" + p["id"]).encode()).hexdigest()[:12], 16))
        state = state_of(p, ents, nations)
        g_old = p["en"].split()[0] if "·" in p["zh"] else p["en"].split()[-1]
        if p["zh"].startswith("尊者"):
            g_old = p["en"].split()[-1]
        hits = given_of.get(g_old) or given_of.get(p["zh"].split("·")[0]) or []
        langs = {h[0] for h in hits}
        sexes = {h[1] for h in hits}
        sex = "f" if sexes == {"f"} else "m" if sexes == {"m"} else None
        if sex is None:  # a pronoun next to the name, else drawn
            near = [m.group(0) for m in re.finditer(re.escape(p["zh"]) + r".{0,40}", text_all)]
            sex = "f" if any("她" in s for s in near) else "m" if any("他" in s for s in near) else ("f" if rng.random() < 0.4 else "m")
        st = (namer.profiles.get("states") or {}).get(state) or {}
        lang = None
        if p["zh"].startswith("尊者"):
            lang = "pli"
        elif set(st.get("langs") or {}) == {"pli"}:
            lang = "art-x-ranova"  # a lay person in the Dharma Wheel (an organisation's head, not a monk)
        elif "·" not in p["zh"] and not p["zh"].startswith("尊者") and re.fullmatch(f"[{CJK}]+", p["zh"]):
            lang = "zh"
        else:
            shares = st.get("langs") or {}
            f_old = p["en"].split()[-1] if " " in p["en"] else ""
            flangs = family_of.get(f_old, set())
            cands = [c for c in ((langs & flangs), langs, flangs) if c & set(shares)]
            if cands:  # the old name's language: both parts' if they agree, the state's commonest otherwise
                lang = max(cands[0] & set(shares), key=lambda x: shares[x])
            elif langs & flangs or langs:  # a language the state's profile lacks: someone from elsewhere keeps it
                lang = sorted(langs & flangs or langs)[0]
        born = int(rng.integers(1958, 2003))
        prof = build_profile(namer, rng, state, sex, born, lang=lang, where=state)
        key = (p.get("keys") or [""])[0].split(":")
        g = ":".join(key[1:3]) if key[1:2] == ["country"] else key[1] if len(key) > 1 else ""
        gu, fu = groups[g]
        got = None
        for _ in range(60):
            got = namer.name(prof, rng, taken)
            nm = {"zh": got["zh"], "en": got["en"]}
            if _given(nm) not in gu and _family(nm) not in fu:
                break
        nm = {"zh": got["zh"], "en": got["en"]}
        taken |= {nm["zh"], nm["en"]}
        gu.add(_given(nm)), fu.add(_family(nm))
        plan.append({"id": p["id"], "zh": nm["zh"], "en": nm["en"], "old": f"{p['zh']} / {p['en']}",
                     "why": f"{state} {prof.lang} {sex} {born} {prof.layer or ''} {prof.family_layer or ''}".strip()})
    yaml.safe_dump(plan, open(out, "w", encoding="utf-8"), allow_unicode=True, sort_keys=False, width=200)
    print(len(plan), "renames planned →", out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("apply")
    a.add_argument("file")
    a.add_argument("--dry", action="store_true")
    a.add_argument("--report")
    pd = sub.add_parser("plan-drawn")
    pd.add_argument("out")
    pc = sub.add_parser("plan-cards")
    pc.add_argument("out")
    pc.add_argument("--count", action="store_true", help="only count who would be kept and renamed")
    pc.add_argument("--all", action="store_true", help="rename every card holder but one-word and regnal names and their kin")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if args.cmd == "plan-drawn":
        plan_drawn(Path(args.out))
        return
    if args.cmd == "plan-cards":
        plan_cards(Path(args.out), args.count, args.all)
        return
    renames = yaml.safe_load(open(args.file, encoding="utf-8"))
    rep = apply([{k: r[k] for k in ("id", "zh", "en")} for r in renames], dry=args.dry)
    tot = sum(v["mentions"] for v in rep["people"].values())
    print(f"{len(rep['people'])} people, {tot} mentions changed in {rep['files']} files"
          f"{' (dry run)' if args.dry else ''}; skipped {len(rep['skipped'])}, ambiguous {len(rep['ambiguous'])}, "
          f"given names left alone {len(rep['left'])}")
    if args.report:
        yaml.safe_dump(rep, open(args.report, "w", encoding="utf-8"), allow_unicode=True, sort_keys=False, width=200)



# ---- planning new names for card holders (M257)

ROLE_RANK = ["head", "heir", "former", "chief_justice", "speaker", "minister", "commander", "deputy", "party_leader",
             "office", "org_head", "judge", "mayor", "unit_head", "party_second", "staff", "opposition"]
KIN = re.compile(r"父亲|母亲|儿子|女儿|哥哥|弟弟|姐姐|妹妹|兄|弟|姐|妹|丈夫|妻子|堂|表|侄|叔|伯|舅|姑|姨|祖父|祖母|孙|外甥|岳|婿|"
                 r"father|mother|son|daughter|brother|sister|husband|wife|cousin|nephew|niece|uncle|aunt|grand", re.I)


def plan_cards(out: Path, report_only: bool = False, rename_all: bool = False) -> None:
    import glob
    import json
    from atlas.common import OUT
    from atlas.naming import Namer, build_profile
    from atlas.politics import _family, _given
    reg = yaml.safe_load(open(REGISTRY, encoding="utf-8"))["people"]
    by_id = {p["id"]: p for p in reg}
    ents = json.load(open(OUT / "entities.json", encoding="utf-8"))
    villa = villa_ids()
    namer = Namer()
    pools_old = yaml.safe_load(open(ROOT / "world/politics.yaml", encoding="utf-8"))["names"]
    old_given = {g[0] for k in ("art-x-ranova", "art-x-kasiri") for g in pools_old[k]["given"]}
    old_family = {f[0] for k in ("art-x-ranova", "art-x-kasiri") for f in pools_old[k]["family"]}
    cards, card_text = {}, {}
    for f in sorted(glob.glob(str(ROOT / "world/people/cards/*.yaml"))):
        if f.endswith(VILLA_FILE):
            continue
        text = open(f, encoding="utf-8").read()
        for c in yaml.safe_load(text)["cards"]:
            if c["id"] in villa or c["id"] not in by_id:
                continue
            cards[c["id"]] = c
            card_text[c["id"]] = json.dumps(c, ensure_ascii=False)
    def rank(pid):
        rs = [r.get("role") for r in (ents.get(pid) or {}).get("roles") or []]
        return min((ROLE_RANK.index(r) for r in rs if r in ROLE_RANK), default=len(ROLE_RANK))
    def roles(pid):
        return {r.get("role") for r in (ents.get(pid) or {}).get("roles") or []}
    def top_commander(pid):
        return any(r.get("role") == "commander" and not str((ents.get(r.get("at")) or {}).get("parent", "")).startswith("mil_")
                   for r in (ents.get(pid) or {}).get("roles") or [])
    keep: dict[str, str] = {}
    for pid, c in cards.items():
        p = by_id[pid]
        # anyone may be renamed (user 2026-12-21: leaders too, as long as the result is reasonable); only names that
        # cannot be swapped alone stay: one-word names and regnal names (a dynasty's 二世, 三世 …)
        if "·" not in p["zh"] and not re.fullmatch(r"[\u4e00-\u9fff]{2,4}", p["zh"]) and not p["zh"].startswith("尊者"):
            keep[pid] = "a single or regnal name"
        elif re.search(r"[一二三四五六七八九十]世|\b[IVX]+\b", p["zh"] + " " + p["en"]):
            keep[pid] = "a regnal number"
        elif c.get("state") in ("country:US", "div_x2z14w") and not re.fullmatch(
                r"(欧洲裔|非洲裔|拉丁裔|墨西哥裔)?美国人", (c.get("ethnicity") or {}).get("zh") or "美国人"):
            keep[pid] = "an American of a particular heritage, named for it"  # the pools have no Igbo, Samoan, Greek … names
    regnal_bases = {re.sub(r"[一二三四五六七八九十]+世$", "", by_id[x]["zh"]) for x in keep if keep[x] == "a regnal number"}
    for pid in cards:
        if by_id[pid]["zh"] in regnal_bases:
            keep.setdefault(pid, "a regnal number")  # the founder of a dynasty whose heirs carry his name with a number
    # kin: a card linking another card holder of the same family name, on a line with a kinship word; kin are
    # renamed together and keep one family name between them
    kin_of: dict[str, str] = {pid: pid for pid in cards}
    def root(x):
        while kin_of[x] != x:
            kin_of[x] = kin_of[kin_of[x]]
            x = kin_of[x]
        return x
    for pid, c in cards.items():
        fam = _family(by_id[pid])
        if by_id[pid]["zh"].startswith("尊者"):  # 尊者 is a monk's title, not a family name
            continue
        for line in card_text[pid].split("\","):
            if not KIN.search(line):
                continue
            for other in re.findall(r"\[\[(per_[0-9a-z]{6})\]\]", line):
                if other in cards and other != pid and _family(by_id[other]) == fam:
                    kin_of[root(other)] = root(pid)
    groups = collections.defaultdict(list)
    for pid in cards:
        groups[root(pid)].append(pid)
    for members in groups.values():
        if len(members) > 1 and any(m in keep for m in members):
            for m in members:
                keep.setdefault(m, "kin of a regnal or one-word name")
    # how often each part is used, per language family of names
    def kind(p):
        return "zh" if re.fullmatch(r"[\u4e00-\u9fff]{2,4}", p["zh"]) else "trans"
    gcount = collections.Counter((kind(p), _given(p)) for p in reg if p["id"] not in villa)
    fcount = collections.Counter((kind(p), _family(p)) for p in reg if p["id"] not in villa)
    order = sorted(cards, key=lambda x: (rank(x), x))
    seen_g, seen_f = collections.Counter(), collections.Counter()
    plan, why_rename = [], collections.Counter()
    for pid in order:
        p, c = by_id[pid], cards[pid]
        k = kind(p)
        g, f = _given(p), _family(p)
        en = p["en"].split()
        seen_g[(k, g)] += 1
        seen_f[(k, f)] += 1
        if pid in keep:
            continue
        reason = "everyone renamed from the new pools (user 2026-12-21)" if rename_all else None
        if reason:
            pass
        elif k == "trans" and (en[0] in old_given or en[-1] in old_family):
            reason = "old Ranovan or Kasiri pool name"
        elif k == "zh" and gcount[(k, g)] >= 3 and seen_g[(k, g)] > 1:
            reason = f"given name {g} used {gcount[(k, g)]} times"
        elif k == "trans" and (gcount[(k, g)] >= 5 and seen_g[(k, g)] > 2 or fcount[(k, f)] >= 5 and seen_f[(k, f)] > 2):
            reason = "given or family name much repeated"
        if reason:
            why_rename[reason.split(" used")[0] if "used" in reason else reason] += 1
            plan.append((pid, reason))
    planned_ids = {pid for pid, _ in plan}
    for members in groups.values():
        if len(members) > 1 and planned_ids & set(members):
            for m in members:
                if m not in planned_ids and m not in keep:
                    plan.append((m, "kin renamed together"))
                    planned_ids.add(m)
    print(f"cards {len(cards)}, kept {len(keep)} ({collections.Counter(v.split(' of ')[0] for v in keep.values())}), "
          f"to rename {len(plan)}: {dict(why_rename)}")
    if report_only:
        return
    taken = {x["zh"] for x in reg} | {x["en"] for x in reg}
    body_used: dict[str, tuple[set, set]] = collections.defaultdict(lambda: (set(), set()))
    planned = {pid for pid, _ in plan}
    for pid, c in cards.items():
        if pid not in planned:
            for r in (ents.get(pid) or {}).get("roles") or []:
                body_used[r.get("at", "")][0].add(_given(by_id[pid])), body_used[r.get("at", "")][1].add(_family(by_id[pid]))
    res = []
    group_family: dict[str, dict] = {}
    for pid, reason in plan:
        p, c = by_id[pid], cards[pid]
        rng = np.random.default_rng(int(__import__("hashlib").sha1(("rename-card:" + pid).encode()).hexdigest()[:12], 16))
        born = int(str((c.get("born") or {}).get("date") or "1980")[:4] or 1980)
        eth = (c.get("ethnicity") or {}).get("zh") or ""
        rel = (c.get("religion") or {}).get("zh") or ""
        state = c.get("state") or ""
        prof = build_profile(namer, rng, state, c.get("sex", "u"), born, eth, rel, where=state)
        if p["zh"].startswith("尊者"):  # a monk or nun keeps a dharma name
            prof.lang, prof.form, prof.layer, prof.family_layer, prof.tags = "pli", "monastic", None, None, []
        elif prof.form == "single":  # a card holder keeps a family name (aliases are for people with no card)
            prof.form, prof.layer = "plain", None
        bodies = [r.get("at", "") for r in (ents.get(pid) or {}).get("roles") or []]
        got = None
        g_root = root(pid)
        shared = group_family.get(g_root) if len(groups[g_root]) > 1 else None
        for _ in range(80):
            got = namer.name(prof, rng, taken)
            if shared and got["family"] is not None and prof.lang == shared["lang"]:
                fam_e = shared["family"]
                got = {**namer.compose(prof, got["given"], fam_e), "given": got["given"], "family": fam_e}
                if got["zh"] in taken or got["en"] in taken:
                    continue
            nm = {"zh": got["zh"], "en": got["en"]}
            if shared or not any(_family(nm) in body_used[b][1] or _given(nm) in body_used[b][0] for b in bodies):
                break
        if len(groups[g_root]) > 1 and g_root not in group_family and got.get("family") is not None:
            group_family[g_root] = {"lang": prof.lang, "family": got["family"]}
        nm = {"zh": got["zh"], "en": got["en"]}
        taken |= {nm["zh"], nm["en"]}
        for b in bodies:
            body_used[b][0].add(_given(nm)), body_used[b][1].add(_family(nm))
        res.append({"id": pid, "zh": nm["zh"], "en": nm["en"], "old": f"{p['zh']} / {p['en']}", "reason": reason,
                    "why": f"{state} {prof.lang} {c.get('sex')} {born} {eth} {rel} {prof.layer or ''} {prof.family_layer or ''}".strip()})
    yaml.safe_dump(res, open(out, "w", encoding="utf-8"), allow_unicode=True, sort_keys=False, width=220)
    print(len(res), "renames planned →", out)


if __name__ == "__main__":
    main()
