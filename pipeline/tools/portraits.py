"""Portraits for person cards (M216), drawn on this machine by the local image model (Z-Image-Turbo through mflux).

    python pipeline/tools/portraits.py prompts [id …]     # print each person's prompt
    python pipeline/tools/portraits.py make [--state <id>] [id …]   # draw the missing ones

A prompt is the fixed house style, the person's age and sex, the look of their state (world/people/looks.yaml) or,
for someone born abroad, the ethnicity on their card, and the dress of their role (military, clergy, judge, monarch
or civilian). The seed comes from the person's id, so a portrait is redrawn the same; a person listed in
world/people/portrait-takes.yaml with take n > 1 gets a fresh seed and fresh pose, light and background picks (a retake
of a portrait that came out too like another's), and `make` redraws it. Masters (768×1024 PNG) stay in
the generator's folder, outside the repository; the site gets public/portraits/<id>.webp at the same 768×1024 (one file for the card and the large view), which the build
links on the card. The generator lives in $PORTRAIT_GEN (default ~/.portrait-gen: a venv with mflux, and batch.py)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas import people as P  # noqa: E402
from atlas.world import World  # noqa: E402

GEN = Path(os.environ.get("PORTRAIT_GEN", Path.home() / ".portrait-gen"))
WEB = ROOT / "public" / "portraits"
LOOKS = ROOT / "world" / "people" / "looks.yaml"  # the house style (_style) and each state's look and dress
JUDGES = ("judge", "chief_justice")
TAKES = ROOT / "world" / "people" / "portrait-takes.yaml"  # id → take number, for retakes
NAVAL = re.compile(r"Admiral|Commodore")
# M282: words in a card's own look that settle skin or hair, where the state's list of alternatives must not speak first
SKIN = re.compile(r"\b(brown|dark|black|olive|bronze|copper|golden)[- ]skin|\b(African|Asian|Austronesian|Chinese|Latin American|South American|Mexican|Spanish|Southern European)\b", re.I)
FEATURES = re.compile(r"\b[A-Z][\w-]+(?: [A-Z]?[\w-]+){0,3} features\b")  # "Northern European features": the card says what the person looks like
HAIR = re.compile(r"\b(hair|curls|braids?|plait|bald|shaved head|crop|bob|bun|undercut|fringe|chignon)\b", re.I)
BROAD = {"east asian", "white", "black", "latina", "latino", "han chinese", "chinese"}


def key(pid: str, takes: dict[str, int]) -> str:
    """What the seed and the picks hash: the id, or the id and its take for a retake."""
    n = takes.get(pid, 1)
    return pid if n <= 1 else f"{pid}#{n}"


def uniform(roles: list[dict], ents: dict) -> str | None:
    """M229: the uniform of the force a commander leads, or of the nearest force above it that gives one; M248: the
    same for the force's other officers, where their card gives them a rank (a civilian on the staff wears none)."""
    for r in roles:
        f = ents.get(r["at"]) if r.get("role") in ("commander", "staff") else None
        while f and f.get("kind") == "force":
            if (u := (f["force"].get("uniform") or {}).get("prompt")):
                return u
            f = ents.get(f["force"].get("parent") or "")
    return None


def prompt(card: dict, roles: list[dict], looks: dict, takes: dict[str, int] | None = None, ents: dict | None = None) -> str:
    born = int(card["born"]["date"][:4])
    age = (int(card["died"]["date"][:4]) if card.get("died") else P.NOW) - born
    sex = "woman" if card.get("sex") == "f" else "man"
    st = looks.get(card.get("state"), {})
    eth = (card.get("ethnicity") or {}).get("en", "")
    # a card that names a broad ethnicity (someone born abroad, or of a minority) is drawn as that, not as the state's look
    own = not card["born"].get("place") or eth.lower() in BROAD
    look = eth if own else st.get("look") or eth
    mine = card["look"] if isinstance(card.get("look"), str) else ""
    if FEATURES.search(mine):  # M286: whatever the state; its list of alternatives would be drawn before the card's own
        look = ""
    elif st.get("base") and eth.lower() not in BROAD:  # a state of several peoples whose cards describe each person (M282)
        descent = next((v for k, v in (looks.get("_descent") or {}).items() if k in eth), "")
        if descent:
            look = descent
        elif SKIN.search(mine):
            look = "dark-haired Southern European features" if "olive" in mine else "mixed-heritage features"
        elif HAIR.search(mine):
            look = st["base"]  # features and skin only: the hair is the card's
    dress = st.get("dress") or {}
    kinds = {r["role"] for r in roles}
    if card.get("monarch") and dress.get("monarch"):
        wear = dress["monarch"]
    elif card.get("rank"):
        wear = uniform(roles, ents or {}) or dress.get("military") or "military uniform with shoulder boards and ribbon bars"
        if dress.get("navy") and NAVAL.search((card.get("rank") or {}).get("en") or "") and not re.search("nav(al|y)", wear):
            wear = dress["navy"]  # a sailor on a joint staff keeps the sea service's uniform
        if (r := (card.get("rank") or {}).get("en")):
            wear += f", the rank insignia of a {r}"
    elif card.get("clergy") and dress.get("clergy"):
        wear = dress["clergy"]
    elif kinds & set(JUDGES):
        wear = dress.get("judge") or "dark judicial robe"
    else:
        wear = dress.get("default") or "dark suit"
    own_look = f", {card['look']}" if isinstance(card.get("look"), str) and card["look"].strip() else ""
    # headwear by the person's own faith, not by their state: a Muslim man's cap, a Muslim woman's headscarf
    faith = ((card.get("religion") or {}).get("en") or "").lower()
    if ("muslim" in faith or "islam" in faith) and "turban" not in wear and "cap" not in wear and "headscarf" not in wear:
        wear += ", a small embroidered round cap" if sex == "man" else ", a neat headscarf"
    v = looks.get("_vary") or {}
    kk = key(card["id"], takes or {})
    pick = lambda k: (lambda xs: xs[int(hashlib.sha1(f"{kk}:{k}".encode()).hexdigest()[:8], 16) % len(xs)] if xs else "")(v.get(k) or [])  # noqa: E731
    wear = wear.replace("dark suit", f"{pick('suit')} suit") if "dark suit" in wear else wear
    scene = ", ".join(x for x in (pick("pose"), pick("light"), pick("background"), pick("brush")) if x)
    face = pick("expression") or "calm composed expression"
    return f"{looks['_style']} {scene}. The sitter: a {age}-year-old {sex}{", " + look if look else ""}{own_look}, wearing {wear}, {face}."


def seed(pid: str, takes: dict[str, int] | None = None) -> int:
    return int(hashlib.sha1(key(pid, takes or {}).encode()).hexdigest()[:8], 16)


def load_takes() -> dict[str, int]:
    if not TAKES.exists():
        return {}
    raw = yaml.safe_load(TAKES.read_text(encoding="utf-8")) or {}
    return {str(k): int(v) for k, v in (raw.get("takes") or {}).items()}


def jobs(world: World, only: set[str], state: str | None) -> list[dict]:
    looks = yaml.safe_load(LOOKS.read_text(encoding="utf-8")) or {}
    takes = load_takes()
    ents = json.loads((ROOT / "public" / "data" / "entities.json").read_text(encoding="utf-8"))
    reg = {p["id"]: p for p in world.people}
    roles = P.roles(ents)
    out = []
    for c in world.person_cards:
        if (only and c["id"] not in only) or (state and c.get("state") != state) or not P._day((c.get("born") or {}).get("date")):
            continue
        rs = [r for r in roles.get(reg[c["id"]]["en"], []) if r["role"]]
        out.append({"id": c["id"], "zh": reg[c["id"]]["zh"], "prompt": prompt(c, rs, looks, takes, ents), "seed": seed(c["id"], takes),
                    "take": takes.get(c["id"], 1)})
    return out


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
        if j["take"] != drawn:
            (masters / f"{j['id']}.png").unlink(missing_ok=True)
            mark.write_text(str(j["take"]))
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump({"masters": str(GEN / "masters"), "web": str(WEB), "jobs": js}, f, ensure_ascii=False)
    subprocess.run([str(GEN / ".venv" / "bin" / "python"), str(GEN / "batch.py"), f.name], check=True)


if __name__ == "__main__":
    main()
