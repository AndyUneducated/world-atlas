#!/usr/bin/env python3
"""Is the deployed site this commit's build? (M326; it replaces a script edited by hand for every commit.)

    python scripts/live-check.py                 # the live site against HEAD
    python scripts/live-check.py --wait 1500     # ask again every 30 s for up to 1500 s (a deploy takes about 15 minutes)
    python scripts/live-check.py --files         # also download every data file and hash it (about 400 MB)
    python scripts/live-check.py --url http://localhost:4173   # another site (a `vite preview` of dist, say)

Every build writes public/data/build.json (pipeline/atlas/buildinfo.py): the commit, the system that built it, the
key of the map's inputs and the sha256 of every data file. This fetches the deployed one and prints PASS or FAIL
(exit 0 or 1) on what must hold:

  1. its `commit` is HEAD (whether its tree was clean is told, not held to);
  2. its `inputs` is the `inputs` of the committed record of the Linux build (world/registry/linux-build.json at
     HEAD): the site's map is the map the record describes;
  3. the files it serves are its own build's: manifest.json and warnings.json are fetched and hashed (with --files,
     every file), and each is the hash its build.json lists.

What is not compared, and why: the live site is built by CI on Linux, and a build on a Mac draws the map with other
last digits (docs/platforms.md), so entities.json and the layers of a Mac build are not expected to be byte-equal
to the live ones, and the time in manifest.json differs between any two builds. Between the two systems only `commit`
and `inputs` are expected to be equal. When the build in public/data is of the same system and commit as the live
one (a build in the Linux container), its hashes are compared too, file by file, and a difference fails; otherwise
the comparison is printed for the reader and decides nothing."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://world.anning.org"
SMALL = ("manifest.json", "warnings.json")  # fetched and hashed on every run
AGENT = {"User-Agent": "live-check", "Cache-Control": "no-cache"}


def fetch(url: str, into: "hashlib._Hash | None" = None) -> bytes:
    """The body at `url` (past any cache: a query that is new each time). With `into`, it is hashed as it comes and
    not kept."""
    req = urllib.request.Request(f"{url}?t={int(time.time())}", headers=AGENT)
    with urllib.request.urlopen(req, timeout=120) as r:
        if into is None:
            return r.read()
        while chunk := r.read(1 << 20):
            into.update(chunk)
        return b""


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def check(url: str, files: bool) -> tuple[list[str], list[str], bool]:
    """(what holds, what does not, whether waiting could mend it)."""
    good, bad = [], []
    head = git("rev-parse", "HEAD")
    try:
        live = json.loads(fetch(f"{url}/data/build.json"))
    except urllib.error.HTTPError as err:
        return good, [f"{url}/data/build.json: HTTP {err.code}" + (": the site was deployed by a build older than M326, which wrote no build.json, "
                                                                 "or it has not been deployed yet" if err.code == 404 else "")], True
    except (urllib.error.URLError, OSError, ValueError) as err:
        return good, [f"{url}/data/build.json: {err}"], True
    commit = str(live.get("commit"))
    if commit != head:
        older = subprocess.run(["git", "merge-base", "--is-ancestor", commit, head], cwd=ROOT, capture_output=True).returncode == 0
        bad.append(f"commit: the site is {commit[:8]}, HEAD is {head[:8]}" + (" (an earlier commit of this branch: the deploy of HEAD has not finished, or HEAD is not pushed)"
                                                                               if older else " (no commit this branch has behind it)"))
        return good, bad, older
    good.append(f"commit: the site is HEAD, {head[:8]}")
    # told, not held to: what CI leaves changed in its checkout before it builds is not known from here
    good.append("the site was built from " + ("a tree with changes to tracked files (told, not held to)" if live.get("dirty") else "a clean tree") + f", on {live.get('system')}")
    record = json.loads(git("show", "HEAD:world/registry/linux-build.json"))["made"]["inputs"]
    if live.get("inputs") == record:
        good.append(f"map: the site's map is the one the committed record of the Linux build describes (inputs {record})")
    else:
        bad.append(f"map: the site's map was made of inputs {live.get('inputs')}, the committed record of {record}")
    for name in sorted(live["files"]) if files else SMALL:
        h = hashlib.sha256()
        try:
            fetch(f"{url}/data/{name}", h)
        except (urllib.error.URLError, OSError) as err:
            bad.append(f"{name}: {err}")
            continue
        if h.hexdigest() == live["files"].get(name):
            good.append(f"{name}: the file served is the one its build lists")
        else:
            bad.append(f"{name}: the file served is not the one the site's build.json lists (a deploy half done, or a cache)")
    here = ROOT / "public" / "data" / "build.json"
    mine = json.loads(here.read_text(encoding="utf-8")) if here.exists() else None
    if mine is None:
        good.append("no build in public/data to compare with")
    else:
        names = sorted(set(mine["files"]) | set(live["files"]))
        other = [n for n in names if mine["files"].get(n) != live["files"].get(n)]
        same_build = mine.get("system") == live.get("system") and mine.get("commit") == commit and not mine.get("dirty")
        said = f"the build in public/data ({mine.get('system')}, {str(mine.get('commit'))[:8]}{', uncommitted changes' if mine.get('dirty') else ''}): {len(names) - len(other)} of {len(names)} files are byte-equal to the site's"
        if same_build:
            (bad if other else good).append(said + (f"; it is the same system and commit, so these should not differ: {', '.join(other)}" if other else ""))
        else:
            good.append(said + (f" (not held to: another system or tree; they differ in {', '.join(other)})" if other else ""))
    return good, bad, False


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default=SITE, help=f"the site (default {SITE})")
    ap.add_argument("--files", action="store_true", help="download and hash every data file, not only the small ones")
    ap.add_argument("--wait", type=int, default=0, metavar="SECONDS", help="while the site is an earlier commit, ask again every 30 s for this long")
    args = ap.parse_args()
    url, until = args.url.rstrip("/"), time.time() + args.wait
    while True:
        good, bad, may_mend = check(url, args.files)
        if not bad or not may_mend or time.time() >= until:
            break
        print(f"not yet: {bad[0]}; asking again in 30 s", flush=True)
        time.sleep(30)
    for msg in good:
        print("ok   " + msg)
    for msg in bad:
        print("FAIL " + msg)
    print(f"\n{'FAIL' if bad else 'PASS'}: {url} is {'not ' if bad else ''}the build of HEAD")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
