"""Development only (M201): write a design-record file's flags as JSON for the flag sheet, so a designer sees the
flags without a build. `python pipeline/flagpreview.py <group>` reads world/registry/flags/<group>.yaml and writes
public/flag-preview/<group>.json; open http://localhost:5173/flags.html?c=records&f=<group>."""
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
group = sys.argv[1]
recs = (yaml.safe_load((ROOT / "world" / "registry" / "flags" / f"{group}.yaml").read_text(encoding="utf-8")) or {}).get("flags", [])
out = ROOT / "public" / "flag-preview"
out.mkdir(exist_ok=True)
(out / f"{group}.json").write_text(json.dumps([{k: r.get(k) for k in ("id", "flag", "era", "notes")} for r in recs], ensure_ascii=False), encoding="utf-8")
print(f"{len(recs)} flags -> public/flag-preview/{group}.json")
