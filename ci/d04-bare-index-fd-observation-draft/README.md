# Held Linux private bare-index descriptor observation

This supplements the frozen `ci/d04-canonical-bare-index-preflight-draft/` lexical relation (product 33b30b156b9f5a39a5d24a5219b1a84d4c5b4ee5, preflight.py blob 14908803dcd581e4c9195894ac6f21c4dc0ddd12). Stock CollectionStore.swift remains blob 523db497f38d35e92b6376ee8553f51204928efb. Its canonical member is bare CollectionIndex at index.json, not the detached donor's wrapped record.json. No stock file or path is accessed by the fixture.

On Linux only, caller supplies an already opened private synthetic directory descriptor. The observer uses exact fixed index.json basename, relative nofollow metadata, O_RDONLY/O_NOFOLLOW/O_NONBLOCK/O_CLOEXEC, same-device regular file, one hard link and private fixture owner/mode, bounded size, EOF and exact bytes, pre/open/post descriptor and nofollow entry identity, and directory metadata stability. It never creates, mutates, locks or publishes anything. The test harness alone constructs temporary synthetic directories/files, including invalid objects. Reading may affect atime; this is not a byte/metadata mutation API. The 0700/0600 and 4MiB requirements are conservative fixture scope, not asserted Darwin production requirements. Kernel races that restore identity/stamps or occur after observation are not excluded. The retained directory FD is an already admitted physical root; replacement of its external pathname or parent ancestry is not proven by this observer.

The absent-member result requires an empty private observed directory, but still is only an observation; the prior lexical relation requires a separately issued fresh-install/never-published/no-unresolved-stage context and generation zero. No real authority is minted. An originally known member missing now or a previously empty root now populated is held. Same inode changed bytes and identical bytes on replacement inode are held. Re-reading exact bytes/identity once is not atomic CAS or a lock; all writer, purge, drain, process epoch and external root custody conditions remain separately unresolved. An OSError/Refused exception is HOLD; no returned value should be taken as publication permission.

Reproduce from a clean immutable product checkout (no user files, no Apple or network):

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=ci/d04-canonical-bare-index-preflight-draft:ci/d04-bare-index-fd-observation-draft \
  python3 -B ci/d04-bare-index-fd-observation-draft/test_observer.py
```

Actual isolated Dot-cloud Python test emitted `D04_BARE_CATALOG_FD_SYNTHETIC_ONLY_OK controls=23 production=NOT_TESTED darwin=NOT_RUN` (exit 0). It includes genuine private temporary Linux inode, symlink, hardlink, FIFO, missing/member-replaced, wrong mode, oversized/malformed object, and distinct root observations. It does not test Darwin/Swift, CollectionStore initialization or picker callbacks, genuine fresh installation, malicious concurrent mutation, process restart, production filesystem or real app. No App changes or workflow activation.
