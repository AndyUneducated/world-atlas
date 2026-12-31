"""M316, once: a generated metro line's text takes tokens and `records` like any card's.

A metro line is drawn by its region from world/generator/<region>.yaml `metro.cities[].lines[]`; that record is the
source record of its card's text (World.generated_text), copied in the cards stage. Until M316 the text was part of
the region's build (a text edit rebuilt the region, and --text did not carry it), its figures were typed and its one
record, the world's shortest metro line, was read out of the prose by a check of its own (cardcheck). This script
writes the 46 lines' texts the way every other card's are written:

- the length each text types (zh 全长[约] N 公里, and the same N km in its en) becomes {{stats.length_km~step}}, the
  step that of the typed figure (0.1, or 1 for a whole number);
- the record: `records: [{record: shortest_metro, scope: world}]` on the one line whose text claims it, and the claim
  a {{record:…}} token there and a {{<id>.record:…}} token on the two division cards that repeat it.

Text is edited in place, line by line; no file is loaded and dumped. The old wordings are only here.

    .venv/bin/python pipeline/tools/migrations/m316_metro.py          # report
    .venv/bin/python pipeline/tools/migrations/m316_metro.py --write

On converted data it finds nothing to do."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas.common import metro_line_id  # noqa: E402
from atlas.world import World, load_yaml  # noqa: E402

ZH_LENGTH = re.compile(r"(全长(?:约)? ?)(\d+(?:\.\d+)?)( ?公里)")
# the claim as the texts word it; "the second-shortest metro line in the world" is another line's and no claim
CLAIM = {"zh": re.compile(r"世界上最短的地铁线"), "en": re.compile(r"(?<!second-)shortest metro line in the world")}
TOKEN = {"zh": "{{%srecord:shortest_metro@world:on}}", "en": "{{%srecord:shortest_metro@world}}"}


def main() -> None:
    write = "--write" in sys.argv[1:]
    world, edits = World(), 0
    holder = None
    for path in sorted((ROOT / "world" / "generator").glob("*.yaml")):
        doc = load_yaml(path.read_text(encoding="utf-8")) or {}
        lines = path.read_text(encoding="utf-8").split("\n")
        changed = False
        for system in (doc.get("metro") or {}).get("cities") or []:
            for k, ln in enumerate(system.get("lines") or [], 1):
                notes = ln.get("notes")
                if not isinstance(notes, dict):
                    continue
                lid = metro_line_id(system["city"], k)
                # the two lines of the file that hold this text: `zh: "<its opening words>…` and the `en:` after it
                at = [i for i, raw in enumerate(lines) if raw.lstrip().startswith('zh: "' + notes["zh"][:12])]
                if len(at) != 1 or not lines[at[0] + 1].lstrip().startswith("en: "):
                    sys.exit(f"{path.name}: the text of metro line {k} of {system['city']} was not found as one zh line and its en line")
                zi, ei = at[0], at[0] + 1
                if m := ZH_LENGTH.search(lines[zi]):
                    n = m[2]
                    token = "{{stats.length_km~%s}}" % ("0.1" if "." in n else "1")
                    if not re.search(rf"(?<![\d.]){re.escape(n)} km", lines[ei]):
                        sys.exit(f"{path.name}: {lid}: the en text does not give the length {n} km the zh text gives")
                    lines[zi] = lines[zi][:m.start(2)] + token + lines[zi][m.end(2):]
                    lines[ei] = re.sub(rf"(?<![\d.]){re.escape(n)} km", token + " km", lines[ei], count=1)
                    edits += 2
                    changed = True
                if CLAIM["zh"].search(lines[zi]) or CLAIM["en"].search(lines[ei]) or any(r.get("record") == "shortest_metro" for r in ln.get("records") or []):
                    holder = lid
                    for i, lang in ((zi, "zh"), (ei, "en")):
                        if CLAIM[lang].search(lines[i]):
                            lines[i] = CLAIM[lang].sub(TOKEN[lang] % "", lines[i])
                            edits += 1
                            changed = True
                    if "records" not in ln:  # beside `notes:`, at its indent, above it
                        head = next(i for i in range(zi, -1, -1) if lines[i].strip() == "notes:")
                        lines.insert(head, lines[head][: len(lines[head]) - len(lines[head].lstrip())] + "records: [{record: shortest_metro, scope: world}]")
                        edits += 1
                        changed = True
        if changed and write:
            path.write_text("\n".join(lines), encoding="utf-8")
    # the cards that repeat the claim name its holder
    if holder:
        for folder in ("divisions", "places", "features", "transport"):
            for path in sorted((ROOT / "world" / folder).glob("*.yaml")):
                text = path.read_text(encoding="utf-8")
                new = text
                for lang in ("zh", "en"):
                    new = CLAIM[lang].sub(TOKEN[lang] % (holder + "."), new)
                if new != text:
                    edits += sum(len(c.findall(text)) for c in CLAIM.values())
                    if write:
                        path.write_text(new, encoding="utf-8")
    del world
    print(f"{edits} edits" + ("" if write or not edits else " (dry run; --write applies)"))


if __name__ == "__main__":
    main()
