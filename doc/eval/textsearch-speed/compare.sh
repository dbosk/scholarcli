#!/bin/bash
# Time `scholar sessions grep` with two versions of scholar, one after the
# other, on the synthetic session of make_session.py, and compare outputs
# (issue #521).
#
# Usage: compare.sh WORK BASE_SRC BRANCH_SRC [PYTHON]
#   WORK        scratch directory holding cache/ and data/ (as made by
#               make_session.py) and receiving cmp/base and cmp/branch
#   BASE_SRC    a directory with the base version's `scholar` package
#   BRANCH_SRC  the same for the version to compare (e.g. CHECKOUT/src)
#   PYTHON      the interpreter with scholar's dependencies (default python3)
#
# Reads only WORK's scratch cache and data directories (SCHOLAR_CACHE_DIR,
# SCHOLAR_DATA_DIR); makes no request.  Run nothing else in WORK meanwhile.
set -u
WORK=$1 BASE=$2 BRANCH=$3 P=${4:-python3}
export SCHOLAR_CACHE_DIR=$WORK/cache SCHOLAR_DATA_DIR=$WORK/data
Q='"Opus 4.8" OR gpt-4* OR codex'
mkdir -p "$WORK/cmp/base" "$WORK/cmp/branch"
t() { name=$1; shift
  for side in base branch; do
    if [ $side = base ]; then path=$BASE; else path=$BRANCH; fi
    PYTHONPATH=$path /usr/bin/time -f "$name $side: %e s" \
      "$P" -m scholar sessions grep synth "$@" > "$WORK/cmp/$side/$name.txt" \
      2> "$WORK/cmp/$side/$name.err"
    tail -1 "$WORK/cmp/$side/$name.err"
  done
  cmp -s "$WORK/cmp/base/$name.txt" "$WORK/cmp/branch/$name.txt" \
    && echo "$name: same output" || echo "$name: OUTPUT DIFFERS"
}
t L "$Q" --status pending -L
t unknown "$Q" --unknown
t json "$Q" --json
t default "$Q"
t c 'model OR students' -c
t common 'model OR students' -L
t twogroups -e "$Q" -e 'evaluation OR benchmark*' -l
uptime
