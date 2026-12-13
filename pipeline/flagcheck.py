"""Check flags and their design records without a build (M201): `python pipeline/flagcheck.py [id ...]`.
Reads the sources and public/data/entities.json (for each entity's place in the hierarchy)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from atlas import flagcheck  # noqa: E402
from atlas.world import World  # noqa: E402

ents = json.loads((Path(__file__).parents[1] / "public" / "data" / "entities.json").read_text(encoding="utf-8"))
only = set(sys.argv[1:]) or None
bad = 0
for what, rows in flagcheck.check(World(), ents, only).items():
    print(f"{'ok  ' if not rows else 'FAIL'} {what}" + (f": {len(rows)}\n  " + "\n  ".join(rows[:60]) if rows else ""))
    bad += len(rows)
sys.exit(1 if bad else 0)
