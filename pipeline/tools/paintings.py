"""Oil paintings of the wars and conflicts (M269), drawn on this machine with the same local model as the portraits.

    .venv/bin/python pipeline/tools/paintings.py prompts [id …]     # print the prompts (conflicts and wonders)
    .venv/bin/python pipeline/tools/paintings.py make [id …]        # draw the missing ones (all, or those given)

Each conflict's `painting` line in world/conflicts.yaml describes its scene; the shared style comes from
world/people/looks.yaml (`_painting_style`). The wonders (M308) are painted the same way: world/wonders.yaml gives their
own `style` and, under `paintings`, a scene for each wonder's id; their files are public/wonders/<id>.webp. One 1024×768 file per conflict, public/conflicts/<id>.webp, for the card
and the large view; the PNG masters stay in $PORTRAIT_GEN/painting-masters (default ~/.portrait-gen). Seeds follow the
id, so a redraw gives the same picture until the description changes. `make` writes each picture's recipe as it draws
it (world/registry/pictures/paintings.yaml, atlas/pictures.py, M316); `make <id>` draws a stale one again."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas import pictures  # noqa: E402
from atlas.world import World  # noqa: E402
from imagegen import GEN, draw  # noqa: E402


def prompt(i: dict) -> str:
    """The prompt, from the painting's inputs (atlas/pictures.py scene_inputs) and nothing else."""
    return f"{i['style']} {i['scene']}"


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in ("prompts", "make"):
        sys.exit(__doc__)
    cmd, only = sys.argv[1], set(sys.argv[2:])
    world = World()
    js = [{"id": pid, "prompt": prompt(i), "inputs": i} for pid, i in pictures.described("paintings", world, {})[0].items() if not only or pid in only]
    if cmd == "prompts":
        for j in js:
            print(j["id"], j["prompt"], sep=": ", end="\n\n")
        return
    wonders = pictures.wonder_scenes(world)["paintings"]
    for folder, mine in (("conflicts", [j for j in js if j["id"] not in wonders]), ("wonders", [j for j in js if j["id"] in wonders])):
        draw("paintings", mine, GEN / "painting-masters", ROOT / "public" / folder, (1024, 768), only)


if __name__ == "__main__":
    main()
