#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 0
temp=$(mktemp "${TMPDIR:-/tmp}/open-cleanup.XXXXXXXX")
trap 'rm -f -- "$temp"' EXIT
python3 -I -B ci/os-open-cleanup-draft/open_cleanup.py emit-run > "$temp"
bash "$temp" open
# Exactly the prior strict original gate; only after complete native + cleanup.
test -f citation-proof/run.log && test ! -L citation-proof/run.log && test -s citation-proof/run.log
python3 -I -B ci/d09_original_gate.py --case DuoReaderUITests/NativeShareTests/testFilesOpenTXTAndRead >> citation-proof/run.log 2>&1
python3 -I -B ci/os-open-cleanup-draft/open_cleanup.py bind >> citation-proof/run.log 2>&1
