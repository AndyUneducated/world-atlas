"""The record of the Linux build, and the tools for finding where two machines' builds part (M316, docs/platforms.md).

    python pipeline/tools/machines.py diff                 # what this machine's last map generated otherwise than the record says
    python pipeline/tools/machines.py check                # CI: fail unless the committed record is what this build made
    python pipeline/tools/machines.py key                  # any machine: fail unless the committed record was made from this tree's map (the gate)
    python pipeline/tools/machines.py inputs               # the key of what this tree's map is made of, alone on a line (CI names its cache by it)
    python pipeline/tools/machines.py machine              # a digest of the system that builds here (cache.machine), alone on a line (the same)
    python pipeline/tools/machines.py regions              # fail unless every region's result of today's key is in .cache (CI saves its cache only then)
    python pipeline/tools/machines.py pull [<run id>]      # bring in the record CI uploaded (the last run of this branch, or the run given)
    python pipeline/tools/machines.py adopt <file>         # bring in a record file: the Linux container's .cache/map/build-record.json
    python pipeline/tools/machines.py of <entities.json>   # the record of a built entities.json (the deployed one, say), written to --out to be read (not adopted)
    python pipeline/tools/machines.py trace <A> <B>        # two ATLAS_TRACE folders: the first stage, and value, that differ

The committed record is world/registry/linux-build.json (atlas/linux.py): the cards the Linux build generates and
the figures its records are measured by. Every build writes its own to .cache/map/build-record.json. CI uploads that
file as the artifact `linux-build` on every run, and `check` fails the run when the committed one is stale; `pull`
fetches the artifact with `gh` (GitHub's CLI, signed in) and replaces the committed record, to be committed with
whatever text had to follow it. Only a record made on Linux, of the map this tree makes, is taken: a record carries
the key of its map's inputs (and the commit), and `pull` and `adopt` refuse one made from other sources or code."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas import linux  # noqa: E402

ARTIFACT = "linux-build"
REFRESH = ("the committed record of the Linux build is stale. Bring in the one this run uploaded and commit it:\n"
           "    python pipeline/tools/machines.py pull\n"
           "then run `python pipeline/build.py --lint`: it lists every source that names a card the Linux build no longer has.")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def here() -> str:
    """The key of what this tree's map is made of (mapstage.inputs_key): code, definition and sources, no machine."""
    from atlas import mapstage  # noqa: PLC0415
    from atlas.world import World  # noqa: PLC0415
    return mapstage.inputs_key(World().without_text())


def adopt(path: Path) -> None:
    """Take a record as the committed one: a Linux build's, and of this tree's map. A record is of this tree's map
    when its `inputs` key is this tree's (the commit it was made at is told, not compared: card text, which is no
    input of the map, may differ, and so may the commit)."""
    rec = load(path)
    made = rec.get("made") or {}
    if made.get("system") != "Linux":
        sys.exit(f"{path}: made on {made.get('system')}; the record is a Linux build's (CI's, or the container's: npm run data:linux)")
    if made.get("inputs") != here():
        sys.exit(f"{path}: this is the record of another map: it was made at commit {str(made.get('commit'))[:8]} from other sources or code "
                 f"than this tree has (inputs {made.get('inputs')}, here {here()}). Take the record of a build of this tree: "
                 f"`machines.py pull <run id>` of the run that built it, or `npm run data:linux`")
    old = linux.read()
    linux.dump(rec, linux.RECORD)
    if old is None:
        print(f"world/registry/linux-build.json: {len(rec['generated'])} generated cards, {len(rec['figures'])} cards with figures")
    else:
        for line in linux.differences(rec, old) or ["the same map as the record before"]:
            print(line.replace("only here", "new in the record").replace("only there", "no longer in the record"))


def pull(run: str | None) -> None:
    """The record a CI run uploaded: of the run given, or of the newest run of this branch whose record is of this
    tree's map (a run still going, or one that failed before its map was made, has none; a run of another commit has
    another map's, unless only text changed since)."""
    with tempfile.TemporaryDirectory() as tmp:
        if run:
            subprocess.run(["gh", "run", "download", run, "--name", ARTIFACT, "--dir", tmp], cwd=ROOT, check=True)
            return adopt(Path(tmp) / linux.BUILT.name)
        branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        runs = json.loads(subprocess.run(["gh", "run", "list", "--branch", branch, "--limit", "10", "--json", "databaseId,headSha"],
                                         cwd=ROOT, capture_output=True, text=True, check=True).stdout)
        want, seen = here(), []
        for r in runs:
            into = Path(tmp) / str(r["databaseId"])
            got = subprocess.run(["gh", "run", "download", str(r["databaseId"]), "--name", ARTIFACT, "--dir", str(into)], cwd=ROOT, capture_output=True, text=True)
            if got.returncode:
                seen.append(f"run {r['databaseId']} ({r['headSha'][:8]}): no record")
            elif (load(into / linux.BUILT.name).get("made") or {}).get("inputs") != want:
                seen.append(f"run {r['databaseId']} ({r['headSha'][:8]}): the record of another map")
            else:
                print(f"run {r['databaseId']} ({r['headSha'][:8]})")
                return adopt(into / linux.BUILT.name)
        sys.exit(f"none of the last {len(runs)} runs of {branch} has a record of this tree's map:\n  " + "\n  ".join(seen)
                 + "\nPush this tree and pull when its run has built the map, or make the Linux build here (npm run data:linux)")


def check() -> None:
    if not linux.BUILT.exists():
        sys.exit(f"{linux.BUILT.relative_to(ROOT)} is not there: this run's map stage did not finish (see the build step), so there is "
                 f"no record of this build to compare or to bring in")
    built, rec = load(linux.BUILT), linux.read()
    if rec is None or not linux.same(built, rec):
        print("::error title=the record of the Linux build is stale::" + REFRESH.replace("\n", "%0A"))
        for line in (linux.differences(built, rec) if rec else ["no record is committed"]):
            print("  " + line)
        sys.exit(REFRESH)
    print(f"the committed record is this build's: {len(rec['generated'])} generated cards, {len(rec['figures'])} cards with figures")


def key() -> None:
    """The committed record is of this tree's map: its `inputs` key is this tree's. What a machine that is not the
    Linux build can hold the record to without building (scripts/gate.sh; it was a few lines of Python inside the
    gate script until M326). It says nothing of the record's content: `check`, on CI, does."""
    rec = linux.read()
    was, now = ((rec or {}).get("made") or {}).get("inputs"), here()
    if was != now:
        sys.exit(f"record {was} this tree {now} DIFFERENT: the committed record of the Linux build (world/registry/linux-build.json) was made from "
                 f"another map than this tree makes: something the map is made of has changed since. Run `npm run data:linux` "
                 f"(it builds the map in the Linux container and brings its record in), then commit the record with the change")
    print(f"record {was} this tree {now} SAME")


def regions() -> None:
    """Every region's result of today's key is stored (.cache/regions): what a cache named by this map must hold."""
    from atlas import cache, mapstage  # noqa: PLC0415
    from atlas.world import World  # noqa: PLC0415
    keys = {name[7:]: key for name, key in mapstage.parts(World().without_text()).items() if name.startswith("region ")}
    missing = [name for name, key in sorted(keys.items()) if not (cache.REGION_DIR / f"{name}-{key}" / "result.pkl").exists()]
    if missing:
        sys.exit(f"no result of today's key is stored for {', '.join(missing)} ({len(keys) - len(missing)} of {len(keys)} regions are)")
    print(f"every region's result of today's key is stored: {len(keys)} regions")


def diff() -> None:
    if not linux.BUILT.exists():
        sys.exit("no map has been built here")
    built, rec = load(linux.BUILT), linux.read()
    if rec is None:
        sys.exit("no record is committed")
    made = built["made"]
    print(f"here: {made['system']} {made['machine']}, {made['libc']}, python {made['python']}; the record: {rec['made'].get('system')} "
          f"{rec['made'].get('machine')}, {rec['made'].get('libc')}, python {rec['made'].get('python')}, commit {str(rec['made'].get('commit'))[:8]}")
    if made["inputs"] != rec["made"].get("inputs"):
        print("the record is of another map than this tree's last build: sources or code the map is made of have changed since it was made")
    for line in linux.differences(built, rec, limit=40) or ["this machine's map is the record's"]:
        print(line)


def of(entities: Path, out: Path) -> None:
    """The record of a built entities.json (the deployed one, say): what a build's own record would have said. Who
    made it cannot be read from the data, so `made` is given: --system, --machine."""
    from atlas.world import World  # noqa: PLC0415
    cards = load(entities)
    kinds = ("division", "natural", "route", "place")
    sources = set(World().entities) | {i for i, e in cards.items() if e.get("kind") not in kinds}
    rec = linux.record(sources, cards, "")
    rec["made"] = {"system": ARGS.system, "machine": ARGS.machine, "from": str(entities)}  # no inputs key: it cannot be adopted, only read
    linux.dump(rec, out)
    print(f"{out}: {len(rec['generated'])} generated cards, {len(rec['figures'])} cards with figures")


def trace(a: Path, b: Path) -> None:
    """Two folders of stage digests (ATLAS_TRACE, atlas/trace.py): for each region, the stages at which the exact
    digests and the coarse digests first differ, and the values that differ there."""
    for fa in sorted(a.glob("*.json")):
        fb = b / fa.name
        if not fb.exists():
            continue
        ta, tb = load(fa), load(fb)
        exact = coarse = None
        for sa, sb in zip(ta, tb):
            ex = sorted(k for k in sa["changed"] if k in sb["changed"] and sa["changed"][k]["exact"] != sb["changed"][k]["exact"])
            co = sorted(k for k in sa["changed"] if k in sb["changed"] and sa["changed"][k]["coarse"] != sb["changed"][k]["coarse"])
            if ex and exact is None:
                exact = (sa["stage"], ex)
            if co and coarse is None:
                coarse = (sa["stage"], co)
        if exact is None:
            print(f"{fa.stem}: every stage's values are the same bits")
            continue
        print(f"{fa.stem}: bits first differ at {exact[0]} ({', '.join(exact[1][:6])})"
              + (f"; a decision first differs at {coarse[0]} ({', '.join(coarse[1][:6])})" if coarse else "; no decision differs"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("diff", "check", "key", "inputs", "machine", "regions", "pull", "adopt", "of", "trace"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--out", default=str(linux.BUILT.with_name("record-of.json")))
    ap.add_argument("--system", default="Linux")
    ap.add_argument("--machine", default="x86_64")
    global ARGS  # noqa: PLW0603
    ARGS = ap.parse_args()
    a = ARGS.args
    if ARGS.command == "diff":
        diff()
    elif ARGS.command == "check":
        check()
    elif ARGS.command == "key":
        key()
    elif ARGS.command == "inputs":
        print(here())
    elif ARGS.command == "machine":
        from atlas import cache  # noqa: PLC0415
        print(cache.digest(cache.machine()))
    elif ARGS.command == "regions":
        regions()
    elif ARGS.command == "pull":
        pull(a[0] if a else None)
    elif ARGS.command == "adopt" and len(a) == 1:
        adopt(Path(a[0]))
    elif ARGS.command == "of" and len(a) == 1:
        of(Path(a[0]), Path(ARGS.out))
    elif ARGS.command == "trace" and len(a) == 2:
        trace(Path(a[0]), Path(a[1]))
    else:
        ap.error("see the usage above")


if __name__ == "__main__":
    main()
