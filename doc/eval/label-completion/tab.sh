#!/bin/sh
# Time a Tab press: a label completion in a new process, as zsh asks for it,
# against a completion that reads no session (the program's start alone).
#
# Usage: tab.sh SESSION [RUNS]
# Run from a checkout with SCHOLAR_DATA_DIR and SCHOLAR_CACHE_DIR set to
# scratch directories holding SESSION (measure.py makes one, "large").
# PYTHON defaults to python3.
session=${1:?usage: tab.sh SESSION [RUNS]}
runs=${2:-3}
python=${PYTHON:-python3}
for line in "scholar sessions decide $session --keep --tag " \
            "scholar sessions decide $session --source "; do
  i=0
  while [ "$i" -lt "$runs" ]; do
    start=$(date +%s.%N)
    choices=$(_SCHOLAR_COMPLETE=complete_zsh _TYPER_COMPLETE_ARGS="$line" \
      PYTHONPATH="$PWD/src" "$python" -c \
      "from scholar.cli import app; app(prog_name='scholar')" | wc -l)
    end=$(date +%s.%N)
    echo "$line: $(echo "$end - $start" | bc) s, $choices lines"
    i=$((i + 1))
  done
done
