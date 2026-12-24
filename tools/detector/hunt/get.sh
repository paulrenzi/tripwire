#!/bin/bash
# get.sh <url> <file>: resume-capable download
curl -sS -L --fail --retry 6 --retry-delay 5 -C - -A "dataset-download" -o "$2" "$1" && ls -la "$2"
