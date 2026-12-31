"""M318 (review S9), once: nobody joins a party before it was founded.

    .venv/bin/python pipeline/tools/migrations/m318_joins.py          # report: "N edits to make"
    .venv/bin/python pipeline/tools/migrations/m318_joins.py --write

The decisions are data (m318_joins.yaml): for a party whose founding year stands, every earlier join year in a
person's party line becomes the founding year (`set_year`); for a party that grew out of an older one without a
card, the line names the older party in words with the year the person joined it and links the party from the year
it was founded (`grew_out_of`). Only the party line of a card is touched, and only in the forms
docs/people-research.md gives it: 「[[pty_…]]（YYYY 年入党）」 / "[[pty_…]] (joined YYYY)" and
「YYYY–YYYY 年为[[pty_…]]党员」 / "a member of the [[pty_…]] YYYY–YYYY". A line in another form stops the script.

Each file is loaded before and after: only `party` of the cards the rule names may differ, or nothing is written.
On converted data it finds nothing to do. It prints file names and counts, never a card's text."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
CARDS = ROOT / "world" / "people" / "cards"
HERE = Path(__file__).resolve().parent
LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
LINE = re.compile(r'^    party: \{zh: "(?P<zh>(?:[^"\\]|\\.)*)", en: "(?P<en>(?:[^"\\]|\\.)*)"\}[ \t]*$', re.M)


def load(text: str):
    return yaml.load(text, Loader=LOADER)  # noqa: S506 (a safe loader)


def rewrite(zh: str, en: str, rules: dict) -> tuple[str, str]:
    for pid, year in (rules.get("set_year") or {}).items():
        early = lambda y: int(y) < year  # noqa: E731
        zh = re.sub(rf"(\[\[{pid}\]\]（)(\d{{4}})( 年(?:入党|入兄弟会|参与创党))", lambda m: m[1] + (str(year) if early(m[2]) else m[2]) + m[3], zh)
        zh = re.sub(rf"(\d{{4}})(–\d{{4}} 年为\[\[{pid}\]\])", lambda m: (str(year) if early(m[1]) else m[1]) + m[2], zh)
        en = re.sub(rf"(\[\[{pid}\]\] \((?:joined(?: the Brotherhood)?(?: in)?|a founder,) )(\d{{4}})", lambda m: m[1] + (str(year) if early(m[2]) else m[2]), en)
        en = re.sub(rf"(\[\[{pid}\]\] )(\d{{4}})(–\d{{4}})", lambda m: m[1] + (str(year) if early(m[2]) else m[2]) + m[3], en)
    for pid, was in (rules.get("grew_out_of") or {}).items():
        since, said = was["since"], was.get("said") or {"zh": "入党", "moved": "转入"}
        zh = re.sub(rf"\[\[{pid}\]\]（(\d{{4}}) 年{said['zh']}）",
                    lambda m: m[0] if int(m[1]) >= since else f"{was['zh']}（{m[1]} 年{said['zh']}），{since} 年{said['moved']}[[{pid}]]", zh)
        if "said" in was:  # the English keeps its own words for the act: "(a member since his profession in 2007)"
            en = re.sub(rf"\[\[{pid}\]\] \(a member (?:since|from) ([^()]*?)(\d{{4}})\)",
                        lambda m: m[0] if int(m[2]) >= since else f"A member of {was['en']} from {m[1]}{m[2]}; in the [[{pid}]] since {since}", en)
        else:
            en = re.sub(rf"\[\[{pid}\]\] \(joined (\d{{4}})\)", lambda m: m[0] if int(m[1]) >= since else f"{was['en']} (joined {m[1]}); in the [[{pid}]] since {since}", en)
    return zh, en


def main() -> None:
    write = "--write" in sys.argv
    rules = load((HERE / "m318_joins.yaml").read_text(encoding="utf-8"))
    total = 0
    for path in sorted(CARDS.glob("*.yaml")):
        old = path.read_text(encoding="utf-8")
        n = 0

        def one(m: re.Match) -> str:
            nonlocal n
            zh, en = rewrite(m["zh"], m["en"], rules)
            if (zh, en) == (m["zh"], m["en"]):
                return m[0]
            if (zh == m["zh"]) != (en == m["en"]):
                sys.exit(f"{path.name}: a party line would change in one language only (it is not in the stated form); nothing written")
            n += 1
            return f'    party: {{zh: "{zh}", en: "{en}"}}'

        new = LINE.sub(one, old)
        if not n:
            continue
        was, now = load(old), load(new)
        strip = lambda doc: [{k: v for k, v in c.items() if k != "party"} for c in doc["cards"]]  # noqa: E731
        if strip(was) != strip(now) or sum(a.get("party") != b.get("party") for a, b in zip(was["cards"], now["cards"])) != n:
            sys.exit(f"{path.name}: the edited file would differ in more than the party lines the rules name; nothing written")
        if write:
            path.write_text(new, encoding="utf-8")
        total += n
        print(f"  {n:4d}  party lines in {path.name}")
    print(f"{total} edits {'made' if write else 'to make'}")


if __name__ == "__main__":
    main()
