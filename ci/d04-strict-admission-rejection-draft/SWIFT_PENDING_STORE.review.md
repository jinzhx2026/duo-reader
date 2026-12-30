# D04 synthetic Swift private pending store (dormant)

Base 3e68534b1829925ea57ad52ac1514eee33e3503b. Linux-only Foundation/Glibc helper and fixture. Not actual app source ownership, Files callback, parser, catalog, or import. No workflow, no product source change, no actual user directory. No compiler execution claimed by this commit.

Exact preceding contracts:
- `README.md` 013f77b9596d85a38b7ba0af713c70cdfae7242f (D04 ownership/rejection boundary).
- `FILES_PICKER_RECOVERY_INTEGRATION.review.md` 50d14ca64650599abd42218d075e73489e0b77a7 (actual picker intent/recovery list, not implemented).
- `PendingFilesystemFixture.py` 0db694f285ac4cefdc15f39fd0abfa7eb8acb763 and `PENDING_FILESYSTEM.review.md` cb94ceaeb6a497bf9dc7d9ca459065c282c1067b (prior actual Python synthetic two-process directory proof, not an App restart).

## Actual source helper, entirely synthetic

One MainActor reference owns in-memory requests/witnesses. Constructor obtains a separate descriptor for an already-owned synthetic private parent using relative ".", checks actual uid/mode and dev/inode identity, creates exclusive new AdmissionPending directory (never adopts existing directory), opens it nofollow, binds its actual child dev/inode against parent fstatat. Every operation rechecks both held parent and child identity and named child via parent descriptor, not via arbitrary root path.

Stage consumes the request once, enforces actual format-specific nonempty caps, exclusive new regular leaf, same descriptor writes and verification including EOF, file uid/mode/nlink, size, dev/inode, mtime/ctime and exact Data readback against fixture bytes. Only matching verified bytes and unchanged descriptor/path identity yield a private witness. Failed creation/write/fsync/check leaves any staged bytes held; no automatic deletion or retry. Unknown/foreign ticket returns before opening a file. Known ticket rechecks exact same data and identity but does not authorize anything. Data is in memory only, bounded by caps per synthetic request, no persistent digest/receipt or user source authority. No general scanner/recovery/publication/reader state.

## Isolated actual Swift fixture (not yet executed)

Use trusted Linux Swift 6.4.3 / Glibc. No package installation, external source or user files.

```sh
swiftc -swift-version 5 -parse-as-library \
  ci/d04-strict-admission-rejection-draft/PendingFixtureStore.swift \
  ci/d04-strict-admission-rejection-draft/PendingFixtureStoreChecks.swift -o check
./check
```

Expected sole terminal marker `D04 SWIFT SYNTHETIC PENDING STORE FIXTURE OK`. Fixture allocates its own mkdtemp private root; cleanup attempts removal only of that synthetic tree. It checks actual normal byte/identity observation, duplicate request, refusal to adopt an existing child directory, preexisting exclusive leaf collision with unchanged bytes, foreign store ticket denied, same-byte different inode, known leaf symlink, 8MiB+1 DOCX before write and request consumed, actual held child replacement under same parent name with fresh valid ticket then refusal. No fake write/fsync failure injection; source behavior only for those errors. No independently reopened root after crash, real owner, FileManager importer, recovery list, parser, manifest, or native proof. Darwin ABI and real app integration remain separate; do not port or activate without independent review.
