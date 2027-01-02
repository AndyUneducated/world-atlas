#!/bin/sh
# scripts/look.sh is a privacy boundary: it searches world/ and leaves one file out, always. This holds it to that
# (M326; part of scripts/gate.sh). Each case that must be refused searches for a text no file has and throws the
# output away, so that a boundary that failed would still show nothing.
cd "$(dirname "$0")/../.." || exit 1
V=democratic-people-s-republic-3.yaml
NONE=zz-no-file-has-this-text-zz
bad=0
refused() {  # refused <what> <arguments …>: look.sh must exit 2 and say "refused"
  what=$1; shift
  msg=$(sh scripts/look.sh "$@" 2>&1 >/dev/null); rc=$?
  if [ $rc -eq 2 ] && [ "$msg" = "refused: that file is withheld" ]; then echo "ok   refused: $what"; else echo "FAIL not refused (exit $rc): $what"; bad=1; fi
}
refused "the file by its path" -c "$NONE" "world/people/cards/$V"
refused "the file by a path that goes round (cards/../cards)" -c "$NONE" "world/people/cards/../cards/$V"
refused "the file by a path from ./" -c "$NONE" "./world/people/cards/$V"
refused "the file by its whole path" -c "$NONE" "$PWD/world/people/cards/$V"
refused "the file named before the pattern" "world/people/cards/$V" -c "$NONE"
refused "the file among other paths" -c "$NONE" "world/people/cards/$V" world/conflicts.yaml
msg=$(sh scratch/m319/look.sh -c "$NONE" "world/people/cards/$V" 2>&1 >/dev/null); rc=$?
if [ -f scratch/m319/look.sh ]; then
  if [ $rc -eq 2 ] && [ "$msg" = "refused: that file is withheld" ]; then echo "ok   refused: the old path scratch/m319/look.sh"; else echo "FAIL the old path scratch/m319/look.sh does not refuse (exit $rc)"; bad=1; fi
fi
# the unit file of the same base name is not withheld: searched by its own path, and in the second pass of its folder
n=$(sh scripts/look.sh -c "" "world/military/$V" 2>/dev/null | cut -d: -f2)
if [ "${n:-0}" -gt 0 ]; then echo "ok   searched: world/military/$V by its path ($n lines)"; else echo "FAIL world/military/$V is not searched by its path"; bad=1; fi
if sh scripts/look.sh -l "" world/military 2>/dev/null | grep -q -x "world/military/$V"; then echo "ok   searched: world/military/$V with its folder"
else echo "FAIL world/military/$V is left out of a search of world/military"; bad=1; fi
[ $bad -eq 0 ] && echo "look.sh refuses the withheld file by every path tried, and searches the unit file of the same name"
exit $bad
