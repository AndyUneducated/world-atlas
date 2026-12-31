"""M256 / M257, once: the plans of the two renamings of people (rules in docs/names.md 第七节).

Which names to give whom was worked out here, by the rules of that time: they name states and languages (who keeps
a name, whose pools were old), which is why they are kept with the one-off conversions and not with the tools. The
plans they wrote were applied with pipeline/tools/rename.py apply, which is general and stays a tool.

    python pipeline/tools/migrations/m256_plans.py plan-drawn out.yaml          # new names for every drawn person with no card
    python pipeline/tools/migrations/m256_plans.py plan-cards out.yaml [--count] [--all]
"""
from __future__ import annotations

import argparse
import collections
import re
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "pipeline" / "tools"))
from rename import CJK, REGISTRY, VILLA_FILE, local_spelling, parts, world_files  # noqa: E402,F401
from tools import private_ids  # noqa: E402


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
    villa = private_ids.read()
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
    villa = private_ids.read()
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


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    pd = sub.add_parser("plan-drawn")
    pd.add_argument("out")
    pc = sub.add_parser("plan-cards")
    pc.add_argument("out")
    pc.add_argument("--count", action="store_true", help="only count who would be kept and renamed")
    pc.add_argument("--all", action="store_true", help="rename every card holder but one-word and regnal names and their kin")
    for p in (pd, pc):
        p.add_argument(private_ids.FLAG, action="store_true", help=private_ids.FLAG_HELP)
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if args.cmd == "plan-drawn":
        plan_drawn(Path(args.out))
    else:
        plan_cards(Path(args.out), args.count, args.all)


if __name__ == "__main__":
    main()
