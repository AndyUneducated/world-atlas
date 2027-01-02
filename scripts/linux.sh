#!/bin/sh
# The Linux build on this machine, in a container (M316, docs/platforms.md): what CI will build, before pushing.
#
#   npm run data:linux              the full build, then the record of the build brought into
#                                   world/registry/linux-build.json (pipeline/tools/machines.py adopt)
#   VERIFY=1 npm run data:linux     and verify.py on it, in the container. It reads the gigabyte of buildings whole:
#                                   with Docker Desktop's 8 GB it was killed (M316, 2026-12-30); give Docker 16 GB
#   sh scripts/linux.sh --text      any other build.py command instead of the full build, on the container's own map
#
# The container is CI's system by definition, not by likeness (scripts/linux.Dockerfile): Ubuntu 24.04, the Python
# build setup-python installs there (pipeline/python-version, which .github/workflows/deploy.yml reads too), the
# pinned libraries of pipeline/requirements.txt, and the same switch on numpy's per-processor routines.
# ATLAS_LINUX_PLATFORM chooses the processor: linux/arm64 (the default on an ARM Mac: native speed) or linux/amd64
# (CI's own; emulated on ARM). JOBS: regions built at once. Left unset, it follows the memory the container has
# (M327): one region per 5 GB, at most 4, so 1 with Docker Desktop's 8 GB (which holds one large region, as before),
# 3 with 16 GB (Docker Desktop: Settings, Resources, Memory), and the run says which. How many are built at once
# changes no result: each region is built from its own inputs whichever process builds it (CI builds 4 at once, and
# its record is the one this build is held to).
#
# The container's .cache is the Docker volume atlas-linux-cache, not this machine's .cache: a region's key names the
# system, processor, C library and Python that built it (atlas/cache.py), so the two would not be mistaken for each
# other, but each build clears the other's results of a region away.
#
# public/data is then a Linux build. On this machine `npm run test:site`, `python pipeline/tiles.py` and verify.py
# read it as they read any build; verify.py's two checks of the map (it is today's; a second run gives the same
# bytes) fail here, and rightly: this machine's own map is another. The build itself ran every check of the cards.
set -e
platform="${ATLAS_LINUX_PLATFORM:-linux/arm64}"
python="$(cat pipeline/python-version)"
image="atlas-linux:$python-${platform##*/}"
docker build -q --platform "$platform" --build-arg PYTHON_VERSION="$python" -t "$image" -f scripts/linux.Dockerfile pipeline >/dev/null
if [ "$#" -eq 0 ]; then
  # a build that wrote its data and has warnings exits 3 (build.py, M326): its map is made, so its record is still
  # brought in, and the run ends with that status; any other failure stops here, as before
  jobs='kb=$(sed -n "s/^MemTotal: *\([0-9]*\) kB.*/\1/p" "${MEMINFO:-/proc/meminfo}"); if [ -z "$JOBS" ]; then JOBS=$(( ${kb:-0} / 5000000 )); [ "$JOBS" -ge 1 ] || JOBS=1; [ "$JOBS" -le 4 ] || JOBS=4; fi; echo "regions built at once: $JOBS (memory here: $(( ${kb:-0} / 1000000 )) GB)"; '
  run="$jobs"'r=0; python pipeline/build.py --jobs "$JOBS" || r=$?; [ "$r" -eq 0 ] || [ "$r" -eq 3 ] || exit "$r"; python pipeline/tools/machines.py adopt .cache/map/build-record.json'
  if [ -n "$VERIFY" ]; then run="$run"' && python pipeline/verify.py --jobs "$JOBS"'; fi
  run="$run"'; s=$?; [ "$s" -eq 0 ] || exit "$s"; exit "$r"'
else
  run='python pipeline/build.py "$@"'
fi
exec docker run --rm --name "${ATLAS_LINUX_NAME:-atlas-linux-build}" --platform "$platform" \
  -e JOBS="${JOBS:-}" -e NPY_DISABLE_CPU_FEATURES="X86_V4 AVX512_ICL AVX512_SPR" \
  -v "$PWD":/w -v atlas-linux-cache:/w/.cache "$image" sh -c "set -e; $run" linux "$@"
