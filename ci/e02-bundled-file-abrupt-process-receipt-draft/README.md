# Dormant isolated file abrupt-process receipt

Scope: synthetic Linux process exits only. Original product and prior actual normal receipt 52702025001 remain unchanged. This candidate is not yet compiled or executed. It derives only two test source copies, not an App or production patch.

## Exact provenance

Product d47c8fd55d278680c34cc37ed590ad9e1f20786b / ci/e02-bundled-file-process-receipt-draft. Original helper 4baee7a7f29efee4e31ff955d580f441688fb272, original process fixture 469ca55783504bff905a2e788526e8f06391794f, source-pins c96c46fafc169a934ad53d3d34581d0117e579ac. CI donor 5beee5355b5ffe85c6f8686aebf1faa7d0fb9656 .github/workflows/duo-isolated-file-process-receipt.yml, blob bde9ace01f856d391a34670ed78b541f97b9917d. Generated test-only helper ed4ff1221598ba49946d2c7f9480d296e99e88b1 (8522 bytes) and fixture c8ac0aad368b4e70916cc744e2c7c1ba46358f26 (6192 bytes). Five selected source fingerprints and 11 reversible exact edits are in the recipe, pinned again by prepare.py. Exact replacements and inverse replay have been checked against historical source in evaluator and actual Python3 isolated in-memory replay. Both Python sources syntax-compiled; four negative helper edits (mutated input, duplicate anchor, wrong output hash, wrong edit count) rejected. Swift compiler was unavailable in this local workspace; no Swift compile or runtime claim yet.

On an approved separate isolated Linux run, regenerate the donor fixtures from its complete historical 40-pin admission and original selected five plus two source blobs first. Do not replace its source checks. In a fresh private controlled directory:

```sh
python3 -I -B prepare.py fixtures ABRUPT_EDITS.review.json abrupt-fixtures
```

Use the exact digest-pinned prior Linux Swift 6.4.3 x86_64 runner, network none, read-only generated fixture mount, no capabilities or privileges, private bounded /tmp. Change its compile workdir to the derived sources only:

```sh
umask 077
timeout 110s swiftc -swift-version 5 -parse-as-library -module-cache-path /tmp/module-cache ReadingWindow.swift ReaderLayout.swift ReadingRecord.swift StrictReadingRecordJSON.swift LibraryTexts.swift IsolatedRecordFile.swift FileRecordProcessReceiptChecks.swift -o /tmp/abrupt-fixture
timeout 120s python3 -I -B /fixture-tools/run.py
```

Mount the reviewed run.py read-only at /fixture-tools/run.py. A newly compiled owned, non-group/other-writable binary exactly at /tmp/abrupt-fixture is required. No runtime invocation if source/compiler admission or compile fails. Independent new CI wrapper review must apply aggregate caps covering compile + four pairs (per-process max 12 sec plus direct timeout/reap) and private cleanup. No raw output is admitted; runner checks an exact single marker with actual direct-child PID and expected exit code, suppresses all raw process stderr/stdout, and only emits fixed aggregate labels. Do not rerun the source-only candidate as a product or simulator test.

## Test-specific abrupt checkpoints (second write only)

All cases run in distinct mode0700 fresh /tmp/duo-record-file.* directories; no live records, app container, UserDefaults, external providers or user files. Initial seed/page transition and stale-image rejection preserve the donor logic before the second, typed visited-append publication.

- GRACEFUL: normal writer rc0 and independent readback; no temp, expected visited record. Test-copy positive control; separate from the original actual receipt.
- PRE_RENAME: file write/fsync, staged raw/current identity gates completed, then direct _exit(71) before rename. Reader observes exact settled page1 bytes and exact pending visited candidate in one canonical private temp; no publication acknowledgment. Does not adopt/delete/retry the staged candidate.
- POST_RENAME_PRE_DIRSYNC: rename success and published flag set, then direct _exit(72) before directory fsync. Fresh reader observes new exact typed visited record and zero temp. Writer never returned successful publication.
- POST_DIRSYNC_PRE_READBACK: directory fsync success, then direct _exit(73) before writer's final readback. Fresh reader observes new exact visited record, no temp; no writer-return acknowledgment.

The host independently compares every member's bytes, inode/mode/uid/nlink/size and change timestamps before and after each reader, including the old staged temp. Reader is another actual process; exact markers are checked against known Popen child IDs and exit statuses. Unexpected timeout/signal/marker/path/bytes remain red. Only the enclosing generated private directory is disposed of after each case. No arbitrary process signal or recovery/rollback action is exercised.

Limitations: the same kernel/filesystem remains live. Process _exit is not a host crash or power loss; acknowledged fsync is not proof of retained disk contents under power failure. Temp can survive prepublication exit; no production cleanup/reconciliation, hostile same-UID defense, cross-process CAS, owner binding, durable uncertainty latch, or app migration is established. Neither native App state, Simulator, PDF, EPUB nor optical evidence was tested. Do not claim any such acceptance.
