# Held existing bare-index cooperating fixture replacement

Exact stock CollectionStore.swift blob 523db497f38d35e92b6376ee8553f51204928efb; prior bare lexical preflight 14908803dcd581e4c9195894ac6f21c4dc0ddd12 and descriptor observer d8ab2a94d6b7e49c6679d5905801d2ab3df314b4. Distinct from the no-replace genesis fixture at 052daf26ed60924b313c861425c258b132e2ca80. All paths below refer only to a newly made private synthetic temporary Linux directory and the exact fixed bare index.json wire.

The one-shot FixtureAttempt carries a synthetic supplied expected image/state, same process/thread identity and spent flag. It is neither an authority nor a mutual exclusion primitive. Current bare bytes, generation label, inode/stamps/root must match the held observation before staging; missing old members, stale images, no-op or invalid lexical candidates, active purge/drain and unexpected staging inventory are held. Exclusively create an owned fixed stage, write/file-fsync and read back exact candidate bytes, verify stage identity, then repeat the current descriptor-relative observation and synchronously replace via the same root FD. After replacement, directory-fsync and compare exact canonical raw bytes/new inode/root with the staged identity. The returned generation label is process-local test metadata, not persisted. Only the fixture supplies the cooperating writer boundary; another process can modify the target between final observation and replace. There is **no external CAS**, production lock, path ancestry verification, real owner, Darwin/Swift or crash/power-loss proof.

On any OSError/Refused the intent is spent and HOLD for reconciliation, not retry or inferred rollback. Cleanup unlinks only the still-matching owned stage; canonical index.json is never unlinked as cleanup. Controlled before-replace failure leaves old raw+inode; controlled mutation before second observation preserves the actual competing bytes; controlled after-replace directory fsync failure leaves visible new bytes but no success/ACK or durability conclusion. Distinct forked PIDs independently observe the retained directory FD and confirm exact expected bytes/identity; this is an actual new process read, not a fresh exec/restart authority or revalidation of external root spelling.

Run in private temporary Linux only from clean pinned product source:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=ci/d04-canonical-bare-index-preflight-draft:ci/d04-bare-index-fd-observation-draft:ci/d04-bare-index-replace-draft \
  python3 -B ci/d04-bare-index-replace-draft/test_replace.py
```

Actual isolated Dot-cloud Python exit 0: `D04_BARE_CATALOG_REPLACE_SYNTHETIC_ONLY_OK controls=18 production=NOT_TESTED external_CAS=NOT_PROVEN`. The fault points are test-controlled exceptions or an actual controlled competing write before final observation, not arbitrary concurrency or OS crash. No real user/catalogue data or App path, CI or workflow activation.
