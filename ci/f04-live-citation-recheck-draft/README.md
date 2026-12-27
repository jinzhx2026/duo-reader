# F04 worker-only live citation endpoint recheck (dormant)

Exact actual combined36 source 78e94919 / 6d0a2ebc, map29ff3025.
CitationReview.swift is unchanged from formal baseline and actual36.
The existing detached worker verifies each immutable snapshot at open,
then computes proposals; final main-actor check verifies volume list and
UserDefaults records only. A same-length external replacement of A after
its digest-valid open while B is parsed leaves those final facts unchanged,
and an old pair may be returned. Historical before-open tamper/archive/
record-stale tests do not exercise this late window.

Single reversible product-path patch: retain actual opened snapshot for
eligible original source, select only actual proposed pair endpoints (or
specific matching pair), recheck each once via existing snapshot.matchesFile
on the same detached worker, reject each pair with an invalid endpoint.
Cancellation is checked before each hash and before return. Existing
main-actor volume/record guards, exact quote extraction, fixed glossary,
pair ordering, confirmation/group/undo/permissions, no graph/model calls,
and all storage behavior unchanged. No main-thread hashing, no retry,
no file mutation. This is a later observed-byte freshness check, NOT
atomic filesystem freshness against adversarial later replacement or ABA.

Offline: exact actual36 source reconstruction, patch applies and reverses,
worker-only source comparison; independent Python same-length late swap
projection proves old list/default guard admits A/B while new endpoint
check excludes only A/B and keeps independent valid B/C; restored A
eligible. No local Swift, actual iOS storage/worker scheduling or native/UI
claim. New Swift acceptance should exercise real deterministic late swap
in isolated diagnostic, not fake a production store. Do not apply this
patch to historical native F04 negative/interrupted receipts; distinct
future source candidate only.
