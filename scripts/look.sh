#!/bin/sh
# The one way an agent searches under world/: grep with the withheld file excluded, always.
#   sh scripts/look.sh [grep options] PATTERN [path under world/ …]     (default path: world/)
# The withheld file is world/people/cards/democratic-people-s-republic-3.yaml, and only that one. A unit file of the
# same base name, world/military/democratic-people-s-republic-3.yaml, is NOT withheld (owner's word, 2027-01-01): it is
# searched when the path is world/, world/military or the file itself. grep's --exclude goes by base name, so that file
# is searched in a second pass. Any other argument that names the base name is refused.
# It is a privacy boundary, in git since M326 (it was scratch/m319/look.sh, which still works and calls this): change
# what it refuses only on the owner's word, and keep the refusals that scripts/gate.sh tests on every run.
cd "$(dirname "$0")/.." || exit 1
V=democratic-people-s-republic-3.yaml
M=world/military/$V
last=""; for a in "$@"; do last="$a"; done
for a in "$@"; do case "$a" in "$M") ;; *"$V"*) echo "refused: that file is withheld" >&2; exit 2;; esac; done
case "$last" in
  "$M") exec grep -Hn "$@";;
  world/*|world) ;;
  *) set -- "$@" world/; last=world/;;
esac
grep -rn --exclude="$V" "$@"; r1=$?
r2=1
case "$last" in
  world|world/|world/military|world/military/)
    # the same options and pattern, on the unit file alone: drop the last argument (the path) and name the file
    n=$#; i=1; for a in "$@"; do if [ $i -lt $n ]; then set -- "$@" "$a"; fi; shift; i=$((i+1)); done
    grep -Hn "$@" "$M"; r2=$?;;
esac
[ $r1 -eq 0 ] || [ $r2 -eq 0 ]
