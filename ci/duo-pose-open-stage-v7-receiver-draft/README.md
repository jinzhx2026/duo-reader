# V7 private stage receiver — distinct failed diagnostic only

Exact source freeze 9116a3d7e87f7b3091f9f38dbcc520900e69de1b /
a11ff29abb4fb9aba2e0a24b85bdf7aeba96b2d9, with all four source bytes
pinned. Prior V6 complete positive function is extracted from exact derived
receiver SHA d2a8f6244eb007c1b3966acc4cf894f2984fb22fa87bfa12233bd8cba05f2fa2.
Only distinct V7 kind, separately routed failure observation and exclusion
of a failure-only stage journal from full result are changed. All existing
full three-row, summary, exact one XCTest, same-device runtime/Metal/build,
40s/55s query/ACK, and cleanup checks remain untouched.

An authenticated V7 failure-stage result first replays the strictly owned
closed-before request/settle/query/ACK/end row and exact prior native command
prefix (including conditional prerequisites), exact blocker class and
report/log equality, strict cleanup. Both LCDs may or may not be present;
the existing active-pose raw gate remains unchanged. It then calls exact
V7 native source verify_observation over bounded raw opened marker files,
stage and monotonic/wall clock ledger, same closed-end binding. A valid
opened.start.json proves at most captured pre samples; no opened query/end,
full XCTest or full native mapping/paired prerequisites/product evidence.

Receiver-only cross-check rejects a retained start marker after terminal
wrong hinge verify-return or stable-timeout, and binds marker fromRadians
to actual journal from-return when present. Legitimate start after an early
best-effort journal stop remains admissible. lastStageWithRecordedEpochAtOrBeforeWaitEnd
is the last stage whose recorded timestamp is at/before wait end, not proof
the atomic file was readable then. fileAvailabilityAtWaitEnd and cause
remain not-established. Invalid capture remains unknown, no invented stage.
No changes to fixture, deadlines, native actions or prior V6 proof.

Synthetic source tests:
    python3 -B ci/duo-pose-open-stage-v7-receiver-draft/test_receiver.py "$PWD" -q

Future authenticated private failed D09 proof, exact V7 activation/receipt
identity (old V6 activation rejected before reading proof):
    python3 -B ci/duo-pose-open-stage-v7-receiver-draft/diagnostic.py --repo "$PWD" --authenticated-proof "$PRIVATE_PROOF" --run "$RUN" --commit "$COMMIT"

No native job, activation, push, raw proof access or private key in this
package. Upstream archive/age authentication is required before this replay.
