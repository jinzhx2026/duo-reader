# Recycle-bin integrity candidate — helper and test matrix only

The combined Files candidate's `CollectionStore.recover` checks only path
existence. A directory, symlink, oversized or changed copy could appear restored.
Reimport of an already-live digest currently exits early; the archived duplicate
branch checks PDF bytes but not DOCX/TXT/EPUB, and on a bad/missing path must not
silently claim success. No change to the product or existing passing native paths
is included here.

`ArchiveFileCheck.swift` is a read-only draft helper: canonical lowercase SHA-256
ID and exact owned filename/supported suffix, size limits, nonfollowing and
nonblocking regular file descriptor, bounded incremental hash, descriptor and
path device/inode/size/mtime/ctime consistency, and actual identity. It rejects a
link, directory, FIFO, different bytes, and noncanonical filename; never deletes,
replaces or repairs a user original. Trusted app container root remains a
prerequisite; point-in-time identity is not a guarantee against future writes,
and exact digest does not independently establish parser or UI correctness.
`run_host.sh` prepares an actual macOS 27.3 Swift host matrix with synthetic
scratch originals, including same-length mutation, missing, oversize, symlink,
directory, FIFO, and path/ID errors; no real collection touched. Shell syntax
checked; **Swift compilation and host execution are still unrun**.

## Integration hazards to resolve before using this helper in product

- Do not hash 128 MiB synchronously on the MainActor. Snapshot the intended bin
  entries and their identity, validate outside UI actor, and commit only if
  selected entries/generation are unchanged and all passed. Keep batch atomic;
  expose specific missing/changed/invalid status and support selecting healthy
  books individually. A concurrent purge, reimport, group change or archive
  must not cause a stale plan to restore a different entry. Use an explicit
  in-flight recovery token; avoid blocking unrelated reading or recursively
  entering the existing import busy path.
- Existing `recover` callers include undo, all/single restore, an async import
  pipeline, and the EPUB passage recovery simulator preflight. Update all of
  them deliberately. The old `-shelfCycleTest` seed deliberately has
  `sampleN.txt` file names and synthetic numeric IDs, so regenerate its known
  test books as true content-addressed originals and update the test's exact
  `cycleID` (do not add a bypass to the product gate). Model-only routing tests
  can continue to exercise CollectionIndex independent of file identity.
- Duplicate reimport with exact validated incoming bytes: first validate the
  archived/live destination. Healthy duplicate should not create multiple books.
  Missing archived original may be restored with the same exact incoming bytes;
  corrupt existing destination should be clearly rejected, preserving the
  incoming candidate and bad copy until a separately designed explicit repair
  path. Verify staged replacement before any atomic publish; no destructive
  implicit overwrite. Make success contingent on catalog write, and check
  cleanup on errors. The current `purge` clears reading keys only after successful
  deletion; test rollback and note `fileExists` follows broken symlinks and can
  otherwise leave dangling content.
- Actual native tests after local Files integration: four format imports, same
  SHA duplicate with no count increase, archive/healthy recover exact bytes,
  deliberately mutated or missing synthetic archived file and intact batch
  rollback, exact reimport, reading anchor continuity, permanent delete and
  removal of PDF .pdf-v1 / paragraph / record keys. Test latency, cancellation
  and concurrent operations. Synthetic negative tests must never target a
  user's existing library. Only authorized encrypted evidence from actual
  UI may count as native acceptance.
