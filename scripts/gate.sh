#!/bin/sh
# The gate (M326): the one list of what must pass before a commit is pushed, and the list CI runs before it deploys.
#
#   npm run gate              the whole gate (about a minute and a half when only text changed; four minutes when the
#                             map is merged again and its layers packed; longer when regions are rebuilt)
#   npm run gate -- --fast    the checks that need no build (about 11 seconds): run it before every commit
#   sh scripts/gate.sh --ci   the whole gate as CI runs it (.github/workflows/deploy.yml)
#
# Every step's exit status counts. One line is printed per step (name, exit status, seconds, the last line of its
# output), then PASS or FAIL, and the script exits non-zero if any step failed or could not be run. Each step's whole
# output is in scratch/gate/<step>.log (not in git); a failed step's last lines are printed. Each proof is made once:
#
#   tsc, schema, layer   the site's types, its generated types, its reading layer
#   look                 the search that leaves the withheld file out still refuses it (pipeline/tests/look-test.sh)
#   workflow             the working method's tools do what they say: the screening of subagents' records flags what
#                        it should and passes what is one step away, the register of things noticed only shrinks by a
#                        ruling (pipeline/tests/workflow.py, M328; it needs no build)
#   tilestore            the store of packed tiles takes an archive only when it is the one a pack would write: the
#                        same layers, command, tiles.py and tippecanoe, and the file its record names; anything else
#                        packs (pipeline/tests/tilestore.py, M332; a made-up map and a stand-in packer, it needs no build)
#   check                --fast only: the checks of the sources (the whole gate's build runs them first, and stops on them)
#   linuxkey             the committed record of the Linux build was made from this tree's map (not in CI: see record)
#   build                the build: the map where its inputs changed, then the cards, with every check a build stops
#                        on; it fails on a warning too
#   record               CI only: the committed record is exactly what this Linux build generated
#   verify               every check of the table on the files as written, with those that hold only publication (a
#                        stale picture, the debt ratchet), and a second run of the cards, byte for byte. A check that
#                        says SKIPPED fails the gate
#   site                 every card against its kind in JavaScript, and every reader of the site over every card
#   plant                the planted faults: the checks refuse what they should (pipeline/tests/planted.py)
#   faults               the planted faults of the sources: every part of the sources' check is called and refuses its
#                        fault, and no check alters the world the map is then made from (pipeline/tests/faults.py, M331)
#   mapkey               the map's cache key leaves out nothing the map is made by: what ran to make each stored region
#                        and the map, and what was read of schema/, is all in the key (pipeline/tests/mapkey.py, M327)
#   tiles                the display layers packed into atlas.pmtiles; nothing to do when the archive is this map's.
#                        With ATLAS_TILES_REUSE=1 (CI, when the repository variable says so) the archive of an earlier
#                        pack of the very same layer files is taken from .tiles-store/ instead (pipeline/tiles.py)
#   sitebuild            npm run build
#
# Steps that only read run side by side; the three that write public/data or dist (build, tiles, sitebuild) run in that
# order, each beside nothing that reads what it writes. tiles runs after verify because it removes files verify reads.
# When the archive is already this map's, tiles writes nothing and sitebuild runs beside verify.
# What is not here, and why: `build.py --lint` (its rows are the build's and verify's), `--text` and a second verify
# (verify's own second run compares the bytes), a count of `{{` (a row of the table). See docs/engineering.md.
cd "$(dirname "$0")/.." || exit 1

MODE=full
CI_MODE=
for a in "$@"; do
  case "$a" in
    --fast) MODE=fast ;;
    --ci) CI_MODE=1 ;;
    *) echo "usage: sh scripts/gate.sh [--fast] [--ci]" >&2; exit 2 ;;
  esac
done
if [ -z "$PY" ]; then if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python; fi; fi
G=scratch/gate
mkdir -p "$G" || exit 1
rm -f "$G"/*.log "$G"/*.rc "$G"/*.s
HISTORY="$G/history.txt"
START=$(date +%s)
ORDER=""

# what is shown of a step's output leaves out any line that names a person whose card is private
shown() { "$PY" pipeline/tools/private_ids.py; }

line() {  # one step's line: name, exit status, seconds, the last line of its output
  n=$1; rc=$(cat "$G/$n.rc" 2>/dev/null); s=$(cat "$G/$n.s" 2>/dev/null)
  case "$rc" in
    not-run) printf '%-10s NOT RUN: %s\n' "$n" "$(cat "$G/$n.log")" ;;
    *) printf '%-10s exit %s  %4s s  %s\n' "$n" "${rc:-?}" "${s:-?}" "$(grep -v '^[[:space:]]*$' "$G/$n.log" 2>/dev/null | tail -n 1 | shown | cut -c1-150)" ;;
  esac
}

run() {  # run <name> <command …>: the step, its status and seconds on file, its line printed as it ends
  n=$1; shift; s=$(date +%s)
  "$@" > "$G/$n.log" 2>&1
  echo $? > "$G/$n.rc"; echo $(( $(date +%s) - s )) > "$G/$n.s"
  line "$n"
}
step() { ORDER="$ORDER $1"; run "$@"; }         # in its turn
beside() { ORDER="$ORDER $1"; run "$@" & }      # beside the steps around it, until the next `wait`
not_run() { ORDER="$ORDER $1"; echo not-run > "$G/$1.rc"; echo "$2" > "$G/$1.log"; line "$1"; }
ok() { for n in "$@"; do [ "$(cat "$G/$n.rc" 2>/dev/null)" = 0 ] || return 1; done; }

finish() {
  failed=""
  for n in $ORDER; do ok "$n" || failed="$failed $n"; done
  if [ -n "$CI_MODE" ]; then  # CI keeps no file: every step's whole output, folded, in the order the steps began
    for n in $ORDER; do echo "::group::$n: exit $(cat "$G/$n.rc")"; cat "$G/$n.log"; echo "::endgroup::"; done
  fi
  for n in $failed; do
    [ "$(cat "$G/$n.rc")" = not-run ] && continue
    echo; echo "---- $n failed (exit $(cat "$G/$n.rc")); the end of $G/$n.log:"
    # of verify: the checks that failed or were skipped, each with its offenders, and its last two lines
    { if [ "$n" = verify ]; then awk '/^(FAIL|SKIPPED)/ { p = 1; print; next } /^  / { if (p) print; next } { p = 0 }' "$G/$n.log" | head -n 60; tail -n 2 "$G/$n.log"
      elif [ "$n" = plant ] || [ "$n" = faults ]; then grep -A 2 '^\[FAIL' "$G/$n.log" | head -n 40; tail -n 1 "$G/$n.log"
      else tail -n 15 "$G/$n.log"; fi; } | shown | cut -c1-400
  done
  total=$(( $(date +%s) - START ))
  echo
  {
    echo "######## gate ($MODE${CI_MODE:+, ci}) $(date '+%Y-%m-%d %H:%M:%S'), $(git rev-parse --short HEAD 2>/dev/null)"
    for n in $ORDER; do line "$n"; done
    if [ -z "$failed" ]; then echo "PASS: every step passed, $total s"; else echo "FAIL:$failed ($total s)"; fi
  } >> "$HISTORY"
  if [ -z "$failed" ]; then echo "PASS  ($MODE gate, $total s; logs in $G/)"; exit 0; fi
  echo "FAIL  ($MODE gate, $total s):$failed   (logs in $G/)"
  exit 1
}

# ---- what needs no build -------------------------------------------------------------------------------------------
beside tsc npx tsc --noEmit -p .
beside schema npm run --silent check:schema
beside layer npm run --silent check:layer
beside look sh pipeline/tests/look-test.sh
beside workflow "$PY" pipeline/tests/workflow.py
beside tilestore "$PY" pipeline/tests/tilestore.py
if [ "$MODE" = fast ]; then
  beside check "$PY" pipeline/build.py --check
  beside linuxkey "$PY" pipeline/tools/machines.py key
  wait
  finish
fi
wait
if ! ok tsc schema layer look workflow tilestore; then
  for n in build verify site plant faults mapkey tiles sitebuild; do not_run $n "a step before it failed"; done
  finish
fi

# ---- the build (it writes public/data: nothing beside it reads that) ----------------------------------------------
if [ -z "$CI_MODE" ]; then
  beside linuxkey "$PY" pipeline/tools/machines.py key
  step build "$PY" pipeline/build.py
  wait
else
  # CI builds on Linux: there the committed record is held to what this very build generated, whatever the build
  # came to (with a stale record the build can stop on a link that is in fact right, and this step says so)
  step build "$PY" pipeline/build.py
  step record "$PY" pipeline/tools/machines.py check
fi
if ! ok build; then
  for n in verify site plant faults mapkey tiles sitebuild; do not_run $n "the build failed"; done
  finish
fi

# ---- the readers of the build, then what packs and bundles it ------------------------------------------------------
PLANT="$PY pipeline/tests/planted.py"
[ -f "${ATLAS_PRIVATE_IDS:-scratch/m248/villa-ids.txt}" ] || PLANT="$PLANT --no-private-list"
if "$PY" pipeline/tiles.py --packed > "$G/packed.txt" 2>&1; then
  # the archive is this map's already: tiles.py will write nothing, so it and the site build are readers too
  beside verify "$PY" pipeline/verify.py
  beside site npm run --silent test:site
  beside plant $PLANT
  beside faults "$PY" pipeline/tests/faults.py
  beside mapkey "$PY" pipeline/tests/mapkey.py
  beside tiles "$PY" pipeline/tiles.py --require
  beside sitebuild npm run --silent build
  wait
  finish
fi
beside verify "$PY" pipeline/verify.py
beside site npm run --silent test:site
beside mapkey "$PY" pipeline/tests/mapkey.py
[ -n "$CI_MODE" ] || { beside plant $PLANT; beside faults "$PY" pipeline/tests/faults.py; }  # a CI runner has less memory: there they run beside tiles
wait
if ! ok verify site; then
  [ -z "$CI_MODE" ] || { not_run plant "verify or the site test failed"; not_run faults "verify or the site test failed"; }
  not_run tiles "verify or the site test failed (tiles.py removes files verify.py reads)"
  not_run sitebuild "tiles was not run (the bundle would carry the unpacked layers)"
  finish
fi
[ -z "$CI_MODE" ] || { beside plant $PLANT; beside faults "$PY" pipeline/tests/faults.py; }
step tiles "$PY" pipeline/tiles.py --require
wait
if ok tiles; then step sitebuild npm run --silent build; else not_run sitebuild "tiles failed"; fi
finish
