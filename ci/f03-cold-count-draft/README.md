# F03 cold restart derived-index count witness (dormant)

Exact baseline is ACTUAL36 compile activation
78e94919ff2500b96f36e271248faf99b0763621 /
6d0a2ebc1246d6cae466db487b587b5fe17bb7c0; exact reconstructed map
29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f.
Apply only over those two exact previous prepared postimages, not over formal
1cede001 or an incomplete prior patch. No change to the actual36 runner,
consolidated42 map, existing fixtures, or current product checkout. Patch scope
is two existing source files only, no workflow/native activation or push.

## Concrete missed corruption

Previous lifecycle checks prove contiguity and compare against a process-local
expected count, but after restart no expected count survives. With a true
three-paragraph original and contiguous derived positions 0,1 left after an
ordinary SQLite deletion of position 2, original source SHA remains valid,
the external-content FTS deletion trigger keeps FTS consistent, and the old
rank1 integrity check passes. Old cold reconcile incorrectly accepts two as
the full expected count. This is an actual synthetic SQLite reproduction,
not evidence of live user corruption.

## Narrow change

- Add a local derived `passage_counts(book,rev,rows)` table. A complete
  caller-provided paragraph array writes the count and revision inside the
  existing replace transaction after all rows and before commit; rollback
  preserves previous rows/count on cancellation or failure. Never infer
  expected count from potentially truncated derived rows. The old replace
  return remains the count of passage-row writes, not witness-table writes.
- Aggregate actual rows and count in one SQLite statement; complete means
  contiguous, matching nonempty revision and exact positive expected row
  count. Include count-only orphans so reconciliation can clear them or
  reparse the affected source. An absent count is not proof of corruption.
- Legacy database migration creates an empty witness table with no backfill
  from old rows. First verified reconciliation of each legacy book must
  hash and reparse original once to establish its actual count. This is a
  deliberate one-time additional cost, not a claimed optimization or
  estimate of 169-book performance. Existing healthy witnessed cold cache
  still hashes original and skips parser; already verified healthy cache
  still skips both. Only the affected truncated book is reparsed.
- Unverified legacy rows remain preserved for revalidation if structurally
  valid as before; search marks unavailable and does not admit those rows.
  Witnessed count mismatches are rejected even when process-local state is
  absent. Removal of derived passages and witness uses one transaction,
  including orphan-only removal. No write to original files, reading
  history, user notes, catalog, or FTS query/rank1 repair policy.
- Count witness addresses missing trailing/entire derived rows under ordinary
  damage where witness survives, and refuses a missing witness until verified
  reparse. Does not authenticate same-count content mutations, deliberate
  coordinated data+witness modification, positive partial FTS corruption or
  a concurrent hostile database writer. Do not label general cache integrity
  solved. Existing original source revalidation at opening remains exact.
  Cold migration and new query cost require actual device measurement.

## Tests

From complete local clone:

    umask 077
    python3 -B ci/f03-cold-count-draft/test_cold_count.py /complete/local/repo -v

Exact reconstruction of all36 from the actual frozen runner, two-path patch
apply/reverse/reapply with pinned before/after bytes, synthetic actual SQLite
legacy/ordinary truncation + rank1, affected-source witnesses, wrong count /
revision / gaps / orphan, atomic rollback and old quote/FTS exact unchanged.
The optional genuine Swift fixture runs exact production worker/index with
synthetic TXT parser (as prior F03 fixture) on Apple Swift; no local Apple
toolchain/native result should be inferred from Python SQL checks. No real
user data, actual library, online service, or physical UI used.
