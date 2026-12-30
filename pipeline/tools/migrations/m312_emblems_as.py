"""M312, once: every first-level unit with emblems says what it calls them (`emblems_as`).

A territory's or province's card heads its flower and bird 区花, 州花 or 省花. Until M312 the site worked the word out
in code: 州 for a unit of the United States (by the country's id), 省 where the unit's title was the word 省, 区
otherwise. That is a state's own usage, so it is data: each unit with `symbols` now carries
`emblems_as: {zh: 区, en: Territorial}`, world.py requires it, and the site reads it (src/lib/read: emblemsAs). This
script wrote the 24 values by the old rule, once.

    .venv/bin/python pipeline/tools/migrations/m312_emblems_as.py          # report
    .venv/bin/python pipeline/tools/migrations/m312_emblems_as.py --write  # edit world/divisions/*.yaml

One line is added before the unit's `symbols:` line. Before a file is written it is loaded both ways and compared:
the same records, with that one key added.
"""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
DIVISIONS = ROOT / "world" / "divisions"
REGISTRY = {"country:US": ("州", "State")}  # the old rule's one country; every other territory was 区 / Territorial


def word(d: dict) -> tuple[str, str]:
    if "title" in d:
        return ("省", "Provincial") if d["title"]["zh"] == "省" else ("区", "Regional")
    return REGISTRY.get(d.get("parent"), ("区", "Territorial"))


def main() -> None:
    write = "--write" in sys.argv
    total = 0
    for path in sorted(DIVISIONS.glob("*.yaml")):
        old = path.read_text(encoding="utf-8")
        before = yaml.safe_load(old) or {}
        units = {d["id"]: d for d in before.get("divisions") or [] if d.get("subtype") == "dependency" and "symbols" in d and "emblems_as" not in d}
        if not units:
            continue
        lines, cur, n = old.split("\n"), None, 0
        for i, line in enumerate(lines):
            if m := re.match(r"^\s*- id: (\S+)\s*$", line):
                cur = m.group(1)
            elif cur in units and (m := re.match(r"^(\s+)symbols:", line)):
                zh, en = word(units[cur])
                lines[i] = f'{m.group(1)}emblems_as: {{"zh": "{zh}", "en": "{en}"}}\n{line}'
                cur, n = None, n + 1
        new = "\n".join(lines)
        after = yaml.safe_load(new) or {}
        want = [{**d, "emblems_as": dict(zip(("zh", "en"), word(d)))} if d["id"] in units else d for d in before["divisions"]]
        if n != len(units) or after.get("divisions") != want or {k: v for k, v in after.items() if k != "divisions"} != {k: v for k, v in before.items() if k != "divisions"}:
            sys.exit(f"{path.name}: the edited file would not hold the same records; nothing written")
        total += n
        print(f"{path.name}: {n}")
        if write:
            path.write_text(new, encoding="utf-8")
    print(f"{total} units {'given emblems_as' if write else 'to edit (run with --write)'}")


if __name__ == "__main__":
    main()
