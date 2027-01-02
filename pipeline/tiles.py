"""Pack the bulky, display-only map layers into a PMTiles vector tile archive.

Run after build.py. Needs tippecanoe (2.17 or later, for PMTiles output):

    python pipeline/tiles.py             # skip with a notice when tippecanoe is missing
    python pipeline/tiles.py --require   # fail instead (CI)
    python pipeline/tiles.py --packed    # only say whether the archive is already this map's (exit 0) or not (exit 1)

On success public/data/atlas.pmtiles holds one tile layer per entry of TILE_LAYERS and
manifest.json lists them under "tiles"; the site then reads those layers tile by tile, and
their GeoJSON is deleted (a build that makes the map writes it again). Without the archive the site falls
back to GeoJSON.

The packed layers come from the map stage alone, so a build that only rewrote the cards leaves the archive as it
was. Run again then, this says "already packed for this map" and exits 0 (M326): the manifest's "tiles" names the
map the archive was packed from (`map`: the key of the map's inputs, as .cache/map/build-record.json has it), the
archive's own sha256 and that of each layer file packed (`packed`; verify.py's check of the label characters goes
by those once the files are gone). It is decided by those, never by a file's time.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from atlas import buildinfo  # noqa: E402
from atlas.common import OUT  # noqa: E402

ARCHIVE = "atlas.pmtiles"
# Layers read only for drawing: no click targets, no client-side geometry work.
TILE_LAYERS = ("bathymetry", "landcover", "rivers", "streets", "buildings", "parks")
MAX_ZOOM = 12

TIPPECANOE_FLAGS = [
    "--minimum-zoom=0",
    f"--maximum-zoom={MAX_ZOOM}",
    # keep every feature at every zoom so the tiled map looks the same as the GeoJSON one
    "--drop-rate=1",
    "--no-feature-limit",
    "--no-tile-size-limit",
    "--no-tiny-polygon-reduction",
    # adjacent land cover polygons are simplified along the same edges, leaving no slivers
    "--detect-shared-borders",
    "--force",
    "--quiet",
]


def map_key() -> str | None:
    """The key of the inputs of the map in public/data, from the record its build wrote."""
    try:
        return json.loads(buildinfo.RECORD.read_text(encoding="utf-8"))["made"]["inputs"]
    except (OSError, ValueError, KeyError):
        return None


def not_packed_because(manifest: dict) -> str | None:
    """Why the archive in public/data is not this map's, packed whole; None when it is."""
    tiles, archive, key = manifest.get("tiles") or {}, OUT / ARCHIVE, map_key()
    if not tiles:
        return "the manifest names no archive"
    if not archive.exists():
        return f"{ARCHIVE} is not there"
    if there := [n for n in TILE_LAYERS if (OUT / f"{n}.geojson").exists()]:
        return f"{', '.join(there)}.geojson {'is' if len(there) == 1 else 'are'} there, unpacked: the map was made again"
    if tiles.get("layers") != list(TILE_LAYERS) or tiles.get("maxzoom") != MAX_ZOOM:
        return "the archive was packed with other layers or zooms than tiles.py now packs"
    if not tiles.get("map") or not tiles.get("sha256"):
        return "the manifest does not say which map the archive was packed from (it was packed before M326)"
    if key is None:
        return ".cache/map/build-record.json is not there, so the map in public/data cannot be named"
    if tiles["map"] != key:
        return f"the archive was packed from another map (inputs {tiles['map']}, the map now {key})"
    if buildinfo.sha256(archive) != tiles["sha256"]:
        return f"{ARCHIVE} is not the file that was packed (its sha256 differs from the manifest's)"
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--require", action="store_true", help="fail when tippecanoe is not installed")
    ap.add_argument("--packed", action="store_true", help="pack nothing: exit 0 if the archive is already this map's, 1 (with the reason) if not")
    args = ap.parse_args()

    manifest_path = OUT / "manifest.json"
    if not manifest_path.exists():
        sys.exit("public/data/manifest.json not found; run pipeline/build.py first")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    why = not_packed_because(manifest)
    if why is None:
        print(f"already packed for this map (inputs {manifest['tiles']['map']}): {ARCHIVE} ({(OUT / ARCHIVE).stat().st_size / 1e6:.1f} MB) "
              f"is the archive the manifest names, by its sha256; nothing to do")
        return
    if args.packed:
        sys.exit(f"not packed for this map: {why}")
    if missing := [n for n in TILE_LAYERS if not (OUT / f"{n}.geojson").exists()]:
        sys.exit(f"{', '.join(missing)}.geojson not found, and the archive cannot stand for them ({why}). The map stage writes them: "
                 f"delete .cache/map/map.pkl and run pipeline/build.py (it merges the map again from the cached regions)")
    manifest.pop("tiles", None)
    archive = OUT / ARCHIVE
    archive.unlink(missing_ok=True)

    exe = shutil.which("tippecanoe")
    if exe is None:
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        msg = "tippecanoe not found: the site will load these layers as GeoJSON"
        if args.require:
            sys.exit(msg)
        print(msg)
        return

    cmd = [exe, "-o", str(archive), *TIPPECANOE_FLAGS]
    for name in TILE_LAYERS:
        cmd += ["-L", f"{name}:{OUT / f'{name}.geojson'}"]
    packed = {name: buildinfo.sha256(OUT / f"{name}.geojson") for name in TILE_LAYERS}  # before tippecanoe reads them
    subprocess.run(cmd, check=True)

    manifest["tiles"] = {"url": ARCHIVE, "layers": list(TILE_LAYERS), "maxzoom": MAX_ZOOM,
                         "map": map_key(), "sha256": buildinfo.sha256(archive), "packed": packed}
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    freed = 0
    for name in TILE_LAYERS:  # the site no longer reads them, so they stay out of the deployed bundle
        path = OUT / f"{name}.geojson"
        freed += path.stat().st_size
        path.unlink()
    buildinfo.write()  # the archive is new and the manifest names it: build.json lists the files as they now stand
    print(f"wrote {ARCHIVE} ({archive.stat().st_size / 1e6:.1f} MB): {', '.join(TILE_LAYERS)}; "
          f"removed their GeoJSON ({freed / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
