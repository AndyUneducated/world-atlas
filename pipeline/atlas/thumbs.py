"""Small portraits for lists (M312): public/portraits/thumb/<id>.webp, made by the build from each person's portrait.

A person's mark in a search result or a row of the explore panel is their portrait, a few dozen pixels across; the
portrait itself is 768×1024 and some 40 KB, too much to load by the hundred. The build cuts the square at the top of
each portrait (the head and shoulders), scales it to SIZE and writes it beside the portraits, as it writes the
insignia: a file derived from another is made by the build, not kept in git (.gitignore). A thumbnail newer than its
portrait is left as it is, so a build draws only what changed; one whose person is gone is removed. people.py names
the file on the person's entity (`portrait_thumb`), and verify.py fails on a person without it (belong.picture_errors)."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

SIZE = 96  # px square: drawn at up to 34 CSS px, so sharp at three device pixels to one
FOLDER = "portraits/thumb"


def path_for(person_id: str) -> str:
    """The thumbnail's path under public/, as the entity names it."""
    return f"{FOLDER}/{person_id}.webp"


def _make(job: tuple[str, str]) -> None:
    from PIL import Image  # noqa: PLC0415
    src, dst = job
    with Image.open(src) as im:
        side = min(im.size)
        im.convert("RGB").crop((0, 0, side, side)).resize((SIZE, SIZE), Image.LANCZOS).save(dst, "WEBP", quality=82, method=6)


def build(entities: dict, public: Path) -> int:
    """Write the thumbnail of every person whose portrait is newer than it, and remove those of no person. Returns
    how many were drawn."""
    folder = public / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    want = {e["id"]: public / e["portrait"] for e in entities.values() if e.get("kind") == "person" and e.get("portrait")}
    for f in folder.iterdir():
        if f.suffix == ".webp" and f.stem not in want:
            f.unlink()
    jobs = [(str(src), str(folder / f"{pid}.webp")) for pid, src in sorted(want.items())
            if src.is_file() and not ((dst := folder / f"{pid}.webp").is_file() and dst.stat().st_mtime >= src.stat().st_mtime)]
    if len(jobs) > 64:
        with ProcessPoolExecutor() as pool:
            list(pool.map(_make, jobs, chunksize=64))
    else:
        for job in jobs:
            _make(job)
    return len(jobs)
