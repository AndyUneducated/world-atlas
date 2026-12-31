"""Portraits of one state that came out too alike (docs/people-research.md, 肖像相似度), and their retakes.

    python pipeline/tools/likeness.py                     # every state: the pairs above the cut, most alike first
    python pipeline/tools/likeness.py --state div_xxxxxx  # one state
    python pipeline/tools/likeness.py --new ids.txt       # only pairs with one of these ids (the portraits just drawn)
    python pipeline/tools/likeness.py --new ids.txt --bump   # and give one of each pair its next take

Two portraits are compared as small colour thumbnails (24×32, cosine similarity): composition, pose and light, not
the face. --bump writes world/people/portrait-takes.yaml (take n+1 for the newer portrait of each pair: the one in
--new, else the second); `pipeline/tools/portraits.py make <ids>` then draws them again. The people on the private
list (pipeline/tools/private_ids.py, or the file given with --exclude) are never opened or compared.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from tools import private_ids  # noqa: E402

PORTRAITS = ROOT / "public" / "portraits"
TAKES = ROOT / "world" / "people" / "portrait-takes.yaml"
CUT = 0.85  # above this two portraits read as the same picture at card size


def vector(path: Path) -> np.ndarray:
    a = np.asarray(Image.open(path).convert("RGB").resize((24, 32)), dtype=float).ravel()
    a = (a - a.mean()) / (a.std() + 1e-6)
    return a / np.linalg.norm(a)


def pairs(states: dict[str, str], cut: float) -> list[tuple[float, str, str, str]]:
    """(similarity, id, id, state) for every two portraits of one state above the cut, most alike first."""
    by_state: dict[str, list[str]] = {}
    for pid, sid in states.items():
        by_state.setdefault(sid, []).append(pid)
    out = []
    for sid, ids in by_state.items():
        ids = sorted(ids)
        sim = np.stack([vector(PORTRAITS / f"{i}.webp") for i in ids])
        sim = sim @ sim.T
        out += [(float(sim[a, b]), ids[a], ids[b], sid) for a in range(len(ids)) for b in range(a + 1, len(ids)) if sim[a, b] > cut]
    return sorted(out, reverse=True)


def bump(ids: list[str]) -> None:
    """Take n+1 for each id in portrait-takes.yaml: its own line changed, or a line added at the end."""
    text = TAKES.read_text(encoding="utf-8")
    for pid in ids:
        text, n = re.subn(rf"^(  {pid}: )(\d+)$", lambda m: f"{m[1]}{int(m[2]) + 1}", text, flags=re.M)
        if not n:
            text = text.rstrip("\n") + f"\n  {pid}: 2\n"
    TAKES.write_text(text, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--state", help="only this state's portraits")
    ap.add_argument("--new", type=Path, help="a file of ids, one per line: only pairs with one of them")
    ap.add_argument("--cut", type=float, default=CUT)
    ap.add_argument("--exclude", type=Path, help="a file of ids never opened, in place of the private list")
    ap.add_argument(private_ids.FLAG, action="store_true", help=private_ids.FLAG_HELP)
    ap.add_argument("--bump", action="store_true", help="give one portrait of each pair its next take")
    args = ap.parse_args()
    skip = private_ids.read(args.exclude)
    new = set(args.new.read_text().split()) if args.new else set()
    ents = json.loads((ROOT / "public" / "data" / "entities.json").read_text(encoding="utf-8"))
    states = {i: e["state"] for i, e in ents.items() if e.get("kind") == "person" and i not in skip and e.get("state")
              and (not args.state or e["state"] == args.state) and (PORTRAITS / f"{i}.webp").exists()}
    found = [p for p in pairs(states, args.cut) if not new or p[1] in new or p[2] in new]
    retake: list[str] = []
    for sim, a, b, sid in found:
        print(f"{sim:.3f}  {a} {ents[a]['names']['zh']}  ~  {b} {ents[b]['names']['zh']}  ({ents[sid]['names']['zh']})")
        if a not in retake and b not in retake:  # one retake settles every pair it is in
            retake.append(a if a in new and b not in new else b)
    print(f"{len(states)} portraits, {len(found)} pairs above {args.cut}, {len(retake)} to retake")
    if args.bump and retake:
        bump(retake)
        print("takes raised in world/people/portrait-takes.yaml; draw them again:\n  python pipeline/tools/portraits.py make " + " ".join(retake))


if __name__ == "__main__":
    main()
