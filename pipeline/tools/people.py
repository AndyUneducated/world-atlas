"""The person registry, world/people/registry.yaml (M203): every officeholder's permanent id and frozen name.

    python pipeline/tools/people.py freeze   # register everyone the last build drew or named who is not registered yet
    python pipeline/tools/people.py check    # list who is not registered, without writing

A drawn person (a minister, a judge, a mayor …) is registered under the draw keys that give that name, and from then on
the build takes the name from here instead of drawing it, so that nothing added later renames anyone. A person written
in the data (a party leader, a head of state, a named officeholder) is registered by name (written: true). freeze runs
`build.py --text` to collect the drawn names; it never changes a registered person's id or name."""
from __future__ import annotations

import json
import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas.people import named_people  # noqa: E402
from atlas.world import B32  # noqa: E402

REGISTRY = ROOT / "world" / "people" / "registry.yaml"
ENTITIES = ROOT / "public" / "data" / "entities.json"
HEADER = """# Person registry (M203): every officeholder's permanent id (per_…) and frozen name. Written by
# `python pipeline/tools/people.py freeze`; the build takes a drawn person's name from here by its draw keys (keys:),
# and a person written in the data is listed by name (written: true). Never change an id; a rename changes zh/en here.
"""


def load() -> list[dict]:
    return (yaml.safe_load(REGISTRY.read_text(encoding="utf-8")) or {}).get("people") or [] if REGISTRY.exists() else []


def drawn_names() -> dict[str, dict]:
    with tempfile.TemporaryDirectory() as tmp:
        dump = Path(tmp) / "drawn.json"
        subprocess.run([sys.executable, str(ROOT / "pipeline" / "build.py"), "--text"], check=True,
                       env={**os.environ, "ATLAS_DUMP_NAMES": str(dump)}, stdout=subprocess.DEVNULL)
        return json.loads(dump.read_text(encoding="utf-8"))


def mint(taken: set[str]) -> str:
    while True:
        pid = "per_" + "".join(secrets.choice(B32) for _ in range(6))
        if pid not in taken:
            taken.add(pid)
            return pid


def merge(people: list[dict], drawn: dict[str, dict], named: dict[str, dict]) -> tuple[list[dict], int]:
    by_en = {p["en"]: p for p in people}
    keyed = {k for p in people for k in p.get("keys", [])}
    ids = {p["id"] for p in people}
    added = 0
    for key, n in drawn.items():
        if key in keyed:
            continue
        p = by_en.get(n["en"])
        if p is None:
            p = by_en[n["en"]] = {"id": mint(ids), "zh": n["zh"], "en": n["en"], "keys": []}
            people.append(p)
            added += 1
        p.setdefault("keys", []).append(key)
        p.pop("written", None)
    for en, n in named.items():
        if en not in by_en:
            p = by_en[en] = {"id": mint(ids), "zh": n["zh"], "en": en, "written": True}
            people.append(p)
            added += 1
    return people, added


def write(people: list[dict]) -> None:
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    lines = [HEADER, "people:\n"]
    for p in people:
        lines.append("  - " + yaml.safe_dump(p, allow_unicode=True, default_flow_style=True, width=100000, sort_keys=False).strip() + "\n")
    text = "".join(lines)
    assert (yaml.safe_load(text) or {}).get("people") == people, "registry does not read back as written"
    tmp = REGISTRY.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(REGISTRY)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd not in ("freeze", "check"):
        sys.exit(__doc__)
    drawn = drawn_names()
    named = named_people(json.loads(ENTITIES.read_text(encoding="utf-8")))
    people, added = merge(load(), drawn, named)
    if cmd == "check":
        print(f"{added} people not registered" if added else "every person is registered")
        sys.exit(1 if added else 0)
    if added:
        write(people)
    print(f"registry: {len(people)} people, {added} added")


if __name__ == "__main__":
    main()
