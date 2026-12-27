# F02 controlled Darwin host companion (dormant)
Source anchor 953fba5e9af4a768ce534b425882782e0fc56a31 /
c6c9c48d16f0ab8a8ab8d49e3510599ad6a2b0ac. This is a companion
host regression, not a new product patch, native UI case, full parser test,
or cloud workflow. The independent F03 cap agent supplies the shared
SyntheticImportedBook.swift adapter (SHA256 9efd1df768e1e3ef359f5f0240abad212726a66f003a1682d77fa0e1d39618bb).
No live user paths, background threads, races, or unbounded file contents.

Darwin review: the candidate keeps its existing stat inode/size/ctime
fields, adds a stat initializer using reviewed prior DOCX provenance
pattern, invokes the standard two-argument Darwin.open with regular
descriptor no-follow/nonblocking/close-on-exec flags, then Darwin.read
into 256 KiB buffer, an independent Foundation Data value append, EINTR
handling/cancellation and exact SHA/descriptor/path stamp checks. No
concrete Swift/Darwin type or availability blocker found by source review;
the actual Mac compile is still pending. TXT cap8 MiB, EPUB cap128 MiB,
nonempty/regular, leaf symlink/FIFO and wrong hash fail closed. Growth
beyond cap is rejected before appending; transient allocation capacity,
actual EPUB parser/ZIP memory, 169-book performance and historical cache
correctness are not established. Existing stamp does not include device ID;
existing verified/index fast path remains outside this narrow fix.

The fixture creates one new directory strictly under the host's temporary
directory. Two real same-length children with distinct content/digest
share a digest-based filename; target paragraph is identical but adjacent
context differs. A shared test-only synchronous parser hook executes two
Darwin parent renames, checks actual path opens alternate bytes and child
stamp, then keeps alternate parent in place through actual synthetic
decoder. After decoding, the second hook verifies alternate remained,
restores both parents, checks original child inode/size/ctime and bytes
unchanged before actual worker's post-parse stamp gate. No product hook.

For patched worker, actual reconcile stores original context under exact
source revision, actual search distinguishes old/new adjacent text,
actual original() returns original context; two snapshot entries must
contain exact original bytes, zero legacy opens. Additional isolated
empty, sparse 8MiB+1 TXT, sparse128MiB+1 EPUB, wrong digest, nonadmitted
DOCX, leaf symlink and FIFO require exact worker failure with zero
snapshot attempt and no derived rows. Sparse lengths do not require
large allocated files; adapter only decodes synthetic TXT.

For a separately compiled exact legacy worker, --legacy-counterexample
requires two real old path-reopens during parent swap, actual index
and actual original() wrong adjacent context under original revision,
successful source stamp restoration. The legacy marker is a
counterexample only, never product acceptance.

Future Mac same exact compiled worker/index pair as F03 agent, plus
SyntheticImportedBook.swift and F02SnapshotSwapCheck.swift:
  xcrun --sdk macosx swiftc -swift-version 5 -parse-as-library -D F02_SNAPSHOT_MAIN \
    -O CollectionPassages.swift PassageIndex.swift SyntheticImportedBook.swift \
    F02SnapshotSwapCheck.swift -o f02-snapshot-host
  ./f02-snapshot-host
Expected candidate marker: F02_ACTUAL_WORKER_VERIFIED_SNAPSHOT_SWAP_OK.
Legacy separately built from exact old worker, not altered candidate:
  ./f02-legacy-host --legacy-counterexample
Counterexample marker: F02_EXACT_LEGACY_WORKER_WRONG_CONTEXT_OBSERVED.

Alternatively include fixture without F02_SNAPSHOT_MAIN and invoke
F02SnapshotSwapCheck.run(root:) from another host main. Hooks must be
quiescent before and reset after, no concurrent tests sharing adapter.

Source-only local contract check:
  python3 -B test_contract.py REPO PATH_TO_SHARED_ADAPTER
Exact official patches, fixture SHA, adapter event order and no product
instrumentation are verified. No actual Swift compiler installed in
current Linux executor. No real Darwin result claimed.
