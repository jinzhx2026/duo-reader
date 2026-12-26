#!/bin/bash
set -euo pipefail
test "$#" = 1 && test "$1" = --combined-hevc-disposable
# Caller has already locked the exact formal parent and support hashes, and
# this workflow must use a clean detached, throwaway checkout.
python3 -I -B ci/cancel-deselect-draft/prepare.py apply-disposable
python3 -I -B -m unittest discover -s ci/d09 -q
python3 -I -B -m unittest discover -s ci/format-candidates -q
python3 -I -B -m unittest discover -s ci/txt-passage-d09 -q
# Existing runner preserves exact canonical donor, actual callback, two
# original recorder handshakes and strict new cancellation mark sequence.
bash ci/d09/run.sh --combined-cancel-hevc
# Only native success reaches this stricter original encoded-frame check.
# All evidence stays in the existing private allowlisted log before sealing.
python3 -I -B ci/d09_original_gate.py --case DuoReaderUITests/FilesRootTests/testExportCancelTwice >>citation-proof/run.log 2>&1
# Caller, not this wrapper, invokes the existing ciphertext-only D09 sealer.
