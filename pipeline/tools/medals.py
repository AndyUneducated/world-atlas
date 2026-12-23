"""Pictures of the orders and decorations (M221), drawn on this machine with the same local model as the portraits.

    .venv/bin/python pipeline/tools/medals.py prompts [ord_…]     # print the prompts
    .venv/bin/python pipeline/tools/medals.py make [ord_…]        # draw the missing ones (all, or those given)

Each order's `image` line in world/people/orders/ describes its highest grade; the shared photographic style comes from
world/people/looks.yaml (`_medal_style`). One square 768×768 file per order, public/orders/<id>.webp, for the card and
the large view; the PNG masters stay in $PORTRAIT_GEN/medal-masters (default ~/.portrait-gen). Seeds follow the id, so
a redraw gives the same picture until the description changes."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
GEN = Path(os.environ.get("PORTRAIT_GEN", Path.home() / ".portrait-gen"))
WEB = ROOT / "public" / "orders"


def orders() -> list[dict]:
    return [o for p in sorted((ROOT / "world" / "people" / "orders").glob("*.yaml"))
            for o in (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("orders") or []]


def prompt(o: dict, style: str) -> str:
    return f"{style} {o['image'].strip()}"


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in ("prompts", "make"):  # a typo must not start drawing every medal
        sys.exit(__doc__)
    cmd, only = sys.argv[1], set(sys.argv[2:])
    style = yaml.safe_load((ROOT / "world" / "people" / "looks.yaml").read_text(encoding="utf-8"))["_medal_style"]
    js = [{"id": o["id"], "prompt": prompt(o, style), "seed": int(hashlib.sha1(o["id"].encode()).hexdigest()[:8], 16)}
          for o in orders() if o.get("image") and (not only or o["id"] in only)]
    if cmd == "prompts":
        for j in js:
            print(j["id"], j["prompt"], sep=": ", end="\n\n")
        return
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump({"masters": str(GEN / "medal-masters"), "web": str(WEB), "size": [768, 768], "jobs": js}, f, ensure_ascii=False)
    subprocess.run([str(GEN / ".venv" / "bin" / "python"), str(GEN / "batch.py"), f.name], check=True)


if __name__ == "__main__":
    main()
