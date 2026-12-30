"""Oil paintings of the wars and conflicts (M269), drawn on this machine with the same local model as the portraits.

    .venv/bin/python pipeline/tools/paintings.py prompts [id …]     # print the prompts (conflicts and wonders)
    .venv/bin/python pipeline/tools/paintings.py make [id …]        # draw the missing ones (all, or those given)

Each conflict's `painting` line in world/conflicts.yaml describes its scene; the shared style comes from
world/people/looks.yaml (`_painting_style`). The wonders (M308) are painted the same way: world/wonders.yaml gives their
own `style` and, under `paintings`, a scene for each wonder's id; their files are public/wonders/<id>.webp. One 1024×768 file per conflict, public/conflicts/<id>.webp, for the card
and the large view; the PNG masters stay in $PORTRAIT_GEN/painting-masters (default ~/.portrait-gen). Seeds follow the
id, so a redraw gives the same picture until the description changes; to redraw one, delete its master."""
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
WEB = ROOT / "public" / "conflicts"


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in ("prompts", "make"):
        sys.exit(__doc__)
    cmd, only = sys.argv[1], set(sys.argv[2:])
    seed = lambda i: int(hashlib.sha1(i.encode()).hexdigest()[:8], 16)
    style = yaml.safe_load((ROOT / "world" / "people" / "looks.yaml").read_text(encoding="utf-8"))["_painting_style"]
    items = (yaml.safe_load((ROOT / "world" / "conflicts.yaml").read_text(encoding="utf-8")) or {}).get("conflicts") or []
    wars = [{"id": c["id"], "prompt": f"{style} {c['painting'].strip()}", "seed": seed(c["id"])}
            for c in items if isinstance(c.get("painting"), str) and c["painting"].strip() and (not only or c["id"] in only)]
    # M308: the wonders, their scenes and their own style in world/wonders.yaml
    wf = ROOT / "world" / "wonders.yaml"
    wdoc = (yaml.safe_load(wf.read_text(encoding="utf-8")) or {}) if wf.exists() else {}
    if wdoc.get("paintings") and not isinstance(wdoc.get("style"), str):
        sys.exit("world/wonders.yaml: paintings need a style line")
    wonders = [{"id": i, "prompt": f"{wdoc['style']} {p.strip()}", "seed": seed(i)}
               for i, p in (wdoc.get("paintings") or {}).items() if isinstance(p, str) and p.strip() and (not only or i in only)]
    if cmd == "prompts":
        for j in wars + wonders:
            print(j["id"], j["prompt"], sep=": ", end="\n\n")
        return
    for js, web in ((wars, WEB), (wonders, ROOT / "public" / "wonders")):
        if not js:
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump({"masters": str(GEN / "painting-masters"), "web": str(web), "size": [1024, 768], "jobs": js}, f, ensure_ascii=False)
        try:
            subprocess.run([str(GEN / ".venv" / "bin" / "python"), str(GEN / "batch.py"), f.name], check=True)
        finally:
            os.unlink(f.name)


if __name__ == "__main__":
    main()
