"""The local image model the portraits, medals and paintings are drawn with, and the recipe of each picture it draws.

Imported by portraits.py, medals.py and paintings.py; not run. The generator lives in $PORTRAIT_GEN (default
~/.portrait-gen): a venv with mflux, its batch.py (which draws a job whose master is missing and turns every master
newer than its picture into the picture) and the folders of masters.

M316: a picture and its recipe (atlas/pictures.py, world/registry/pictures/) are written together. What a master is
about to be drawn from is put beside it first (<id>.recipe.json) and moves into the recipe file once the picture is
there. So a run that was interrupted, or whose cards changed before it was taken up again, still records what each
picture was really drawn from."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas import pictures  # noqa: E402
import private_ids  # noqa: E402  (beside this file)

GEN = Path(os.environ.get("PORTRAIT_GEN", Path.home() / ".portrait-gen"))
PACKAGES = ".venv/lib/python*/site-packages"
WEIGHTS = "Tongyi-MAI/Z-Image-Turbo"  # the model batch.py loads; mflux pins which revision of it


def model() -> str:
    """The image model and its tools, as a recipe names them: the weights and their revision, mflux, and the digest
    of batch.py (which sets the steps and how a master becomes a WebP). Stops if any cannot be told: a recipe that
    does not know its model is none."""
    versions = [m[1] for p in GEN.glob(f"{PACKAGES}/mflux-*.dist-info") if (m := re.fullmatch(r"mflux-(.+)\.dist-info", p.name))]
    pins = [m[1] for p in GEN.glob(f"{PACKAGES}/mflux/models/common/resolution/model_revisions.py")
            if (m := re.search(rf'"{re.escape(WEIGHTS)}": "([0-9a-f]{{40}})"', p.read_text(encoding="utf-8")))]
    if len(versions) != 1 or len(pins) != 1 or not (GEN / "batch.py").is_file():
        sys.exit(f"{GEN}: cannot tell which mflux and which {WEIGHTS} it holds; nothing drawn")
    return f"{WEIGHTS.split('/')[1]} {pins[0][:8]}, mflux {versions[0]}, batch.py {hashlib.sha256((GEN / 'batch.py').read_bytes()).hexdigest()[:8]}"


def plan(family: str, jobs: list[dict], masters: Path, named: set[str], using: str, folder: Path = pictures.RECIPES,
         public: Path = pictures.PUBLIC) -> None:
    """Settle which masters are to be drawn, and write beside each what it will be drawn from. A master is drawn when
    it is missing, and again when what it was drawn from is not known and its picture is gone. A picture asked for by
    its id is drawn again for whatever the check holds against it: no recipe, a file that is not its recipe's, stale."""
    recipes, bad = pictures.read(family, folder)
    if bad:
        sys.exit("\n".join(bad))
    there = pictures.files(family, public)
    for j in jobs:
        master, note = masters / f"{j['id']}.png", masters / f"{j['id']}.recipe.json"
        pid, asked = j["id"], j["id"] in named
        of = json.loads(note.read_text(encoding="utf-8")) if note.exists() else recipes.get(pid)
        if of is None:
            again = asked or pid not in there
        else:  # a note has no `file` yet: its picture is still to be made from the master
            again = asked and (bool(pictures.changed(of["fields"], j["inputs"])) or ("file" in of and pid in there and of["file"] != pictures.file_digest(there[pid])))
        if again:
            master.unlink(missing_ok=True)
        if not master.exists():
            note.write_text(json.dumps(pictures.recipe(family, j["inputs"], using, j["prompt"]), ensure_ascii=False), encoding="utf-8")


def record(family: str, jobs: list[dict], masters: Path, before: dict[str, str], folder: Path = pictures.RECIPES,
           public: Path = pictures.PUBLIC) -> int:
    """Once batch.py is done: the recipe of every picture made from a master with a note beside it, and the file
    digest alone of a picture made again from the master its recipe is already of. Returns how many were drawn.
    before: the pictures' file digests before the run."""
    recipes, _ = pictures.read(family, folder)
    there = pictures.files(family, public)
    drawn, notes = {}, []
    for j in jobs:
        pid, note, master = j["id"], masters / f"{j['id']}.recipe.json", masters / f"{j['id']}.png"
        if pid not in there or not master.exists() or there[pid][0].stat().st_mtime < master.stat().st_mtime:
            continue
        if note.exists():
            drawn[pid] = json.loads(note.read_text(encoding="utf-8"))
            notes.append(note)
        elif pid in recipes and before.get(pid) != pictures.file_digest(there[pid]):
            drawn[pid] = recipes[pid]
    if drawn:
        if family == "portraits":  # no card text of the people on the private list goes into the committed recipes
            private = private_ids.read()
            drawn = {pid: pictures.without_prompt(r) if pid in private else r for pid, r in drawn.items()}
        pictures.keep(family, drawn, folder=folder, public=public)
    for note in notes:  # only once the recipe file holds them
        note.unlink()
    return len(notes)


def draw(family: str, jobs: list[dict], masters: Path, web: Path, size: tuple[int, int], named: set[str]) -> None:
    """Draw the jobs ({id, prompt, inputs}) that need it into `masters` and `web`, and write their recipes."""
    if not jobs:
        return
    masters.mkdir(parents=True, exist_ok=True)
    plan(family, jobs, masters, named, model())
    ids = {j["id"] for j in jobs}
    before = pictures.file_digests({pid: fs for pid, fs in pictures.files(family).items() if pid in ids})
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump({"masters": str(masters), "web": str(web), "size": list(size),
                   "jobs": [{"id": j["id"], "prompt": j["prompt"], "seed": j["inputs"]["seed"]} for j in jobs]}, f, ensure_ascii=False)
    try:
        subprocess.run([str(GEN / ".venv" / "bin" / "python"), str(GEN / "batch.py"), f.name], check=True)
    finally:
        os.unlink(f.name)
    n = record(family, jobs, masters, before)
    recipes, _ = pictures.read(family)
    stale = [j["id"] for j in jobs if j["id"] in recipes and pictures.changed(recipes[j["id"]]["fields"], j["inputs"])]
    print(f"{n} pictures drawn, their recipes in world/registry/pictures/{family}.yaml" +
          (f"; {len(stale)} others are stale (python pipeline/tools/pictures.py stale): `make` draws one again when it is named" if stale else ""))
