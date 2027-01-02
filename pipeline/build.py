"""Build map data from world/ sources into public/data/.

    python pipeline/build.py                  # build: the map where its inputs changed (regions from .cache), then the cards
    python pipeline/build.py --only <region>  # rebuild just this region (a generator's name); the others come from .cache, even if out of date
    python pipeline/build.py --text           # the cards alone; stops if the map is out of date (seconds)
    python pipeline/build.py --lint           # the cards as a dry run on the last map: every problem a build would stop on, nothing written
    python pipeline/build.py --check          # the checks of the sources alone
    python pipeline/build.py --audit-map      # every region from nothing, compared with its stored result; writes no data (minutes)

Exit status: 0 only for a build that stopped on nothing and has no warning. A build with warnings writes its data and
exits 3 (M326: it used to log them and say "done"; verify.py fails on them as before). A line of output that names a
person whose card is private is left out and counted (pipeline/tools/private_ids.py).

One pipeline (atlas/pipeline.py): the map stage (atlas/mapstage.py: regions in parallel, one process each, their log
lines carrying the region name; merge; what follows from the map) leaves an intermediate in .cache/map; the cards
stage (atlas/cardstage.py) runs from it and the write stage writes public/data. Every command is these same steps and
the same table of checks (atlas/checks.py); they differ in where they start and whether they write."""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))

import private_ids  # noqa: E402
from atlas import buildinfo, cardstage, careers, checks, common, mapstage, pins, pipeline  # noqa: E402, F401  (checks registers the table)
from atlas.common import log  # noqa: E402
from atlas.pipeline import Have  # noqa: E402
from atlas.world import World  # noqa: E402


WARNED = 3  # the exit status of a build that wrote its data and has warnings (scripts/linux.sh still takes its record: the map is made)


def lint(world: World) -> None:
    """--lint: the cards stage as a dry run on the map as last built, with every check of the cards and those that hold
    only publication, and the warnings of every step; exit 1 on any. It needs a map that has every card of the
    sources and whose layers are in public/data: without one it stops and names the command (the checks of the
    sources alone are --check, which needs no map)."""
    stored = mapstage.last()
    if stored is None:
        sys.exit("--lint: no map has been built, and the cards are checked on a map: run python pipeline/build.py (the checks of the "
                 "sources alone, which need none, are python pipeline/build.py --check and have passed)")
    why = mapstage.stale_because(world)
    if gone := [w for w in why if w.startswith("public/data/")]:
        sys.exit(f"--lint: the layers in public/data are not the stored map's ({gone[0]}" + (f" and {len(gone) - 1} more" if len(gone) > 1 else "")
                 + "): another build wrote them; run python pipeline/build.py")
    if lacking := cardstage.unmapped(world, stored):
        sys.exit(f"--lint: {len(lacking)} cards of the sources are not in the map yet (first: {lacking[0]}): run python pipeline/build.py "
                 "(regions that did not change come from .cache), then --lint")
    if why:
        log(f"the map is out of date ({'; '.join(why[:3])}{' …' if len(why) > 3 else ''}): the cards are checked on the last one")
    # the checks that hold only publication and need the sources alone (the debt ratchet): --lint lists them too
    problems = pipeline.problems(Have(frozenset({"sources"}), world=world), holds=("publish",))
    b, folder = cardstage.dry_run(world, stored)
    shutil.rmtree(folder, ignore_errors=True)
    problems += b.problems + common.WARNINGS
    for msg in problems:
        print("  -", msg)
    print(f"lint: {len(problems)} problems" if problems else "lint ok")
    sys.exit(1 if problems else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="the checks of the world sources, and stop")
    ap.add_argument("--lint", action="store_true",
                    help="--check, then the cards stage as a dry run with every check a build stops on; exits 1 on any problem")
    ap.add_argument("--text", action="store_true",
                    help="the cards stage alone, on the map as last built: card text, economy, elections, forces, people, "
                         "orders, conflicts (seconds); stops if anything the map is made of has changed")
    ap.add_argument("--fresh", action="store_true", help="ignore the cached map, regions and stages and recompute everything")
    ap.add_argument("--only", nargs="+", metavar="REGION", help="rebuild only these regions (a generator's name: world/generator/<name>.yaml)")
    ap.add_argument("--audit-map", action="store_true",
                    help="build every region (or those of --only) from nothing and compare each with its stored result, byte for "
                         "byte: exits 1 on a difference or a region with nothing stored to compare. Stores and writes nothing")
    ap.add_argument("--jobs", type=int, default=min(os.cpu_count() or 4, 8),
                    help="regions built at once, one process each (default: one per core, at most 8)")
    args = ap.parse_args()
    private_ids.filter_output()
    world = World()
    careers.loaded(world)  # its person files, parsed once
    for line in pins.lower():  # a count of known debt that fell takes its pin down with it (M327); a rise still fails
        log(line)
    names = {s["_region"] for s in world.generators}
    errors = pipeline.problems(Have(frozenset({"sources"}), world=world), holds=("build",))
    errors += [f"--only {n}: no world/generator/{n}.yaml" for n in args.only or () if n not in names]
    if errors:
        print("Source validation failed:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    log(f"sources ok: {len(world.divisions)} divisions, {len(world.features)} features, {len(world.routes)} routes, "
        f"{len(world.railways)} railways, {len(world.places)} places")
    if args.check:
        return
    if args.lint:
        return lint(world)
    if args.audit_map:
        found = mapstage.audit(world, args.jobs, args.only)
        for line in found:
            print("  -", line)
        print(f"audit: {len(found)} problems: a stored region is not what its key's inputs build (atlas/cache.py), or could not be compared" if found
              else f"audit ok: {len(args.only or names)} regions built from nothing are their stored results, byte for byte")
        sys.exit(1 if found else 0)
    made = False
    stored = None if args.fresh or args.only else mapstage.cached(world)
    if args.text:
        if stored is None:
            sys.exit("--text: the map is out of date (" + "; ".join(mapstage.stale_because(world)) + "): run a full build "
                     "(python pipeline/build.py; regions that did not change come from .cache)")
    elif stored is None:
        # why the map is made again, said once (M326: a gate that re-merged an unchanged map every run could not say why)
        why = ["--fresh was given"] if args.fresh else [f"--only {' '.join(args.only)} was given"] if args.only else mapstage.stale_because(world)
        log(f"map: made again, because {'; '.join(why[:6])}" + (f" … and {len(why) - 6} more" if len(why) > 6 else ""))
        stored, made = mapstage.make(world, args.jobs, args.fresh, args.only), True
    else:
        log("map: cached (nothing it is made of has changed)")
    # A map just made stays, whatever comes of the cards (N6): its layers are in public/data and its record in .cache.
    # If the cards stage stops, public/data has this map's layers and no cards until the fault is mended and
    # `--text` (or this command again) writes them; the output of the build before is gone with its map. It is
    # never half of one build and half of another.
    mapstage.keep()
    try:
        cardstage.run(world, stored, dry=False, write=True)
    except SystemExit:
        if made:
            log("the map is made and kept; public/data has no cards until this is mended: then python pipeline/build.py --text")
        raise
    buildinfo.write()  # public/data/build.json: the commit and the hash of every file just written (scripts/live-check.py)
    warnings = stored["warnings"] + [{"region": "", "message": m} for m in common.WARNINGS]
    if warnings:
        log(f"{len(warnings)} build warnings:")
        for w in warnings:
            log(f"  {w['region'] or 'build'}: {w['message']}")
        # the data is written (a tool may need it to mend the fault), and the build has not passed: no warning may stay
        print(f"build failed: {len(warnings)} warnings (listed above); public/data is written, and verify.py fails on them too", file=sys.stderr)
        sys.exit(WARNED)
    log("done")


if __name__ == "__main__":
    main()
