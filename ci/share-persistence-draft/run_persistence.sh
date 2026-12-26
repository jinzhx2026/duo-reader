#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 1
case "$1" in share|open) ;; *) exit 2;; esac
temp=$(mktemp "${TMPDIR:-/tmp}/share-persistence.XXXXXXXX")
trap 'rm -f -- "$temp"' EXIT
python3 -I -B ci/share-persistence-draft/persistence.py emit-run > "$temp"
bash "$temp" "$1"
# Additional strict encoded sample gate only after complete original runner
# (including actual case, source re-read, host persistence and cleanup) passes.
test -f citation-proof/run.log && test ! -L citation-proof/run.log && test -s citation-proof/run.log
case "$1" in
  share) caseid=DuoReaderUITests/NativeShareTests/testFilesShareTXTAndRead ;;
  open) caseid=DuoReaderUITests/NativeShareTests/testFilesOpenTXTAndRead ;;
esac
python3 -I -B ci/d09_original_gate.py --case "$caseid" >> citation-proof/run.log 2>&1
