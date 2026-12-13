#!/bin/sh
# Compare the audit tables of the base and the branch of #678 on copies
# of review sessions.
#
# Usage: measure.sh BASE_SRC BRANCH_SRC SESSION...
#
# BASE_SRC and BRANCH_SRC are the tangled `src` directories of two
# checkouts (the base commit and the branch).  Each SESSION is a session
# name, a file NAME.json in SESSIONS (default: Scholar's session
# directory).  Every session is copied to a scratch directory before it
# is read, and the copy is deleted afterwards; nothing is ever written to
# SESSIONS.  SCRATCH holds the copy, the dumps and the scratch cache; by
# default it is a new mktemp -d directory, removed on exit (a SCRATCH
# given is kept).  PYTHON defaults to python3.
#
# prefilter.py tells which sessions can change at all, so that only
# those need naming:
#   for f in "$SESSIONS"/*.json; do cp "$f" x.json;
#     python3 -I prefilter.py x.json "$(basename "$f")"; done
set -e
base=${1:?usage: measure.sh BASE_SRC BRANCH_SRC SESSION...}
branch=${2:?usage: measure.sh BASE_SRC BRANCH_SRC SESSION...}
shift 2
here=$(cd "$(dirname "$0")" && pwd)
python=${PYTHON:-python3}
sessions=${SESSIONS:-$HOME/.local/share/scholar/review_sessions}
if [ -n "$SCRATCH" ]; then
  scratch=$SCRATCH
else
  scratch=$(mktemp -d)
  trap 'rm -rf "$scratch"' EXIT
fi
mkdir -p "$scratch/data" "$scratch/cache"
for name in "$@"; do
  for side in base branch; do
    if [ "$side" = base ]; then src=$base; else src=$branch; fi
    cp "$sessions/$name.json" "$scratch/data/run.json"
    SCHOLAR_DATA_DIR=$scratch/data SCHOLAR_CACHE_DIR=$scratch/cache \
      PYTHONPATH=$src "$python" "$here/dump.py" "$scratch/data/run.json" \
      > "$scratch/$side.json" 2> "$scratch/$side.err"
  done
  "$python" "$here/compare.py" "$scratch/base.json" "$scratch/branch.json" \
    "$name"
  rm -f "$scratch/data/run.json" "$scratch/base.json" "$scratch/branch.json"
done
