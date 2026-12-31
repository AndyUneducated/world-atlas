"""Check the name pools (world/names/pools/*.yaml) and count their names.

    python pipeline/tools/pools.py check [files…]   # every problem, exit 1 if any
    python pipeline/tools/pools.py count            # names per language and part
    python pipeline/tools/pools.py spell <language> Rakoto Volana:f …   # the Chinese spelling of words of a language spelled by rule
                                                                        # (world/names/languages.yaml zh_spelling)
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from atlas import languages, pools  # noqa: E402
from atlas.translit import SPELLERS  # noqa: E402


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    cmd, args = (sys.argv[1] if len(sys.argv) > 1 else "check"), sys.argv[2:]
    if cmd == "check":
        errs = pools.errors([Path(a).resolve() for a in args] or None)
        for e in errs:
            print(e)
        print(f"{len(errs)} problems")
        sys.exit(1 if errs else 0)
    if cmd == "count":
        for lang, c in sorted(pools.summary().items()):
            print(lang, ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
        return
    if cmd == "spell" and args and (rule := languages.row(args[0])["zh_spelling"]):
        for a in args[1:]:
            w, _, sex = a.partition(":")
            print(w, SPELLERS[rule](w, sex or "u"))
        return
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
