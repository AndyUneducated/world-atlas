"""How the people of the atlas are named (M253): name pools, how often each given and family name is used, per language
and per state, and romanized words spelled more than one way in Chinese. Reads the person registry and the last build's
entities; the villa card file is never read, and the people in scratch/m248/villa-ids.txt (if present) are left out.

    python pipeline/tools/namestats.py             # summary
    python pipeline/tools/namestats.py --states    # and one line per state
    python pipeline/tools/namestats.py --spelling  # and every word with several Chinese spellings
    python pipeline/tools/namestats.py --json out.json
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas.common import OUT  # noqa: E402

PINYIN = re.compile(r"(?:zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw])?(?:iang|iong|uang|ueng|ang|eng|ing|ong|uai|ian|iao|uan|van|"
                    r"ai|ei|ao|ou|an|en|in|un|vn|ia|ie|iu|ua|uo|ui|ve|ue|er|a|o|e|i|u|v)(?![aeiou])", re.I)


def split(zh: str, en: str) -> tuple[str, str, str]:
    """(kind, given, family): a transcribed name splits at its dots, a Chinese one after its surname, whose length is
    what the spelling's given part leaves (欧阳修 Ouyang Xiu: Xiu is one syllable, so 欧阳 is the surname)."""
    if "·" in zh:
        parts = zh.split("·")
        return "trans", parts[0], parts[-1]
    if re.fullmatch(r"[\u4e00-\u9fff]{2,4}", zh) and " " in en:
        given_syl = sum(len(PINYIN.findall(w.replace("ü", "v"))) for w in en.split()[1:]) or 1
        cut = max(1, min(len(zh) - 1, len(zh) - given_syl))
        return "zh", zh[cut:], zh[:cut]
    return "other", zh, ""


def villa_ids() -> set[str]:
    p = ROOT / "scratch" / "m248" / "villa-ids.txt"
    return set(p.read_text().split()) if p.exists() else set()


def load() -> tuple[list[dict], dict]:
    villa = villa_ids()
    reg = [p for p in yaml.safe_load(open(ROOT / "world/people/registry.yaml", encoding="utf-8"))["people"] if p["id"] not in villa]
    ents = json.load(open(OUT / "entities.json", encoding="utf-8"))
    return reg, ents


def state_of(p: dict, ents: dict, nations: set[str]) -> str:
    if (e := ents.get(p["id"])) and e.get("state"):
        return e["state"]
    for k in p.get("keys") or []:
        m = re.search(r"((?:div|pty|org)_[0-9a-z]{6}|country:[A-Z]+)", k)
        if not m:
            continue
        d = m.group(1)
        if d[:4] in ("pty_", "org_"):
            o = ents.get(d, {})
            d = o.get("home") or o.get("hq") or (o.get("territories") or [None])[0] or o.get("state") or d
        if d in nations:
            return d
        anc = (ents.get(d) or {}).get("ancestors") or []
        return next((a for a in anc if a in nations), anc[0] if anc else d)
    return "?"


def effective(c: collections.Counter) -> float:
    """The effective number of names (exp of the Shannon entropy): how many equally common names would be as varied."""
    n = sum(c.values())
    return math.exp(-sum(v / n * math.log(v / n) for v in c.values())) if n else 0.0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--states", action="store_true")
    ap.add_argument("--spelling", action="store_true")
    ap.add_argument("--json")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    reg, ents = load()
    nations = {e["state"] for e in ents.values() if e.get("kind") == "person" and e.get("state")}
    name = lambda i: ((ents.get(i) or {}).get("names") or {}).get("zh", i)
    rows = []
    for p in reg:
        kind, g, f = split(p["zh"], p["en"])
        rows.append({"id": p["id"], "state": state_of(p, ents, nations), "kind": kind, "given": g, "family": f,
                     "card": p["id"] in ents, "drawn": bool(p.get("keys"))})
    from atlas import pools as name_pools
    print(f"people {len(rows)}: {sum(r['card'] for r in rows)} with a card, {sum(r['drawn'] for r in rows)} drawn from the pools")
    print("name pools (world/names/pools):", ", ".join(f"{lang} {c.get('given', 0)}/{c.get('family', 0)}"
                                                      for lang, c in sorted(name_pools.summary().items())))
    for kind in ("zh", "trans"):
        R = [r for r in rows if r["kind"] == kind and r["family"] != "尊者"]
        g, f = collections.Counter(r["given"] for r in R), collections.Counter(r["family"] for r in R)
        print(f"\n[{kind}] {len(R)} people; given names {len(g)} (effective {effective(g):.0f}), family names {len(f)} (effective {effective(f):.0f})")
        for lab, c in (("given", g), ("family", f)):
            top = sum(v for _, v in c.most_common(50))
            print(f"  {lab}: top 50 cover {100 * top / len(R):.1f}%; commonest", ", ".join(f"{k} {v}" for k, v in c.most_common(12)))
    if args.states:
        print("\n[states] people | given (effective) | family (effective) | commonest family | commonest given")
        by = collections.defaultdict(list)
        for r in rows:
            by[r["state"]].append(r)
        for s, R in sorted(by.items(), key=lambda x: -len(x[1])):
            g, f = collections.Counter(r["given"] for r in R), collections.Counter(r["family"] for r in R)
            print(f"  {name(s)} {len(R)} | {len(g)} ({effective(g):.0f}) | {len(f)} ({effective(f):.0f}) | "
                  f"{', '.join(f'{k} {v}' for k, v in f.most_common(3))} | {', '.join(f'{k} {v}' for k, v in g.most_common(3))}")
    words = collections.defaultdict(collections.Counter)
    for p in reg:
        zs, es = p["zh"].split("·"), p["en"].split()
        if len(zs) == len(es) > 1:
            for z, e in zip(zs, es):
                words[e][z] += 1
    multi = {e: c for e, c in words.items() if len(c) > 1}
    print(f"\n[spelling] {len(multi)} of {len(words)} romanized words have more than one Chinese spelling "
          f"({sum(sum(c.values()) - c.most_common(1)[0][1] for c in multi.values())} uses differ from the commonest)")
    for e, c in sorted(multi.items(), key=lambda x: -sum(x[1].values()))[: None if args.spelling else 10]:
        print("  ", e, ", ".join(f"{k} {v}" for k, v in c.most_common()))
    if args.json:
        json.dump({"rows": rows, "spelling": {e: dict(c) for e, c in multi.items()}}, open(args.json, "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main()
