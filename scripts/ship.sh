#!/bin/sh
# Ship (M328): the gate, the commit, the push, the wait for CI and the check of the live site, as one command.
#
#   npm run ship -- "<commit message>"                 gate, commit, push, then wait for CI and check the site
#   npm run ship -- "<message>" --add <path> …         also commit this new (untracked) file; once a file
#   npm run ship -- "<message>" --add-all-new          also commit every new file it lists
#   npm run ship -- "<message>" --without-new          commit the tracked changes and leave the new files it lists
#   npm run ship -- "<message>" --no-wait              stop after the push
#   npm run ship -- --watch-only                       no commit: wait for the CI run of HEAD, then check the site
#   npm run ship -- "<message>" --dry-run              say every step, and run none that writes
#
# What it will not do: work on a branch other than main; commit with nothing to commit; commit past a gate that
# says FAIL; add a new file nobody named (it lists them and stops until each is named, all are taken, or all are left);
# add anything under .claude/ or scratch/, named or not; amend; force a push. The gate is scripts/gate.sh, whole.
#
# The commit is made as `git -c user.name=AndyUneducated commit`, its message the one given, then a blank line and
# the line `Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>`.
#
# The wait: the run of the workflow Deploy for that commit is found and watched with `gh run watch`, then
# scripts/live-check.py --wait asks the site until it serves that commit's build. One line (time, commit, the
# run's conclusion, PASS or FAIL of the live check) is added to scratch/ship.log and printed. --no-wait after a
# push and --watch-only in the background is how a coordinator goes on working while CI runs.
#
# Exit: 0 only when every stage asked for passed. 2 a refusal before anything was run; 3 the gate failed (nothing
# committed); 4 the commit or the push failed (it says which: after a failed push the commit stands, unpushed);
# 5 CI did not succeed; 6 CI succeeded and the live site is not this commit's build.
cd "$(dirname "$0")/.." || exit 1

NAME=AndyUneducated
TRAILER="Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>"
WORKFLOW=deploy.yml
LOG=scratch/ship.log
LIVE_WAIT=${SHIP_LIVE_WAIT:-900}     # seconds the live check keeps asking after CI ends

MSG=""; HAVE_MSG=; DRY=; WAIT=1; WATCH_ONLY=; ALL_NEW=; WITHOUT_NEW=
ADDS=$(mktemp) || exit 1; NEW=$(mktemp) || exit 1; MSGFILE=$(mktemp) || exit 1
trap 'rm -f "$ADDS" "$NEW" "$MSGFILE"' EXIT
usage() { echo 'usage: npm run ship -- "<commit message>" [--add <path> …] [--add-all-new | --without-new] [--no-wait] [--dry-run]' >&2
          echo '       npm run ship -- --watch-only' >&2; exit 2; }
while [ $# -gt 0 ]; do
  case "$1" in
    --add) [ $# -ge 2 ] || usage; printf '%s\n' "${2#./}" >> "$ADDS"; shift ;;
    --add-all-new) ALL_NEW=1 ;;
    --without-new) WITHOUT_NEW=1 ;;
    --no-wait) WAIT= ;;
    --watch-only) WATCH_ONLY=1 ;;
    --dry-run) DRY=1 ;;
    --amend|--force|-f|--force-with-lease|--no-verify) echo "refused: ship never amends, forces or skips a check ($1)" >&2; exit 2 ;;
    -*) usage ;;
    *) [ -z "$HAVE_MSG" ] || usage; MSG=$1; HAVE_MSG=1 ;;
  esac
  shift
done
if [ -z "$PY" ]; then if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; fi
say() { echo "ship: $*"; }
refuse() { echo "ship: refused: $*" >&2; exit 2; }

watch() {  # watch <commit>: wait for its CI run, check the live site, write the one line; exit status as the header says
  sha=$1; short=$(git rev-parse --short "$sha")
  if [ -n "$DRY" ]; then
    say "would wait for the run of $WORKFLOW for the commit (now $short; gh run list --commit, then gh run watch --exit-status)"
    say "would run $PY scripts/live-check.py --wait $LIVE_WAIT, and add one line to $LOG"
    return 0
  fi
  command -v gh >/dev/null 2>&1 || { say "gh is not installed: the run cannot be watched"; return 5; }
  t0=$(date +%s); run=""; n=0
  while [ -z "$run" ] && [ $n -lt 18 ]; do  # the run appears some seconds after the push: three minutes at most
    run=$(gh run list --workflow "$WORKFLOW" --commit "$sha" --limit 1 --json databaseId --jq '.[0].databaseId' 2>/dev/null)
    [ -n "$run" ] || { n=$((n + 1)); sleep 10; }
  done
  mkdir -p scratch
  if [ -z "$run" ]; then
    line="$(date '+%Y-%m-%d %H:%M:%S') $short  ci: no run of $WORKFLOW found for this commit (is it pushed?)  live: not checked"
    echo "$line" >> "$LOG"; say "$line"; return 5
  fi
  say "watching run $run of $short (gh run watch)"
  gh run watch "$run" --exit-status --interval 30 > /dev/null 2>&1
  concl=$(gh run view "$run" --json conclusion --jq .conclusion 2>/dev/null)
  mins=$(( ($(date +%s) - t0) / 60 ))
  if [ "$concl" != success ]; then
    line="$(date '+%Y-%m-%d %H:%M:%S') $short  ci: ${concl:-unknown} (run $run, watched $mins min)  live: not checked"
    echo "$line" >> "$LOG"; say "$line"; return 5
  fi
  live=$("$PY" scripts/live-check.py --wait "$LIVE_WAIT" 2>&1 | tail -n 1); rc=$?
  case "$live" in PASS*) rc=0 ;; *) rc=6 ;; esac
  line="$(date '+%Y-%m-%d %H:%M:%S') $short  ci: success (run $run, watched $mins min)  live: $live"
  echo "$line" >> "$LOG"; say "$line"; return $rc
}

# ---- the refusals that cost nothing: before anything is run ---------------------------------------------------------
# SHIP_TEST_BRANCH can only make this refuse (the test of the refusal uses it): the real branch must be main as well
branch=$(git symbolic-ref --short -q HEAD)
[ "$branch" = main ] && [ "${SHIP_TEST_BRANCH:-main}" = main ] \
  || refuse "the branch is ${SHIP_TEST_BRANCH:-${branch:-no branch (a detached HEAD)}}, not main"

if [ -n "$WATCH_ONLY" ]; then
  [ -z "$HAVE_MSG" ] && [ ! -s "$ADDS" ] && [ -z "$ALL_NEW" ] || refuse "--watch-only commits nothing: give it no message and no files"
  watch "$(git rev-parse HEAD)"; exit $?
fi
[ -n "$HAVE_MSG" ] && [ -n "$(printf '%s' "$MSG" | tr -d '[:space:]')" ] || usage
[ -z "$ALL_NEW" ] || [ -z "$WITHOUT_NEW" ] || refuse "--add-all-new and --without-new say opposite things"

never() { case "$1" in .claude|.claude/*|scratch|scratch/*) return 0 ;; esac; return 1; }
while IFS= read -r p; do
  never "$p" && refuse "$p is under .claude/ or scratch/: never committed"
  [ -e "$p" ] || refuse "--add $p: no such file"
done < "$ADDS"
if staged=$(git diff --cached --name-only | grep -E '^(\.claude|scratch)/'); then
  refuse "already staged, and never committed: $(echo "$staged" | tr '\n' ' ')(take it out of the index first)"
fi

# the new files: untracked and not ignored (scratch/ is ignored; .claude/ is left out here by name)
git ls-files --others --exclude-standard | grep -v -E '^(\.claude|scratch)/' > "$NEW"
UNNAMED=$(mktemp) || exit 1; TAKEN=$(mktemp) || exit 1
trap 'rm -f "$ADDS" "$NEW" "$MSGFILE" "$UNNAMED" "$TAKEN"' EXIT
while IFS= read -r p; do
  if [ -n "$ALL_NEW" ]; then echo "$p" >> "$TAKEN"; continue; fi
  hit=
  while IFS= read -r a; do case "$p" in "$a"|"${a%/}"/*) hit=1 ;; esac; done < "$ADDS"
  if [ -n "$hit" ]; then echo "$p" >> "$TAKEN"; else echo "$p" >> "$UNNAMED"; fi
done < "$NEW"
while IFS= read -r a; do  # a path named that is no new file: tracked already (then -u takes it) or ignored (then it is refused)
  git ls-files --error-unmatch -- "$a" >/dev/null 2>&1 && continue
  grep -q -F -x -e "$a" "$TAKEN" 2>/dev/null && continue
  grep -q -e "^$(printf '%s' "${a%/}" | sed 's/[][\.*^$]/\\&/g')/" "$TAKEN" 2>/dev/null && continue
  refuse "--add $a: git ignores it, or it holds no new file"
done < "$ADDS"

say "never added, named or not: .claude/ and scratch/"
if [ -s "$TAKEN" ]; then say "new files that will be added ($(wc -l < "$TAKEN" | tr -d ' ')):"; sed 's/^/    /' "$TAKEN"; fi
if [ -s "$UNNAMED" ]; then
  say "new files nobody named ($(wc -l < "$UNNAMED" | tr -d ' ')); they are NOT added:"; sed 's/^/    /' "$UNNAMED"
  [ -n "$WITHOUT_NEW" ] || refuse "name each with --add <path>, take all with --add-all-new, or leave all with --without-new"
fi
if git diff --quiet HEAD -- . ':!.claude' ':!scratch' && [ ! -s "$TAKEN" ]; then
  refuse "nothing to commit: no tracked file is changed and no new file is named"
fi
say "tracked files changed: $(git diff --name-only HEAD -- . ':!.claude' ':!scratch' | wc -l | tr -d ' ')"

printf '%s\n' "$MSG" > "$MSGFILE"
case "$MSG" in *"$TRAILER") ;; *) printf '\n%s\n' "$TRAILER" >> "$MSGFILE" ;; esac

# ---- the gate ------------------------------------------------------------------------------------------------------
if [ -n "$DRY" ]; then
  say "would run the gate: sh scripts/gate.sh (and stop on FAIL)"
  say "would stage: git add -u -- . ':!.claude' ':!scratch'$([ -s "$TAKEN" ] && echo ', then git add -- each new file listed above')"
  say "would commit: git -c user.name=$NAME commit -F <message>, the message being:"; sed 's/^/    | /' "$MSGFILE"
  say "would push: git push origin main"
  if [ -n "$WAIT" ]; then watch HEAD; else say "would not wait (--no-wait): npm run ship -- --watch-only does it later"; fi
  say "dry run: nothing was run, staged, committed or pushed"
  exit 0
fi
say "the gate (sh scripts/gate.sh)"
if ! sh scripts/gate.sh; then
  say "the gate says FAIL: nothing is staged, committed or pushed"; exit 3
fi

# SHIP_TEST_STOP_AFTER_GATE can only make this do less (the test that a failed gate commits nothing sets it, so that
# a gate which passed against expectation could not commit either)
[ -z "$SHIP_TEST_STOP_AFTER_GATE" ] || { say "the gate says PASS; stopping here (SHIP_TEST_STOP_AFTER_GATE): nothing is staged, committed or pushed"; exit 0; }

# ---- stage, commit, push -------------------------------------------------------------------------------------------
git add -u -- . ':!.claude' ':!scratch' || { say "git add failed: nothing committed"; exit 4; }
while IFS= read -r p; do git add -- "$p" || { say "git add $p failed: nothing committed"; exit 4; }; done < "$TAKEN"
if staged=$(git diff --cached --name-only | grep -E '^(\.claude|scratch)/'); then
  say "staged, and never committed: $staged: nothing committed"; exit 4
fi
git -c user.name="$NAME" commit -q -F "$MSGFILE" || { say "git commit failed: nothing pushed"; exit 4; }
sha=$(git rev-parse HEAD)
say "committed $(git rev-parse --short HEAD): $(git log -1 --format=%s | cut -c1-100)"
git push origin main || { say "the push failed: $(git rev-parse --short HEAD) is committed here and NOT pushed (git push origin main, then npm run ship -- --watch-only)"; exit 4; }
say "pushed"
if [ -z "$WAIT" ]; then say "not waiting (--no-wait): npm run ship -- --watch-only watches this commit's run"; exit 0; fi
watch "$sha"
