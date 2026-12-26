# F03 persistent derived index lifecycle candidate (dormant)

Exact formal base 1cede001a6f0767e31b81f4980e47b206ff31c60, tree
bee549ee1df1ceaa7c6ca7d27088e8b2815ab907. Two index-only paths in
`index-lifecycle.patch`: PassageIndex.swift and CollectionPassages.swift.
No CollectionStore, PersonalShelf, UI, source files, catalog or reading
history mutation. Do not apply to shared branch without integration review;
no CI/native/remote activation, no live data.

## Specific defect

`CollectionPassages.search` currently calls `PassageIndex(file:)` using
sqlite3_open, which can recreate an empty missing index database. Its
process-local `verified` dictionary only stores original source stamps, so
an intact source can still be considered indexed even when its derived cache
has disappeared. On this sequence, FTS returns zero rows, unavailable=0;
existing PassageSearchView shows a genuine-looking no matches message, no
retry. Original books have not changed. This is distinct from historical F03
#390 source-file replacement (already guarded) and #425/#426 performance
experiments (not changed).

## Minimal correction

- Add cancellable aggregate of actual derived book/revision/count/min/max
  position; contiguous requires one nonempty revision, pos 0..count-1;
  existing UNIQUE(book,pos) makes an internal gap detectable. No schema
  migration, no new persisted table, no FTS/literal query, parser revision,
  original excerpt check or replace/remove transaction changes. Existing
  revisions() retained for other callers. SQLite progress handler is reset.
- Process-local verified entries retain both current source stamp and actual
  expected row count from validated snapshot or newly parsed original. Before
  search require exact current source, one expected revision, contiguous
  derived rows and exact count. Missing/stale/mixed/incomplete derived book
  revokes cached verification and reports unavailable. Remove that book's
  derived rows only when a prior verified witness proves stamp/count failure
  or row metadata independently proves wrong/mixed/gapped revision. Absence
  of a local witness alone (cold search / canceled reconcile) does not delete
  otherwise healthy matching rows; later reconcile hashes and reuses without
  reparse. Other healthy books remain searchable. No
  false []/0 result for lost derived data; genuine no-match on valid sources
  remains []/0, and genuinely empty corpus still early returns []/0. Existing
  warning/retry mechanism unchanged.
- Existing reconcile uses same snapshot validation; an intact previously
  verified source still skips both hash and parse unless explicit force. At
  cold start or explicit force, hash original as before; an intact matching
  contiguous cache skips parse. Missing/mixed/gapped/count-mismatched derived
  snapshot reparses original into atomic replace. Unchanged healthy books
  do not reparse. No writes to originals or live catalog.
- Trailing loss within same revision is detected if prior process-local
  expected count is known. On cold startup, a contiguous truncated tail with
  no stored expected count cannot be distinguished from a valid smaller
  version by current schema; same-count text substitution is also not fully
  authenticated by these metadata. No bogus guarantee or costly routine reparse
  of valid existing cache added. Existing original-source checksum/excerpt
  validation at opening remains unchanged. A persistent completeness proof
  would require separate schema/migration and performance design/review.
- Aggregate now reads actual row metadata per search; not an optimization and
  no claimed latency benefit. Measure 169-book/21632-paragraph F03 baseline
  after integrated build before production promotion.

## Tests

From complete clone containing exact base:

    python3 -B ci/index-lifecycle-draft/test_candidate.py /exact/local/repo -v

Five offline tests PASS on Linux: exact pinned source patch apply/scope and
unchanged original path/transaction/query, actual SQLite 3.55 FTS5 trigram
schema/aggregate from exact baseline and new source, remove/recreate cache
returns no derived rows with source stamps conceptually still intact, and
same-revision partial tail/internal gap/mixed revision with healthy second
book and correct FTS cleanup, plus cold-unverified healthy metadata
preservation decision. SQLite tests execute real SQL over disposable
synthetic databases, not Swift runtime or actual product catalog.

Sixth test deliberately skipped on current Linux authoring host (no Apple
swiftc/CryptoKit/Darwin). `IndexLifecycleCheck.swift` is a portable-on-macOS
actual production CollectionPassages + PassageIndex service harness using a
synthetic local TXT-only adapter (no third-party parser import/download).
Runs true lifecycle: healthy cache no parse, no-match, cold unverified search then reconcile
without reparsing valid cache, delete derived DB,
expected warning, explicit force retry, same-rev tail loss & partial
availability, mixed revision, cold internal gap and repair, exact original
bytes remain unchanged. Old worker should fail missing-DB assertion; patched
worker expected green. Neither Swift compile nor red/green execution claimed
until Mac test actually runs. No UI/device/native input or performance evidence.
