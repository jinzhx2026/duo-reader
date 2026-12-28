# D04 case-local combined command/state replay (dormant, private memory only)

Exact source freeze f558061531d313fc4d68609f8481af46d045246b / tree ef7ec9e056a950d3ef2fc667c936f489d4457d5b. A distinct per-case Context wraps the previous isolated command Context and loads the exact fbc4f840 versioned passive capture Host into the same private source proxy. No global module/cache patch, existing Host/Native/collector/guards unchanged. Construction only loads source; no actual/native Host test or device command in these fixtures.

`private_envelope` requires the completed exact versioned Host and matches actual live object kind/case/since/lease name and createdEpoch/UUID/known probe path/three expected binaries and plugin/probe hashes to explicitly externally supplied expected identity. It captures only already-retained command and state observations; no extra native/filesystem queries, no invented missing data. Canonical private manifest binds expected identity, command count/tail and exact state digest; immutable command+state bytes within existing 128MiB+40MiB limits. Digest binding is not authentication, signing, sealing or a receipt; no raw output or publication.

`validate` reuses complete independent exact source/command semantic and supplied state replay, then binds all five authority rounds (15 ordered raw kernel PID/start tuples) to their recorded phase, exact matching request epoch, ACK observed clock and deadline, and before-ACK-before-after chronology. Optional cleanup command scope remains distinct from real strict cleanup receipt. Outputs are counts and scoped digest only. Actual filesystem/installed binary/kernel/ACK identity, actual XCTest, original media, visual review, native acceptance and authenticated private receipt all explicitly unproved. Synthetic records never establish actual authority. No CLI, signing, real device, crypto/transfer, workflow or P0 reviewer workaround.

Offline source and synthetic tests only:

    PYTHONDONTWRITEBYTECODE=1 python -B ci/d04-first-import-combined-replay-draft/test_combined.py "$PWD" -v

The full entry reconstructs the exact official source using its normal private disposable test directory. Actual native lifecycle, real installed source and process/file-state evidence, strict original media and independently authenticated receipt remain separate.
