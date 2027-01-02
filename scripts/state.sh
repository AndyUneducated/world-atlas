#!/bin/sh
# Where the work stands, from the one file the coordinator works from (M328, docs/working-state.md).
#
#   npm run state                   the progress in a paragraph: when the file was updated, every unit with its status,
#                                   the owner's open questions with their defaults, the next step, the last ship
#   npm run state -- --skeleton     the empty file, to start scratch/STATE.md from
#   STATE=<file> sh scripts/state.sh    another file than scratch/STATE.md
#
# The file is scratch/STATE.md (not in git: it is working state, rewritten as work moves). Its headings are fixed,
# and this says which are missing (exit 1): a state file that has lost its shape answers nobody. It also says when
# more than five questions to the owner are open. It reads that file and scratch/ship.log and writes nothing.
cd "$(dirname "$0")/.." || exit 1
FILE=${STATE:-scratch/STATE.md}
HEADS="Order|Units|Files|Owner questions|Rulings|Next"

if [ "$1" = --skeleton ]; then
  cat <<'EOF'
# STATE
Updated: YYYY-MM-DD HH:MM. HEAD <commit>, <live or not>.

## Order
<the owner's order, word for word, with its date>

## Units
- <unit>: TODO | RUNNING | BACK | GATED | SHIPPED | LIVE | DROPPED, then what is true of it now in one line

## Files
- <agent or unit>: <the files it alone may edit>

## Owner questions
- [open] <unit>: <the question> | default: <what is done if no answer comes> | asked <when>

## Rulings
- <when> <what was ruled, by whom> (noticed: <key> where it settles a line of world/registry/noticed.yaml)

## Next
1. <the next step, exact enough for whoever reads this after the context is gone>
EOF
  exit 0
fi
[ $# -eq 0 ] || { echo "usage: sh scripts/state.sh [--skeleton]" >&2; exit 2; }
[ -f "$FILE" ] || { echo "state: $FILE is not there (npm run state -- --skeleton > $FILE starts it)"; exit 1; }

missing=$(echo "$HEADS" | tr '|' '\n' | while IFS= read -r h; do grep -q -x "## $h" "$FILE" || printf '%s; ' "$h"; done)
section() { awk -v want="## $1" '$0 == want { on = 1; next } /^## / { on = 0 } on && NF' "$FILE"; }

grep -m 1 '^Updated' "$FILE" || echo "(no line beginning Updated)"
if [ -n "$missing" ]; then
  echo "state: $FILE lacks the headings: ${missing%; } (its shape is in docs/working-state.md; npm run state -- --skeleton prints it)"
  exit 1
fi
echo "Units:"
section Units | sed 's/^/  /' | cut -c1-220
section Units | awk '{ for (i = 1; i <= NF; i++) if ($i ~ /^(TODO|RUNNING|BACK|GATED|SHIPPED|LIVE|DROPPED)[,.;:]?$/) { sub(/[,.;:]$/, "", $i); n[$i]++; break } }
  END { s = ""; for (k in n) s = s (s == "" ? "" : ", ") n[k] " " k; print "  in all: " (s == "" ? "no unit says its status" : s) }'
open=$(section "Owner questions" | grep -c '^- \[open\]')
echo "Owner questions open: $open"
section "Owner questions" | grep '^- \[open\]' | sed 's/^/  /' | cut -c1-220
[ "$open" -le 5 ] || echo "  more than five are open: put the rest to the owner as defaults taken, or rule on them (docs/working-state.md)"
echo "Next: $(section Next | head -n 1 | cut -c1-220)"
[ -f scratch/ship.log ] && echo "Last ship: $(tail -n 1 scratch/ship.log | cut -c1-220)"
exit 0
