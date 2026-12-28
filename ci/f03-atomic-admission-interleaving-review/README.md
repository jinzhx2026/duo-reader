# F03 atomic membership/commit interleaving review

Exact public `0732d55608ffea4ed52e69ff2367bcf6435d4fe3`. No new product patch. This is a narrow follow-up to `ci/f03-original-mismatch-admission-draft`, not another read-only observation fixture or transaction correctness matrix.

## Missing primitive

There are two different owners, despite one serial SQLite worker. The synchronous `@MainActor CollectionStore.change` first writes the collection manifest atomically, then publishes `index = next`, then calls `syncPassages`. A source-map change causes the existing `passageTask?.cancel()`, source-map publication and a new detached reconciliation. The dormant generation UUID changes only at that sync step. In the selected F02/F03 worker, `CollectionPassages` serializes derived-index writes; `PassageIndex.replace` checks task cancellation, then separately executes SQLite COMMIT. Cancellation does not retract a commit after the last check.

A separate UI action has its own task cancellation ownership; cancellation of the old reconciliation task is not a synchronized cancellation of that separate operation. Even moving explicit repair into the existing reconciliation task, checking both task authorities and current generation, awaiting task.value, or rechecking generation after returning cannot linearize durable user membership with the actual SQLite commit. `BEGIN IMMEDIATE` locks SQLite, not the JSON manifest or Swift actor state. The current source/membership checks are appropriate for discarding a stale **read-only** observation, not proving write admission.

Two deterministic interleavings exercise the precise gaps:
1. publish removal before sync has cancelled the old task/updated generation; the worker's final check still passes and it actually commits.
2. worker passes final check; owner subsequently publishes and sync-cancels; worker still actually commits.

Neither schedule claims this hypothetical repair exists in the product or that an actual Swift actor hit the race. The existing derived reconciliation may later remove stale cache rows; eventual cleanup is not the stronger atomic authorization property for an explicit repair.

The missing primitive is a shared linearization boundary for durable catalog/source membership publication (including generation invalidation) and SQLite commit admission. It must define which operation really wins if they overlap, ensure the actual source and observed row witness are still eligible under that boundary, and fail closed with rollback when owner invalidation wins. Merely moving UUID invalidation before index publication closes the first window, not the second. A naïve shared synchronous lock around COMMIT could block the main actor while SQLite performs disk work; a try-lock that rejects archive/import instead changes user-visible behavior. Another main-actor-owned SQLite write connection breaks the existing single derived mutation owner and can lock against the worker. Refactoring catalog mutations into a common serialized transaction coordinator may be viable, but is not a small safe change under current synchronous APIs; it also needs explicit ordering and crash recovery across independent JSON and SQLite stores. Do not reuse a read-only mismatch request as repair authorization. Leave the existing revalidation candidate read-only.

## Actual local SQL evidence

The exact selected integer-position PassageIndex schema, update/count and integrity SQL were reconstructed by the pinned prior review. A minimal two-thread/Event harness used disposable in-memory SQLite 3.55.0 (no real user data). It holds the target repair transaction before the modeled last check and actual COMMIT. Main-owner publication and sync are distinct scheduled operations. Five deterministic schedules passed, including two expected stale commits:
- cancel-before-check: publish → sync → check-reject → ROLLBACK
- publication-gap: publish → check-pass → COMMIT → sync
- after-final-check: check-pass → publish → sync → COMMIT
- serialized-owner-first: publish → sync → check-reject → ROLLBACK
- serialized-worker-first: check-pass → COMMIT → publish → sync

The last two are explanatory shared-lock controls only, not suggested production architecture. Actual SQL verifies the target row, preserved healthy B rows/IDs, rank1, and captured rollback state. The catalog owner state and cancellation timing are deliberately modeled in the forced schedule; the SQLite operations are actual. No Swift, App, physical file, signing, Mac or workflow test. The exact store and dormant generation order and selected worker/check-COMMIT source were locally checked separately against source pins. The five SQL schedules were actually executed. The file-based combined Git wrapper can be replayed from the reviewed exact checkout:

```
python3 -B -O ci/f03-atomic-admission-interleaving-review/check.py /path/to/repo
```

The script binds the prior checked source pins, exact admission patch, and exact source contract. It does not alter product code or run any App.
