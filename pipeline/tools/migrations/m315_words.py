"""M315, once: words that named a state where they stood for something else are renamed in the data.

The code check (atlas/codecheck.py) refuses a state's name in code in any form, an inflection included, so the
values the code tests may not be one. Three of the data's own words were:

- a person's name form `chinese` (family name first, no dot) is `family_first` (world/names/profiles.yaml);
- the numeral style `chinese` of a force's insignia is `hanzi` (world/registry/insignia.yaml);
- a profile's `zh_heng: true` and `haydar: true` (every name in one language comes from one layer of the pools) are
  one key that says which layer, `state_layer: {<language>: {layer, tags?, uncarded?}}`: the layers bear a state's and
  a unit's names, and are data now, where the code named them.

    .venv/bin/python pipeline/tools/migrations/m315_words.py          # report
    .venv/bin/python pipeline/tools/migrations/m315_words.py --write

On converted data it finds nothing to do."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m313_lib import ROOT, WORLD  # noqa: E402

# (file, pattern of the old writing, the new writing): each on its own line of the file, as the sources write them
EDITS = [
    ("names/profiles.yaml", r"\bform: chinese\b", "form: family_first"),
    ("names/profiles.yaml", r"^(\s+)zh_heng: true\b", r"\1state_layer: {zh: {layer: heng, tags: [heng], uncarded: true}}"),
    ("names/profiles.yaml", r"^(\s+)haydar: true\b", r"\1state_layer: {art-x-vanian: {layer: haydar}}"),
    ("registry/insignia.yaml", r"\bnumerals: chinese\b", "numerals: hanzi"),
    ("registry/insignia.yaml", r"roman, arabic or chinese,", "roman, arabic or hanzi (Chinese numerals),"),
]


def renamed(o):
    """The data as the new writing gives it."""
    if isinstance(o, dict):
        out = {}
        for k, v in o.items():
            if k == "form" and v == "chinese":
                out[k] = "family_first"
            elif k == "numerals" and v == "chinese":
                out[k] = "hanzi"
            elif k == "zh_heng" and v is True:
                out["state_layer"] = {"zh": {"layer": "heng", "tags": ["heng"], "uncarded": True}}
            elif k == "haydar" and v is True:
                out["state_layer"] = {"art-x-vanian": {"layer": "haydar"}}
            else:
                out[k] = renamed(v)
        return out
    return [renamed(v) for v in o] if isinstance(o, list) else o


def main() -> None:
    write, total = "--write" in sys.argv, 0
    for rel in sorted({f for f, _a, _b in EDITS}):
        path = WORLD / rel
        old = path.read_text(encoding="utf-8")
        new, n = old, 0
        for f, pat, rep in EDITS:
            if f == rel:
                new, k = re.subn(pat, rep, new, flags=re.M)
                n += k
        if not n:
            continue
        if yaml.safe_load(new) != renamed(yaml.safe_load(old)):
            sys.exit(f"{path.relative_to(ROOT)}: the edited file would not hold what the migration means; nothing written")
        print(f"{path.relative_to(ROOT)}: {n}")
        total += n
        if write:
            path.write_text(new, encoding="utf-8")
    print(f"{total} {'edits made' if write else 'edits to make (run with --write)'}")


if __name__ == "__main__":
    main()
