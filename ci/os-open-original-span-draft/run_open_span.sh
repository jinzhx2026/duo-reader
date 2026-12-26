#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 0
# Exact original Open route, cleanup, decoder and strict original sample gate already run here.
bash ci/os-open-native-resilience-draft/run_open.sh
python3 -I -B ci/os-open-original-span-draft/span.py bind >> citation-proof/run.log 2>&1
