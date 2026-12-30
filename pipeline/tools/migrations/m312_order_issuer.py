"""M312, once: an order's source record names who awards it as `issuer`, not `state`.

Until M312 the key was `state`, and so was the built field, though eight orders are awarded by a union of states and
one by a province. `state` now means one thing on every card, the state or territory it belongs to, which the build
works out (pipeline/atlas/belong.py); who awards an order is `issuer`, in the sources and in the built data alike.

    .venv/bin/python pipeline/tools/migrations/m312_order_issuer.py          # report
    .venv/bin/python pipeline/tools/migrations/m312_order_issuer.py --write  # edit world/people/orders/*.yaml

Only the key's own line is touched (an entry's `state:` at the indent of its other keys). Before a file is written
its orders are loaded both ways and compared: the same records, with that one key renamed.
"""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
ORDERS = ROOT / "world" / "people" / "orders"
KEY = re.compile(r"^(    )state:( )", re.M)


def main() -> None:
    write = "--write" in sys.argv
    total = 0
    for path in sorted(ORDERS.glob("*.yaml")):
        old = path.read_text(encoding="utf-8")
        new, n = KEY.subn(r"\1issuer:\2", old)
        before = (yaml.safe_load(old) or {}).get("orders") or []
        after = (yaml.safe_load(new) or {}).get("orders") or []
        want = [{("issuer" if k == "state" else k): v for k, v in o.items()} for o in before]
        if after != want or n != sum("state" in o for o in before):
            sys.exit(f"{path.name}: the renamed file would not hold the same orders; nothing written")
        total += n
        if n:
            print(f"{path.name}: {n}")
            if write:
                path.write_text(new, encoding="utf-8")
    print(f"{total} orders {'renamed' if write else 'to rename (run with --write)'}")


if __name__ == "__main__":
    main()
