#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 0
temp=$(mktemp "${TMPDIR:-/tmp}/share-resilience.XXXXXXXX")
decoder=$(mktemp -d "${TMPDIR:-/tmp}/share-resilience-decoder.XXXXXXXX")
decoder=$(python3 -I -B -c 'import pathlib,sys;print(pathlib.Path(sys.argv[1]).resolve())' "$decoder")
trap 'rm -f -- "$temp"; rm -rf -- "$decoder"' EXIT
export D09_PREFLIGHT_DECODER_DIR="$decoder"
python3 -I -B ci/share-native-resilience-draft/share_resilience.py emit-run > "$temp"
bash "$temp" share
# Exactly the existing strict original gate; only after actual success and cleanup.
test -f citation-proof/run.log && test ! -L citation-proof/run.log && test -s citation-proof/run.log
python3 -I -B ci/d09_original_gate.py --case DuoReaderUITests/NativeShareTests/testFilesShareTXTAndRead >> citation-proof/run.log 2>&1
python3 -I -B ci/share-native-resilience-draft/share_resilience.py bind >> citation-proof/run.log 2>&1
