"""Portraits for person cards (M216), drawn on this machine by the local image model (Z-Image-Turbo through mflux).

    python pipeline/tools/portraits.py prompts [id …]     # print each person's prompt
    python pipeline/tools/portraits.py make [--state <id>] [id …]   # draw the missing ones

A prompt is the fixed house style, the person's age and sex, the look of their state (world/people/looks.yaml) or,
for someone born abroad, the ethnicity on their card, and the dress of their role (military, clergy, judge, monarch
or civilian). The seed comes from the person's id, so a portrait is redrawn the same; a person listed in
world/people/portrait-takes.yaml with take n > 1 gets a fresh seed and fresh pose, light and background picks (a retake
of a portrait that came out too like another's), and `make` redraws it. What a prompt is made from is read in one
place, atlas/pictures.py (portrait_inputs), and `make` writes each portrait's recipe (world/registry/pictures/portraits.yaml,
M316) as it draws it; `make <id>` draws a stale one again. Masters (768×1024 PNG) stay in
the generator's folder, outside the repository; the site gets public/portraits/<id>.webp at the same 768×1024 (one file for the card and the large view), which the build
links on the card. The generator lives in $PORTRAIT_GEN (default ~/.portrait-gen: a venv with mflux, and batch.py)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas import pictures  # noqa: E402
from atlas.world import World  # noqa: E402
from imagegen import GEN, draw  # noqa: E402

WEB = ROOT / "public" / "portraits"


def prompt(i: dict) -> str:
    """The prompt, from the portrait's inputs (atlas/pictures.py portrait_inputs) and nothing else."""
    wear = i["dress"].replace("dark suit", f"{i['suit']} suit") if i["suit"] else i["dress"]
    wear += f", the rank insignia of a {i['rank']}" if i["rank"] else ""
    wear += f", {i['headwear']}" if i["headwear"] else ""
    scene = ", ".join(x for x in (i["pose"], i["light"], i["background"], i["brush"]) if x)
    looks = "".join(f", {x}" for x in (i["look"], i["own_look"]) if x)
    return f"{i['style']} {scene}. The sitter: a {i['age']}-year-old {i['sex']}{looks}, wearing {wear}, {i['expression']}."


def jobs(world: World, only: set[str], state: str | None) -> list[dict]:
    ents = json.loads((ROOT / "public" / "data" / "entities.json").read_text(encoding="utf-8"))
    states = {c["id"]: c.get("state") for c in world.person_cards}
    zh = {p["id"]: p["zh"] for p in world.people}
    return [{"id": pid, "zh": zh[pid], "prompt": prompt(i), "inputs": i} for pid, i in pictures.described("portraits", world, ents)[0].items()
            if (not only or pid in only) and (not state or states[pid] == state)]


def main():
    args = sys.argv[1:]
    if not args or args[0] not in ("prompts", "make"):
        sys.exit(__doc__)
    cmd, rest = args[0], args[1:]
    state = rest[rest.index("--state") + 1] if "--state" in rest else None
    only = {a for a in rest if a.startswith("per_")}
    js = jobs(World(), only, state)
    if cmd == "prompts":
        for j in js:
            print(f"{j['id']} {j['zh']}: {j['prompt']}\n")
        return
    # a master from another take than the takes file asks for: delete it so batch.py draws the asked-for take;
    # <id>.take records which take a master is
    masters = GEN / "masters"
    masters.mkdir(parents=True, exist_ok=True)
    for j in js:
        mark = masters / f"{j['id']}.take"
        txt = mark.read_text().strip() if mark.exists() else ""
        drawn = int(txt) if txt.isdigit() else 1
        if j["inputs"]["take"] != drawn:
            (masters / f"{j['id']}.png").unlink(missing_ok=True)
            mark.write_text(str(j["inputs"]["take"]))
    draw("portraits", js, masters, WEB, (768, 1024), only)


if __name__ == "__main__":
    main()
