# Exact historical V6 closed-before partial replay — separate diagnostic

This source-only receiver is deliberately limited to the exact official V6
failed allocation run52063429338, commit25ec8d5717f8573acca4791c749522868e675c84
/tree cf4fa68caf81965606e60bc4613da1ed24ac643d. It expects an already
authenticated private failed D09 receipt root, not a public log or a new
native test. It does not read a private age key, fetch artifacts, modify or
upload raw proof, or alter original V6 positive/completion logic.

The exact V6 derived receiver is SHA-pinned. Its strict runtime/Metal,
inventory/create/fresh model, exact build and one-case XCTest invocation,
command ordering, raw same-device query/result and cleanup gates are reused
for the single completed closed-before request/query/ACK/end row. Require
both native LCD mapping entries in that raw row, closed native angle/AX
pre and post, exact marker-deadline blocker, console interruption marker,
and no later pose commands or full result claims. The absent full XCTest
summary cannot establish its start/finish time bracket or complete test
identity; only the exact invocation and row's internal chronology are checked.

Returns a partial diagnostic classification only. Neither opened nor
closed-after, full native hinge/mapping, paired display prerequisites,
product evidence, recording or cause of missing marker can be promoted.
No deadline change, no retry and no additional actual device commands.
Numeric output is derived from the one authorized private receipt, not
embedded in this source.

Synthetic source tests (no actual proof required):
    python3 -B ci/duo-pose-v6-partial-replay-draft/test_partial.py "$PWD" -q

Offline only, after upstream age and official artifact authentication:
    python3 -B ci/duo-pose-v6-partial-replay-draft/partial.py --repo "$PWD" --authenticated-proof "$PRIVATE_PROOF" --run 52063429338 --commit 25ec8d5717f8573acca4791c749522868e675c84
