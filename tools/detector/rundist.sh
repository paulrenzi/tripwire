#!/bin/bash
# Three more day splits with the measured-distance flights held out, both recipes, one at a time.
cd /c/Users/paulm/tw-audio
for s in 0 1 3; do
  venv-torch/Scripts/python.exe -I -B cnn41.py C:/Users/paulm/tw-audio fraun 1200 $s > runs_dist/wide_fraun_$s.txt 2> runs_dist/wide_fraun_$s.err; echo "$(date +%H:%M:%S) wide fraun $s exit $?"
  venv-torch/Scripts/python.exe -I -B cnn40.py C:/Users/paulm/tw-audio fraun 1200 $s new > runs_dist/new_fraun_$s.txt 2> runs_dist/new_fraun_$s.err; echo "$(date +%H:%M:%S) new fraun $s exit $?"
done
cd step1 && ../venv-torch/Scripts/python.exe -I -B -W ignore fair41.py pairs 40 fraun > ../runs_dist/pairs.txt; echo "comparison exit $?"
