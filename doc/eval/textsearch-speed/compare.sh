#!/bin/bash
# Time `scholar sessions grep` with two versions of scholar, one after the
# other, on the synthetic session of make_session.py, and compare their
# standard output, standard error and exit status (issue #521).
#
# Usage: compare.sh WORK BASE_SRC BRANCH_SRC [PYTHON]
#   WORK        scratch directory holding cache/ and data/ (as made by
#               make_session.py) and receiving cmp/base and cmp/branch
#               (NAME.txt, NAME.err, NAME.status; the timing in NAME.time)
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
    out=$WORK/cmp/$side/$name
    PYTHONPATH=$path /usr/bin/time -o "$out.time" -f "%e %x" \
      "$P" -m scholar sessions grep synth "$@" > "$out.txt" 2> "$out.err"
    read -r seconds status < <(tail -1 "$out.time")
    echo "$name $side: $seconds s, exit $status"
    echo "$status" > "$out.status"
  done
  same=yes
  for part in txt err status; do
    cmp -s "$WORK/cmp/base/$name.$part" "$WORK/cmp/branch/$name.$part" \
      || { same=no; echo "$name: $part DIFFERS"; }
  done
  [ $same = yes ] && echo "$name: same output, errors and exit status"
}
t L "$Q" --status pending -L
t unknown "$Q" --unknown
t json "$Q" --json
t default "$Q"
t c 'model OR students' -c
t common 'model OR students' -L
t twogroups -e "$Q" -e 'evaluation OR benchmark*' -l
uptime
