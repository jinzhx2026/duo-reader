# Dormant F03 external-content FTS false-zero follow-up

Applies **only after** exact committed ci/index-lifecycle-draft/index-lifecycle.patch
SHA256 25c99913dc8b7f0b3ec9ea2a1e19346da97e5e844431e17ba2d9f88ce2831138
on parent d740073270f9617cd93fff17e08c9e8aa9b22ce6 (formal paths still base
1cede001). Two layered source files pinned after first patch by tests:
PassageIndex.swift 80553af1afb2c279ac5e79f21f2fb3786c0515985402ebdfdfcc78a763a9ea47,
CollectionPassages.swift c2e7298f8b83f27f7dd8086bf16edafa909152144b106f116f0fa8e11bad9350.
`terms-integrity.patch` is independent dormant second patch, not applied to
shared product, no pushes, CI, native launch, or catalog/original files used.

## Actual SQLite reproduction

Run on SQLite 3.55.0 with *exact* existing SQL external-content FTS5 trigram
schema/triggers (extracted from formal source): insert synthetic one row,
MATCH=1, row metadata valid. Either `INSERT INTO terms(terms) VALUES('delete-all')`
or drop/recreate terms via original initializer leaves `passages` metadata
identical, and `SELECT COUNT(*) FROM terms` still 1 due external content
passthrough; `MATCH` returns 0. Thus final first-layer metadata guard alone
cannot detect this false zero. Rank0 integrity-check passes; rank1 returns
extended SQLITE_CORRUPT_VTAB (267). This is independently reproducible cache
fault injection, not a claim of observed live-user database corruption.

SQLite primary documentation [FTS5 external content / integrity-check](https://sqlite.org/fts5.html)
explains that rank1 compares external content and token index, unlike rank0;
creating triggers does not initially index preexisting content. The documented
rebuild regenerates token index from external content. It does not recover
lost content rows (the existing first layer addresses detected row loss).

## Narrow guard and explicit repair

- For a long/trigram search that yields zero literal hits, after the existing
  SELECT finishes, run `INSERT INTO terms(terms,rank) VALUES('integrity-check',1)`.
  On exact extended 267 throw distinct termsMismatch; existing UI shows its
  generic index failure and explicit retry. Other errors (e.g. SQLITE_BUSY,
  SQLITE_READONLY, generic corruption) remain errors, not corruption-specific
  repair authorization. The short literal byte/NSString scan is unchanged.
- Only `reconcile(force:true)` (existing explicit retry) checks and optionally
  repairs terms. Healthy rank1 returns without rebuild. Only exact extended
  267 enables attempt, then BEGIN IMMEDIATE and recheck rank1 under transaction;
  rebuild only if mismatch still confirmed, recheck, COMMIT. Any failure or
  cancellation rolls back, no speculative delete, no original source rewrite,
  no forced parser refresh when healthy content rows already match. Sources
  still verified by original reconcile after this derived index operation.
- Verify captures sqlite3_extended_errcode immediately at sqlite3_step and
  uses exact 267, not base SQLITE_CORRUPT. Task cancellation before/after and
  sqlite3_progress_handler reset around integrity/rebuild; cancellation wins
  over mismatch. It is a bounded cancellation mechanism, not a guarantee of
  instantaneous interruption inside every SQLite virtual-table operation.
  Readonly/locked synthetic tests prove no 267 classification/rebuild.
- Targeted **false-zero** fix. A nonempty but incomplete positive MATCH result
  can still escape this check; full FTS integrity on every positive query or
  persistent integrity-witness design needs separate performance/architecture
  review. Integrity check scans index/content and may require write access
  as SQLite special INSERT; zero-result long-query latency and explicit retry
  cost must be measured on the same 169-book / 21632-paragraph baseline. No
  claimed optimization or latency guarantee. Healthy content rows not
  unnecessarily reparsed. No generic cache wipe even on corruption.

## Tests

    python3 -B ci/index-terms-integrity-draft/test_terms_integrity.py /complete/local/repo -v

Four offline tests PASS on Linux: exact source/layer/pins and guard/rebuild
wiring; actual SQLite false zero on missing/recreated index and delete-all,
rank0 vs rank1, conditional repair/healthy no rebuild, intact content rows;
actual rollback restoring pre-repair inconsistency and SQLITE_INTERRUPT;
actual read-only and locked DB errors not 267. All databases new synthetic
fixtures. No Swift execution claimed for Python SQL harness.

Fifth test skipped (Apple Swift/CryptoKit/Darwin unavailable). Dormant
TermsIntegrityCheck.swift compiles exact layered real CollectionPassages +
PassageIndex using synthetic TXT-only parser adapter. Tests baseline/no-match,
healthy explicit retry, both FTS faults reject long query rather than []/0,
short scan intact, explicit repair without another source parse, original
bytes unchanged. Compiles on actual Apple Swift environment later, no native
UI and no live data. Old first-layer should fail the false-zero assertion;
patched layer expected pass, not actually run. No claims of throughput or
physical device verification.
