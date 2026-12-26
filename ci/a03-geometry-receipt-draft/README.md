# Dormant distinct A03-GEO-1 encrypted receipt envelope

Place these four files at `ci/a03-geometry-receipt-draft/` for independent
review, alongside the exact reviewed `ci/a03-geometry-host-draft` (capture.py
SHA256 `88d5f850d8dca809e115d6fc2c7e1ebc94d79128a3df7848f9d8abce2d54277e`).
Public review parent `e3f0872bf09d988410641219b8a4d01973b7eb23`, exact
committed host tree `1f3dfa6220d55d5899e56845f463b3edd0e97bd1`. Offline
tests materialize this exact committed source, with no local working-tree
fallback. Future workflow must pin actual committed files and exact
activation parent; no activation
or historical receipt verifier modification here.

Version `A03-GEO-1`, two exact cases (mode `phone` or `fold`), experiment
`actual-a03-rtl-geometry-v1`, generated XCTest SHA256
`7348890820a1c117a8c2a39a6497f941e0c4b4a2b0d2482b1129c452c082ddde`.
Exact allowed members only: `01-ltr.mp4`, `02-rtl.mp4`, `run.log`,
`toolchain.txt`, `phone.json`, `displays.txt`, `clips.jsonl`, `checks.json`,
`summary.json`, `pts.txt`, plus manifest. No export/import clip names, raw
XCResult, keys, source files, extra archive entries or D09-1 relabel.
Manifest binds version, run, commit, intended case, experiment, generated
source digest, exact result, per-member bytes/SHA256, exact missing list,
and native binding (only for pass). A failed run can preserve partial
private diagnostic evidence; intended case is not a claim it executed,
`native` is null and cannot be reclassified as pass. Missing/empty members
are permitted only for fail; unsafe/malformed/oversized members fail closed.

Strict pass recomputes independent real host evidence: unique exact
experiment/case/ordered marker sequence, actual arm start/end timestamps
match untouched recorder request/result, boot freshness/command sequence,
exact fresh UUID/runtime and first-attempt strict cleanup (even neutral
later absence cannot pass), synthetic fixture identity and no sensor/Files
claim, actual one-test passed summary and iPhone17 display/runtime identity,
original native HEVC sample-table/decoded PTS count and timing gates reused
from unchanged reviewed `d09_original_gate.py` in an isolated A03-only
process, unique original pre-seal gate marker matches recomputation. No
old manifest can be used as input. Original footage still needs independent
visual review; sample receipt does not establish hardware sensor behavior.

## Future exact host activation and offline receipt verification
After separate workflow/runner review, exact public run/commit environment,
strict native result and verified age binary, create private 0700 transfer
folder and invoke (no workflow provided or activated here):

    bash ci/a03-geometry-receipt-draft/seal.sh <phone|fold> <pass|fail> <pinned-age-executable> <private-transfer-dir>

Wrapper uses only existing reviewed public age X25519 recipient, streams
canonical TAR straight to age, no plaintext archive on disk, validates
ciphertext header/size, publishes exactly one `object.age` without replacing
existing path, removes scratch/log. The receipt pack CLI rejects run/SHA
that do not match actual environment and checkout HEAD. Workflow must use
one shared native concurrency slot, exact one trigger/case, one encrypted
artifact only, never publish raw logs/videos/XCResult or key. If pass seal
fails, native/receipt must not be marked pass; no blind automatic downgrade
or replacement (caller may separately decide to seal failed diagnostic).

Offline receiver after independently obtaining exact artifact ZIP and
ciphertext SHA, expected run/commit/case and authorized private identity
path (identity never read/tested in this task):

    python3 -I -B ci/a03-geometry-receipt-draft/receipt.py verify <artifact.zip> --zip-sha <sha> --cipher-sha <sha> --mode <phone|fold> --run <run> --commit <sha> --identity <authorized-identity-path> --age <pinned-age-executable>

Uses unchanged historical ZIP one-entry `object.age` and ciphertext checks,
actual age authenticated decryption to anonymous temporary file (future
caller only), bounded exact TAR members and canonical padding/headers,
private temporary replay directory only for original table validation,
complete manifest hashes and strict native binding recomputation. No retained
plaintext path or raw content in CLI output; only verified result or generic
rejection. Existing historical D09 receiver source/allowed kinds unchanged.

Offline `python3 -B test_receipt.py <repo-root> -v`: six tests passed, actual
both-case manifest+stream pack/replay with synthetic metadata, unchanged
original sample gate, wrong run/case/commit, failed cleanup/boot/result,
sensor flag, arm mismatch, encoded dimensions/PTS omission, wrong original
gate, duplicate marker, D09 version, partial safe fail, TAR hash/duplicate/
extra/trailing/symlink, original ZIP validator with mocked authentication
(no key), exact public recipient/shell syntax. No actual age encryption or
decryption, no Swift/native run, no raw footage and no workflow/push.
