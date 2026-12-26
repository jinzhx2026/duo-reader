#!/bin/bash
set -euo pipefail
test "$#" = 1 && test "$1" = --combined-hevc-disposable
python3 -I -B ci/cancel-deselect-draft/prepare.py apply-disposable
python3 -I -B -m unittest discover -s ci/d09 -q
python3 -I -B -m unittest discover -s ci/format-candidates -q
python3 -I -B -m unittest discover -s ci/txt-passage-d09 -q
# Only the exact disposable D09 runner compile timing and binary location
# change. Actual callback, storage, UI, HEVC recording, decoder and validator
# remain the same; no old result or reused evidence is allowed.
python3 -I -B ci/cancel-decoder-preflight-draft/decoder.py run-disposable
python3 -I -B ci/cancel-decoder-preflight-draft/decoder.py verify-log >>citation-proof/run.log 2>&1
python3 -I -B ci/d09_original_gate.py --case DuoReaderUITests/FilesRootTests/testExportCancelTwice >>citation-proof/run.log 2>&1
# Caller seals only the existing D09 ciphertext allowlist, after this exits.
