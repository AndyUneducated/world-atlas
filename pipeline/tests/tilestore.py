"""The store of packed tiles takes an archive only when it is the one a pack would write (M332). A step of the gate.

    python pipeline/tests/tilestore.py        # every case below; exit 1 on any that is not as wanted

pipeline/tiles.py is run whole (its main, as the gate runs it) on a made-up map in a temporary folder: six tiny layer
files, a manifest, a build record, and a stand-in for tippecanoe that writes an archive from the layers it is given
and notes each time it is run. No build is needed and nothing of public/data, .cache or the real store is touched.
Each case says whether the stand-in must have run (a pack) or must not (a reuse), and what must then stand: the
archive's bytes, the manifest's `tiles`, the layer files gone, the store's entry. A reuse that should have been a
pack is the fault this guards against; it would put another map's tiles under this map's name."""
from __future__ import annotations

import contextlib
import datetime
import io
import json
import os
import shutil
import stat
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
import tiles  # noqa: E402
from atlas import buildinfo  # noqa: E402

STANDIN = '''#!{python}
# stands in for tippecanoe in pipeline/tests/tilestore.py: the archive is the layers it is given, one after another
import sys
from pathlib import Path
args = sys.argv[1:]
here = Path(__file__).resolve().parent
if args == ["--version"]:
    sys.stderr.write("tippecanoe stand-in {version}\\n")
    sys.exit(0)
with open(here / "runs.txt", "a") as f:
    f.write("run\\n")
out = Path(args[args.index("-o") + 1])
body = b"stand-in archive\\n" + " ".join(a for a in args if a.startswith("--")).encode() + b"\\n"
for i, a in enumerate(args):
    if a == "-L":
        name, path = args[i + 1].split(":", 1)
        body += name.encode() + b"\\n" + Path(path).read_bytes()
out.write_bytes(body)
if (here / "rewrite").exists():  # a build beside the pack writes a layer while it is being read
    name, path = args[args.index("-L") + 1].split(":", 1)
    with open(path, "a") as f:
        f.write(" ")
'''
RESULTS: list[bool] = []


def say(name: str, good: bool, note: str = "") -> None:
    RESULTS.append(good)
    print(f"[{'ok' if good else 'FAIL'}] {name}" + (f": {note}" if note and not good else ""))


class Made:
    """A made-up map in a folder of its own, and tiles.py pointed at it."""

    def __init__(self, folder: Path):
        self.out, self.store, self.bin = folder / "data", folder / "store", folder / "bin"
        for d in (self.out, self.bin):
            d.mkdir()
        self.record = folder / "build-record.json"
        self.record.write_text(json.dumps({"made": {"inputs": "0123456789abcdef"}}), encoding="utf-8")
        self.packer(version="v1")
        tiles.OUT, tiles.STORE, buildinfo.RECORD = self.out, self.store, self.record
        self.clock = datetime.datetime(2027, 1, 1, tzinfo=datetime.timezone.utc)
        tiles.now = lambda: self.clock
        os.environ["PATH"] = f"{self.bin}{os.pathsep}{os.environ['PATH']}"

    def packer(self, version: str) -> None:
        exe = self.bin / "tippecanoe"
        exe.write_text(STANDIN.format(python=sys.executable, version=version), encoding="utf-8")
        exe.chmod(exe.stat().st_mode | stat.S_IXUSR)

    def merged(self, **other: str) -> None:
        """The map stage has just written the layers: the six files, a manifest that names no archive, no archive."""
        for n in tiles.TILE_LAYERS:
            (self.out / f"{n}.geojson").write_text(other.get(n, json.dumps({"type": "FeatureCollection", "features": [], "name": n})), encoding="utf-8")
        (self.out / tiles.ARCHIVE).unlink(missing_ok=True)
        (self.out / "manifest.json").write_text(json.dumps({"generated_at": "now", "regions": []}), encoding="utf-8")

    def runs(self) -> int:
        log = self.bin / "runs.txt"
        return len(log.read_text().splitlines()) if log.exists() else 0

    def tiles(self, reuse: str | None = "1", *flags: str) -> tuple[int, str, int]:
        """tiles.py --require as the gate runs it: (exit status, what it printed, how often the packer ran)."""
        os.environ.pop(tiles.REUSE, None)
        if reuse is not None:
            os.environ[tiles.REUSE] = reuse
        before, said, argv = self.runs(), io.StringIO(), sys.argv
        sys.argv = ["tiles.py", "--require", *flags]
        try:
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
                tiles.main()
            rc = 0
        except SystemExit as e:
            rc = e.code if isinstance(e.code, int) else 1
            said.write(str(e.code))
        except Exception as e:  # noqa: BLE001
            rc = 70
            said.write(f"{type(e).__name__}: {e}")
        finally:
            sys.argv = argv
        return rc, said.getvalue(), self.runs() - before

    def block(self) -> dict | None:
        return json.loads((self.out / "manifest.json").read_text(encoding="utf-8")).get("tiles")

    def archive(self) -> bytes:
        return (self.out / tiles.ARCHIVE).read_bytes()

    def whole(self) -> list[str]:
        """What is wrong with public/data after a run that said it packed or took the archive."""
        block, out = self.block() or {}, []
        if not (self.out / tiles.ARCHIVE).exists():
            return ["no archive"]
        if block.get("sha256") != buildinfo.sha256(self.out / tiles.ARCHIVE):
            out.append("the manifest's sha256 is not the archive's")
        if [n for n in tiles.TILE_LAYERS if (self.out / f"{n}.geojson").exists()]:
            out.append("layer files are still there")
        if (self.out / (tiles.ARCHIVE + ".tmp")).exists():
            out.append("a temporary file is left")
        build = json.loads((self.out / "build.json").read_text(encoding="utf-8"))
        if build["files"].get(tiles.ARCHIVE) != block.get("sha256"):
            out.append("build.json does not list the archive as it stands")
        return out

    def entry(self) -> dict:
        return json.loads((self.store / tiles.RECORD).read_text(encoding="utf-8"))

    def rewrite(self, change) -> None:
        rec = self.entry()
        change(rec)
        (self.store / tiles.RECORD).write_text(json.dumps(rec), encoding="utf-8")


def packs(m: Made, what: str, said_why: str, reuse: str | None = "1") -> str:
    """tiles.py must pack (the stand-in runs once), leave public/data whole, and say why the store was passed over."""
    rc, said, ran = m.tiles(reuse)
    wrong = m.whole() if rc == 0 else [f"exit {rc}"]
    say(f"{what}: it packs", rc == 0 and ran == 1 and not wrong and said_why in said and "REUSED" not in said.replace("NOT REUSED", ""),
        f"exit {rc}, packer ran {ran}, {wrong or 'whole'}; said: {said.strip()[-300:]}")
    return said


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        m = Made(Path(folder))

        print("== a pack, then the same layers again")
        m.merged()
        said = packs(m, "the switch on and the store empty", "NOT REUSED: it holds no record of an archive")
        first, block = m.archive(), m.block()
        say("the pack is kept: the store holds the archive and a record of what it was packed from and by",
            "kept this pack" in said and (m.store / tiles.ARCHIVE).read_bytes() == first and set(m.entry()) == {*tiles.COMPARED, "archive", "made"}
            and m.entry()["archive"]["sha256"] == block["sha256"] and m.entry()["layers"] == block["packed"])
        m.merged()
        rc, said, ran = m.tiles()
        say("the same six layers merged again: the archive is taken from the store, and tippecanoe is not run",
            rc == 0 and ran == 0 and "tiles store: REUSED" in said and "took atlas.pmtiles" in said, f"exit {rc}, packer ran {ran}; said: {said.strip()[-300:]}")
        say("the archive taken is the archive packed, byte for byte, and the manifest's `tiles` is what the pack wrote",
            m.archive() == first and m.block() == block and not m.whole(), f"{m.whole()}")
        rc, said, ran = m.tiles()
        say("run again, it is already packed for this map", rc == 0 and ran == 0 and "already packed for this map" in said)
        kept = m.entry()

        print("== what must not be reused")
        m.merged(streets=json.dumps({"type": "FeatureCollection", "features": [], "name": "streetz"}))
        said = packs(m, "one byte of one layer is another", "NOT REUSED: it was packed from other layer files: streets (stored ")
        say("and the archive is another, and the store now holds that pack", m.archive() != first and m.entry()["layers"] == m.block()["packed"] != kept["layers"])

        def again() -> None:  # the first map's layers, and a store that holds their pack: a reuse but for what the case changes
            m.merged()
            (m.store / tiles.ARCHIVE).write_bytes(first)
            (m.store / tiles.RECORD).write_text(json.dumps(kept), encoding="utf-8")

        again()
        rc, said, ran = m.tiles()
        say("(the store put back as it was is reused: the cases below each differ from this by one thing)", rc == 0 and ran == 0 and m.archive() == first)

        again()
        (m.store / tiles.ARCHIVE).write_bytes(first[:-1] + bytes([first[-1] ^ 1]))
        packs(m, "the stored archive altered by one byte", "is not the file its record names")
        say("and what stands is the pack, not the altered file", m.archive() == first)
        again()
        (m.store / tiles.ARCHIVE).write_bytes(first + b"x")
        packs(m, "the stored archive one byte longer", "is not the file its record names")
        for what, change, why in (
                ("the record claims other layer hashes", lambda r: r["layers"].update(rivers="0" * 64), "packed from other layer files: rivers"),
                ("the record lacks a layer", lambda r: r["layers"].pop("parks"), "packed from other layer files: parks"),
                ("the record claims another tippecanoe version", lambda r: r["tippecanoe"].update(version="tippecanoe v0"), "packed by another tippecanoe"),
                ("the record claims another tippecanoe program", lambda r: r["tippecanoe"].update(sha256="0" * 64), "packed by another tippecanoe"),
                ("the record claims another flag", lambda r: r["command"].append("--drop-densest-as-needed"), "another tippecanoe command line"),
                ("the record claims another zoom", lambda r: r["command"].__setitem__(r["command"].index(f"--maximum-zoom={tiles.MAX_ZOOM}"), "--maximum-zoom=9"), "another tippecanoe command line"),
                ("the record claims another tiles.py", lambda r: r.update(tiles_py="0" * 64), "another pipeline/tiles.py"),
                ("the record lacks a part", lambda r: r.pop("command"), "another tippecanoe command line"),
                ("the record gives no sha256 for the archive", lambda r: r.pop("archive"), "gives no sha256 for the archive"),
                ("the record gives another sha256 for the archive", lambda r: r["archive"].update(sha256="0" * 64), "is not the file its record names")):
            again()
            m.rewrite(change)
            packs(m, what, why)
        again()
        m.packer(version="v2")
        packs(m, "tippecanoe itself is another program", "packed by another tippecanoe")
        m.packer(version="v1")  # the program put back: its bytes are as before, so `again` is a reuse again

        print("== a store that is not whole")
        again()
        (m.store / tiles.RECORD).unlink()
        packs(m, "the record is missing", "it holds no record of an archive")
        again()
        (m.store / tiles.RECORD).write_text("{not json", encoding="utf-8")
        packs(m, "the record is not JSON", "is not JSON")
        again()
        (m.store / tiles.RECORD).write_text("[1, 2]", encoding="utf-8")
        packs(m, "the record is JSON and no record", "is not a record")
        again()
        (m.store / tiles.ARCHIVE).unlink()
        packs(m, "the archive is missing", "atlas.pmtiles is not there")

        print("== the switch")
        for value in (None, "", "0", "true", "yes"):
            again()
            rc, said, ran = m.tiles(value)
            say(f"{tiles.REUSE} {'unset' if value is None else repr(value)} and a perfect entry: it packs as it always did, and says nothing of the store",
                rc == 0 and ran == 1 and "store" not in said and not m.whole() and m.entry() == kept, f"exit {rc}, packer ran {ran}; said: {said.strip()[-200:]}")

        print("== an error inside the store")
        again()
        real, tiles.STORE = tiles.STORE, m.bin / "tippecanoe"  # a file where the folder should be
        try:
            said = packs(m, "the store is no folder", "tiles store:")
            say("and it says the pack was not kept", "not kept" in said or "not used" in said, said.strip()[-200:])
        finally:
            tiles.STORE = real
        again()
        real_take = tiles.take

        def broken(want, archive):
            raise RuntimeError("planted")
        tiles.take = broken
        try:
            packs(m, "the store's own code raises", "tiles store: not used (RuntimeError: planted); packing")
        finally:
            tiles.take = real_take
        again()
        real_keep = tiles.keep
        (m.store / tiles.RECORD).unlink()

        def broken_keep(want, archive, sha):
            raise RuntimeError("planted")
        tiles.keep = broken_keep
        try:
            packs(m, "keeping the pack raises", "this pack was not kept (RuntimeError: planted)")
        finally:
            tiles.keep = real_keep

        print("== what the cases above let through until the review of M332")
        again()
        m.rewrite(lambda r: r["layers"].update(contours="0" * 64))
        packs(m, "the record names a seventh layer", "packed from other layer files")
        again()

        def swapped(r) -> None:
            at = [i for i, a in enumerate(r["command"]) if a == "-L"]
            c = r["command"]
            c[at[0] + 1], c[at[1] + 1] = c[at[1] + 1], c[at[0] + 1]
        m.rewrite(swapped)
        packs(m, "the record's command has two layers the other way round", "another tippecanoe command line")
        again()
        rc, said, ran = m.tiles(" 1")
        say(f"{tiles.REUSE} ' 1' and a perfect entry: it packs, and says nothing of the store", rc == 0 and ran == 1 and "store" not in said and not m.whole())
        again()
        m.record.write_text(json.dumps({"made": {"inputs": "fedcba9876543210"}}), encoding="utf-8")
        rc, said, ran = m.tiles()
        say("the same six layers under another map key: the archive is taken, and the manifest names today's map, not the stored pack's",
            rc == 0 and ran == 0 and "REUSED" in said and m.block()["map"] == "fedcba9876543210" and m.archive() == first and not m.whole(), f"exit {rc}, ran {ran}, {m.block()}")
        m.record.write_text(json.dumps({"made": {"inputs": "0123456789abcdef"}}), encoding="utf-8")
        again()
        (m.out / "parks.geojson").unlink()
        rc, said, ran = m.tiles()
        say("a layer file absent and a perfect entry: exit 1, nothing taken", rc == 1 and ran == 0 and "parks.geojson not found" in said and not (m.out / tiles.ARCHIVE).exists())
        again()
        real_copy = shutil.copyfile

        def short_copy(src, dst, **kw):  # the stored file is whole; what arrives in public/data is not
            out = real_copy(src, dst, **kw)
            if Path(dst).parent == m.out:
                Path(dst).write_bytes(Path(dst).read_bytes()[:-1])
            return out
        shutil.copyfile = short_copy
        try:
            packs(m, "the copy is not the stored file (the stored file itself is whole): the copy is what is hashed", "is not the file its record names")
        finally:
            shutil.copyfile = real_copy
        say("and what stands is the pack", m.archive() == first)
        again()
        real_replace = os.replace

        def late(src, dst):  # the file changes between the hash of the copy and its standing in place
            real_replace(src, dst)
            if Path(dst) == m.out / tiles.ARCHIVE:
                Path(dst).write_bytes(Path(dst).read_bytes() + b"x")
        os.replace = late
        try:
            rc, said, ran = m.tiles()
            say("the file in place is not the copy that was hashed: it packs after all, and the manifest goes by the file in place",
                rc == 0 and ran == 1 and "NOT REUSED after all" in said and not m.whole(), f"exit {rc}, ran {ran}, {m.whole()}; said: {said.strip()[-200:]}")
        finally:
            os.replace = real_replace
        say("and what stands is the pack", m.archive() == first)

        print("== a layer written while tippecanoe packs")
        again()
        kept_record = (m.store / tiles.RECORD).read_bytes()
        (m.store / tiles.RECORD).unlink()
        (m.bin / "rewrite").touch()
        try:
            for value in ("1", None):
                m.merged()
                rc, said, ran = m.tiles(value)
                say(f"{tiles.REUSE} {'unset' if value is None else value}: the step fails, no archive stands, the manifest names none and nothing is kept",
                    rc not in (0, 70) and ran == 1 and "changed while tippecanoe was packing" in said and not (m.out / tiles.ARCHIVE).exists()
                    and m.block() is None and not (m.store / tiles.RECORD).exists(), f"exit {rc}, ran {ran}; said: {said.strip()[-200:]}")
        finally:
            (m.bin / "rewrite").unlink()
        (m.store / tiles.RECORD).write_bytes(kept_record)

        print("== an old entry is packed again and compared")
        day = datetime.timedelta(days=1)
        packed_at = datetime.datetime.fromisoformat(kept["made"]["at"])
        for days, reuse in ((6, True), (8, False)):
            again()
            m.clock = packed_at + days * day
            rc, said, ran = m.tiles()
            say(f"an entry {days} days old is {'taken' if reuse else 'packed again, and found to be the same archive'}",
                rc == 0 and ran == (0 if reuse else 1) and ("REUSED atlas" in said if reuse else "packed 8 days ago" in said and "the new pack is the stored one byte for byte" in said)
                and "::warning" not in said and m.archive() == first and not m.whole(), f"exit {rc}, ran {ran}; said: {said.strip()[-300:]}")
        say("and the pack made again is kept under its own time", datetime.datetime.fromisoformat(m.entry()["made"]["at"]) == m.clock)
        again()
        other = first + b"another pack of the same layers"
        (m.store / tiles.ARCHIVE).write_bytes(other)
        was = buildinfo.sha256(m.store / tiles.ARCHIVE)
        m.rewrite(lambda r: r["archive"].update(sha256=was))
        rc, said, ran = m.tiles()
        say("an old entry whose archive is another than the new pack: a warning names both hashes, and the new pack is used and kept",
            rc == 0 and ran == 1 and f"::warning title=tiles store::" in said and was in said and buildinfo.sha256(m.out / tiles.ARCHIVE) in said
            and m.archive() == first and m.entry()["archive"]["sha256"] == m.block()["sha256"] != was and not m.whole(), f"exit {rc}, ran {ran}; said: {said.strip()[-300:]}")
        m.clock = packed_at
        again()
        m.rewrite(lambda r: r.pop("made"))
        packs(m, "an entry that does not say when it was packed", "its record does not say when it was packed")
        again()
        m.clock = packed_at - day
        packs(m, "an entry packed in time to come", "its record does not say when it was packed")
        m.clock = packed_at

        print("== the other ways out are as they were")
        again()
        rc, said, ran = m.tiles("1", "--packed")
        say("--packed on an unpacked map says so, exits 1 and touches nothing", rc == 1 and ran == 0 and "not packed for this map" in said and not (m.out / tiles.ARCHIVE).exists())

    print(f"\n{sum(RESULTS)} of {len(RESULTS)} as wanted")
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
