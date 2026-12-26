# Dormant F04 negative structural receipt

This is a separate receipt kind `citation-negative-structural`, version `F04-NEGATIVE-1`, for **only** `DuoReaderUITests/DecisionFailClosedTests/testUnreadableDecisionHidesManualGroup`. It binds frozen lifecycle ancestor 2a589f1a545c23b28ccfd0b0b450c0effdce3587 and exact four lifecycle module hashes, not D10's case or receipt. The diagnostic seeds two self-authored original EPUBs using actual app fixture paths, not actual Files import. The actual UI test asserts malformed and duplicate decisions leave no misleading manual grouping, restores and revokes, restarts and verifies cached passage/record/original identity. No interrupted sheet claim.

From exact checked-out repo root:
```
PYTHONDONTWRITEBYTECODE=1 python ci/f04-native-receipt-draft/test_receipt.py "$PWD"
```
Offline tests reconstruct actual prepared product; synthetic transport tests are **not** native evidence. Future explicit sender (not an active workflow):
```
python ci/f04-native-receipt-draft/run.py --repo "$PWD" --scratch PRIVATE_DISJOINT_DIR --cipher PRIVATE_TRANSFER_DIR/f04-proof.age --age VERIFIED_AGE_EXEC --run RUN_ID --commit EXACT_HEAD
```
Private directories must already exist, mode 700; scratch/native/build and ciphertext must not exist. Runner sets umask 077 and calls only frozen F04 lifecycle. Exit 0 structural-only pending optical review; 1 encrypted failure receipt; 2 no publishable ciphertext. Only the ciphertext may leave host. No native, age invocation or external dispatch was performed during draft.

The sender streams a bounded flat tar directly through AGE to known public recipient (never writes unencrypted tar). State member names map to exact seven raw stage/ACK files plus session, preserving original bytes and max 48 MiB aggregate. All files regular/private, single link, no symlinks; bounded sizes and hashes, exact run/case/commit, failure-only metadata prohibited from positive. Actual original HEVC remains contiguous, never PTS repaired or frame deduplicated. Receiver authenticated decrypts privately and calls `receipt.replay(repo,seekable_plain_stream,run,commit)` from exact source root; first pass validates exact manifest and member identities, second safely maps into private temp, then recomputes actual prepared manifest, generated raw+semantic plist and PBX refs, exact case/device/test/execution/checkpoint proofs, actual strict original sample-table/decoder and duration, plus exact cleanup. No visual acceptance; review original privately after authenticated receipt. Frozen lifecycle records raw before/after generated evidence but no independent stage timestamps; no claim of stage timestamp attestation. Failure receipt is failure only, with actual bounded exception type if available/matches phase, not semantic replay success. No raw public logs, originals or state.
