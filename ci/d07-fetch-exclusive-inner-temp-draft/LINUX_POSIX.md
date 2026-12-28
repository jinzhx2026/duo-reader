# Separate Linux host regression (not Darwin)

Reproduce from the exact tracked source:

```sh
python3 -I -B ci/d07-fetch-exclusive-inner-temp-draft/d07_posix_selftest.py --pins ci/d07-fetch-exclusive-inner-temp-draft
```

On 2026-12-28, both the independent author and the integration reviewer ran the exact source (`004c5668228bcca06cc6776ea4b3a4eb721ec1b779d6e71f8c9fb6992151eec8`) against the five pinned D07 files and all 12 real Linux/POSIX synthetic checks passed. The test creates an owner-only new temporary directory and only handles synthetic bytes. It exercises file/directory/symlink collision, descriptor identity and closure, controlled replacement mismatch, owned leaf cleanup, and Linux libc `renameat2(RENAME_NOREPLACE)` collision and move/recreated-name cases. The natural lstat-to-unlink/move race remains. No actual provider, user files, network, Swift, Foundation, Darwin, App, or device. Linux renameat2 is not a test of FileManager.moveItem; do not reuse this result as native acceptance.
