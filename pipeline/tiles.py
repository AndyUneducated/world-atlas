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

The store (M332). A fresh checkout has no public/data, so CI merges the map and packed these layers again on every
run, two to four minutes of tippecanoe for bytes it had packed the run before. With ATLAS_TILES_REUSE=1 (and only
then: without it nothing below happens, and the store is neither read nor written) the archive is taken from a store
folder (.tiles-store/, or ATLAS_TILES_STORE) instead of packed, when the store's record says it was packed

    from these six layer files     the sha256 of each, as this run's merge has just written them
    by this command                the whole tippecanoe command line: flags, zooms, layer names and paths
    by this file                   the sha256 of tiles.py
    by this tippecanoe             what `tippecanoe --version` says, and the sha256 of the program itself

and the stored archive, copied into place, hashes to the sha256 the record gives for it. The copy is hashed every
time: the record alone is never believed. Nothing else writes atlas.pmtiles (the pmtiles and Pillow packages write
terrain.pmtiles, in the map stage), so nothing else is compared. An entry that fails any comparison is passed over
with one line saying which, and the layers are packed as ever; the new pack then replaces the entry. Whatever goes
wrong inside the store (a folder that cannot be read, a record that is no JSON), the run packs. What is reused is
found by the bytes this run made, not by a key that claims what they would be: an entry that is damaged or of other
layers cannot be taken, it can only fail to match. After a reuse the manifest's "tiles" is what a pack of these
layers would have written, so verify.py, the rule above, build.json and the live check see no difference.

What the store does not protect against, and what stands in its place. The record vouches for itself: an archive and a
record replaced together, each agreeing with the other, would be taken. On CI only a run of the main branch can write
the cache main restores. Two things keep a record from saying what is not so: the six layers are hashed again once
tippecanoe has run, and if one has changed under it (another build writing public/data) nothing is kept and the step
fails, with the switch or without, since the manifest would name layers the archive was not packed from; and an entry
older than MAX_AGE is packed again and compared, so a bad pack is not served for ever and a tippecanoe that does not
give the same bytes twice is told of (a `::warning` naming both hashes; the new pack is kept).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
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

MAX_AGE = datetime.timedelta(days=7)  # an entry older than this is packed again, and the two archives compared
REUSE = "ATLAS_TILES_REUSE"  # "1": take the archive from the store when it is the one tippecanoe would write; else today's run
STORE = Path(os.environ.get("ATLAS_TILES_STORE") or buildinfo.ROOT / ".tiles-store")  # one entry: the archive and its record
RECORD = ARCHIVE + ".json"
# what a stored archive's record must say, word for word, of the pack this run would make (`wanted`)
COMPARED = {"layers": "the layer files", "command": "the tippecanoe command line", "tiles_py": "pipeline/tiles.py",
            "tippecanoe": "the tippecanoe program"}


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


# ---- the store (M332) -----------------------------------------------------------------------------------------------

def now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _age(rec: dict) -> datetime.timedelta | None:
    """How long ago the record says its archive was packed; None when it does not say, or says a time yet to come."""
    try:
        age = now() - datetime.datetime.fromisoformat(rec["made"]["at"])
    except (KeyError, TypeError, ValueError):
        return None
    return age if age >= datetime.timedelta(0) else None


def wanted(cmd: list[str], packed: dict[str, str], exe: str) -> dict:
    """What an archive must have been packed from and by to be the one `cmd` would write now (COMPARED)."""
    said = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60)  # it says so on stderr, and may exit non-zero
    version = (said.stdout + said.stderr).strip()
    if not version:
        raise OSError(f"{exe} --version says nothing, so the program cannot be named")
    return {"layers": packed, "command": cmd, "tiles_py": buildinfo.sha256(Path(__file__).resolve()),
            "tippecanoe": {"version": version, "sha256": buildinfo.sha256(Path(exe))}}


def _differs(part: str, stored, want) -> str:
    """One line on the comparison that failed: for the layers, which of them."""
    if part == "layers" and isinstance(stored, dict):
        other = [f"{n} (stored {str(stored.get(n))[:16]}, now {want[n][:16]})" for n in want if stored.get(n) != want[n]]
        return f"it was packed from other layer files: {', '.join(other) or 'another set of layers'}"
    if part == "tippecanoe" and isinstance(stored, dict):
        return f"it was packed by another tippecanoe ({stored.get('version')}, sha256 {str(stored.get('sha256'))[:16]}; now {want['version']}, {want['sha256'][:16]})"
    return f"it was packed by another {COMPARED[part].removeprefix('the ')} than this run would use"


def take(want: dict, archive: Path) -> tuple[str | None, dict]:
    """Put the stored archive at `archive` if it is the one `want` describes. Returns (None, its record) when it
    is there, hashed and the file its record names; else (why not, {}) and nothing is at `archive`; or (why not, its
    record) when the record is of this very pack and only too old: the pack that follows is compared with it."""
    record, stored = STORE / RECORD, STORE / ARCHIVE
    if not record.exists():
        return "it holds no record of an archive", {}
    try:
        rec = json.loads(record.read_text(encoding="utf-8"))
    except ValueError:
        return f"{RECORD} is not JSON", {}
    if not isinstance(rec, dict):
        return f"{RECORD} is not a record", {}
    for part in COMPARED:
        if rec.get(part) != want[part]:
            return _differs(part, rec.get(part), want[part]), {}
    sha = (rec.get("archive") or {}).get("sha256") if isinstance(rec.get("archive"), dict) else None
    if not isinstance(sha, str) or len(sha) != 64:
        return "its record gives no sha256 for the archive", {}
    age = _age(rec)
    if age is None or age > MAX_AGE:
        return (f"it was packed {age.days} days ago, more than {MAX_AGE.days}" if age else "its record does not say when it was packed") + \
            ": packed again, and the two archives compared", rec
    if not stored.exists():
        return f"its record names an archive and {ARCHIVE} is not there", {}
    tmp = archive.with_name(archive.name + ".tmp")
    try:
        shutil.copyfile(stored, tmp)
        if buildinfo.sha256(tmp) != sha:  # hashed every time, and as copied: what is put in place is what was hashed
            return f"the stored {ARCHIVE} is not the file its record names (its sha256 differs)", {}
        os.replace(tmp, archive)
    finally:
        tmp.unlink(missing_ok=True)
    return None, rec


def keep(want: dict, archive: Path, sha: str) -> None:
    """Store the archive just packed, in place of the entry there: the archive first, under another name until it is
    whole and hashes to `sha`, its record last. While it is being replaced the store holds no record at all."""
    STORE.mkdir(parents=True, exist_ok=True)
    record, stored = STORE / RECORD, STORE / ARCHIVE
    record.unlink(missing_ok=True)
    tmp = stored.with_name(stored.name + ".tmp")
    try:
        shutil.copyfile(archive, tmp)
        if buildinfo.sha256(tmp) != sha:
            raise OSError(f"the copy of {ARCHIVE} in the store is not the file that was packed")
        os.replace(tmp, stored)
    finally:
        tmp.unlink(missing_ok=True)
    rec = {**want, "archive": {"sha256": sha, "bytes": stored.stat().st_size},
           # which run packed it: told, not compared, but for its age (MAX_AGE)
           "made": {"at": now().isoformat(timespec="seconds"),
                    "commit": os.environ.get("GITHUB_SHA"), "run": os.environ.get("GITHUB_RUN_ID")}}
    tmp = record.with_name(record.name + ".tmp")
    tmp.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, record)


def from_store(cmd: list[str], packed: dict[str, str], exe: str, archive: Path) -> tuple[dict | None, dict | None, dict | None]:
    """(what a stored archive must say, the record of the one now in place or None, the record of one of this very
    pack that was too old to take or None). An error of any kind in here is told in a line and leaves three Nones:
    the run packs, and stores nothing."""
    print("tiles store: the layers now: " + ", ".join(f"{n} {h[:16]}" for n, h in packed.items()))
    try:
        want = wanted(cmd, packed, exe)
        why, rec = take(want, archive)
    except Exception as e:  # noqa: BLE001 (the store is an economy: nothing in it may stop a pack)
        archive.unlink(missing_ok=True)
        print(f"tiles store: not used ({type(e).__name__}: {e}); packing")
        return None, None, None
    if why is None:
        made = rec.get("made") if isinstance(rec.get("made"), dict) else {}
        print(f"tiles store: REUSED {ARCHIVE} (sha256 {rec['archive']['sha256'][:16]}, packed {made.get('at')} by run {made.get('run')} at commit "
              f"{str(made.get('commit'))[:8]}): the six layer files, the command line, tiles.py and tippecanoe are those of that pack; tippecanoe is not run")
        return want, rec, None
    print(f"tiles store: NOT REUSED: {why}; packing")
    return want, None, rec or None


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
    want, reused, aged = from_store(cmd, packed, exe, archive) if os.environ.get(REUSE) == "1" else (None, None, None)
    if reused is not None and buildinfo.sha256(archive) != reused["archive"]["sha256"]:  # between the hash of the copy and now
        print(f"tiles store: NOT REUSED after all: {ARCHIVE} as it stands in place is not the file the record names; packing")
        reused = None
    if reused is None:
        subprocess.run(cmd, check=True)
        # tippecanoe read the layers for a minute and more after they were hashed: if one was written meanwhile (a
        # build beside this), the archive is not of the files `packed` names, and neither the manifest nor the
        # store may say it is. Not packed again: whoever wrote the layer is still writing, and will pack its own map
        if changed := [n for n in TILE_LAYERS if not (OUT / f"{n}.geojson").exists() or buildinfo.sha256(OUT / f"{n}.geojson") != packed[n]]:
            archive.unlink(missing_ok=True)
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            sys.exit(f"{', '.join(changed)}.geojson changed while tippecanoe was packing (something else is writing public/data): the archive is "
                     f"removed, nothing is kept in the store and the manifest names no archive. Run pipeline/build.py, then this, with nothing beside them")
    sha = buildinfo.sha256(archive)  # of the file in place, packed or taken: the manifest never names an archive that was not hashed
    if aged is not None:
        was = aged["archive"]["sha256"]
        if sha == was:
            print(f"tiles store: the new pack is the stored one byte for byte (sha256 {sha[:16]}): tippecanoe gave the same archive again")
        else:
            print(f"::warning title=tiles store::the same six layers, command line, tiles.py and tippecanoe gave another archive than the one stored: "
                  f"stored sha256 {was}, packed now {sha}. Either tippecanoe does not give the same bytes twice here, or one of the two packs "
                  f"is damaged. The new pack is the one used and kept")
    if want is not None and reused is None:
        try:
            keep(want, archive, sha)
            print(f"tiles store: kept this pack (sha256 {sha[:16]}) in place of the entry there")
        except Exception as e:  # noqa: BLE001
            print(f"tiles store: this pack was not kept ({type(e).__name__}: {e})")

    manifest["tiles"] = {"url": ARCHIVE, "layers": list(TILE_LAYERS), "maxzoom": MAX_ZOOM,
                         "map": map_key(), "sha256": sha, "packed": packed}
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    freed = 0
    for name in TILE_LAYERS:  # the site no longer reads them, so they stay out of the deployed bundle
        path = OUT / f"{name}.geojson"
        freed += path.stat().st_size
        path.unlink()
    buildinfo.write(OUT)  # the archive is new and the manifest names it: build.json lists the files as they now stand
    print(f"{'took' if reused else 'wrote'} {ARCHIVE} ({archive.stat().st_size / 1e6:.1f} MB){' from the store' if reused else ''}: {', '.join(TILE_LAYERS)}; "
          f"removed their GeoJSON ({freed / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
