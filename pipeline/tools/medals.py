"""Pictures of the orders and decorations (M221), drawn on this machine with the same local model as the portraits.

    .venv/bin/python pipeline/tools/medals.py prompts [ord_…]     # print the prompts
    .venv/bin/python pipeline/tools/medals.py make [ord_…]        # draw the missing ones (all, or those given)

Each order's `image` line in world/people/orders/ describes its highest grade; the shared photographic style comes from
world/people/looks.yaml (`_medal_style`). One square 768×768 file per order, public/orders/<id>.webp, for the card and
the large view; the PNG masters stay in $PORTRAIT_GEN/medal-masters (default ~/.portrait-gen). Seeds follow the id, so
a redraw gives the same picture until the description changes. `make` writes each picture's recipe as it draws it
(world/registry/pictures/medals.yaml, atlas/pictures.py, M316); `make <id>` draws a stale one again."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas import pictures  # noqa: E402
from atlas.world import World  # noqa: E402
from imagegen import GEN, draw  # noqa: E402

WEB = ROOT / "public" / "orders"


def prompt(i: dict) -> str:
    """The prompt, from the medal's inputs (atlas/pictures.py scene_inputs) and nothing else."""
    return f"{i['style']} {i['image']}"


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in ("prompts", "make"):  # a typo must not start drawing every medal
        sys.exit(__doc__)
    cmd, only = sys.argv[1], set(sys.argv[2:])
    js = [{"id": oid, "prompt": prompt(i), "inputs": i} for oid, i in pictures.described("medals", World(), {})[0].items() if not only or oid in only]
    if cmd == "prompts":
        for j in js:
            print(j["id"], j["prompt"], sep=": ", end="\n\n")
        return
    draw("medals", js, GEN / "medal-masters", WEB, (768, 768), only)


if __name__ == "__main__":
    main()
