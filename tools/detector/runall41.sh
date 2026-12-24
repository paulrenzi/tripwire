#!/bin/bash
# Full wide runs, one at a time (each peaks near 9 GB on a 16 GB card).  A finished run is skipped only if its log says it ended well.
cd /c/Users/paulm/tw-audio; mkdir -p runs41
while read -r who seed; do
  n="wide_${who}_${seed}"; grep -q '^exit 0' "runs41/$n.log" 2>/dev/null && { echo "$n already done"; continue; }
  venv-torch/Scripts/python.exe -I -B cnn41.py C:/Users/paulm/tw-audio "$who" 1200 "$seed" > "runs41/$n.txt" 2> "runs41/$n.err"; rc=$?; echo "exit $rc" > "runs41/$n.log"; echo "$(date +%H:%M:%S) $n exit $rc"
done <<'L'
feb10 0
all_saarmets 3
all_batear 2
dji 1
ariel 0
may27 3
feb10 1
feb10 2
feb10 3
fraun 2
L
