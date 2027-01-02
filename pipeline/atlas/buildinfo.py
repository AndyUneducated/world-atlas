"""public/data/build.json: which build the data is (M326), so that a deployed site can be asked.

    commit   the commit the tree stood at, and `dirty` when tracked files differed from it
    system   what built it (Linux on CI and in the container, Darwin on a Mac)
    inputs   the key of what the map was made of (mapstage.inputs_key), as the build's own record has it
             (.cache/map/build-record.json): on a Linux build whose record is the committed one, the `inputs` of
             world/registry/linux-build.json
    files    the sha256 of every other file of public/data, as it stood when this was written

build.py writes it when the cards are written, and tiles.py again once it has packed the layers (the archive is new
and the manifest names it). scripts/live-check.py fetches the deployed one and compares it with this tree.

The map of a Mac and of Linux differ in their last digits (docs/platforms.md), so across the two systems only
`commit` and `inputs` are expected to be equal; the hashes are comparable between two builds of one system, and they
say whether the files a site serves are the ones its own build.json lists."""
from __future__ import annotations

import hashlib
import json
import platform
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "public" / "data"
NAME = "build.json"
RECORD = ROOT / ".cache" / "map" / "build-record.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 22):
            h.update(chunk)
    return h.hexdigest()


def _git(*args: str) -> str | None:
    try:
        got = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return got.stdout.strip() if got.returncode == 0 else None


def write(out: Path = OUT) -> dict:
    """Write build.json for the files of `out` as they stand, and return it."""
    status = _git("status", "--porcelain", "--untracked-files=no")
    try:
        inputs = json.loads(RECORD.read_text(encoding="utf-8"))["made"]["inputs"]
    except (OSError, ValueError, KeyError):
        inputs = None
    info = {"commit": _git("rev-parse", "HEAD"), "dirty": None if status is None else bool(status),
            "system": platform.system(), "inputs": inputs,
            "files": {p.name: sha256(p) for p in sorted(out.iterdir()) if p.is_file() and p.name != NAME and not p.name.endswith(".tmp")}}
    (out / NAME).write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return info
