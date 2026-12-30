# EPUB #8 cold source and stock record (dormant; source-only, not rendered line)

Reuses successful exact full actual parser/capture/pending fixture run52726506061/job163185028157 (Linux-only detached ZIPFoundation cookie guard, NOT unmodified upstream build). Actual source snapshot retains immutable PocketOrbit 5481-byte original, SHA256 c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a. No new package or app changes. Exact formal stock source at 31f5bc3daa133db326fa7ae09b590c89b1a4eea2:
- PersonalShelf.swift ad378abbd5e015fba5a144a9e52a29a7a9bcb516 L658–667 keep, L677 paragraph key, L834–837 reload. Stock keep records paragraphCount/page/seen, writes integer and actual ReadingRecord.save; stock reload clamps selected integer and ReadingRecord.load. Candidate fixture exercises exact Foundation calls with isolated suite rather than .standard, not actual view or gesture.
- ReadingRecord.swift fd912b6e91bb853492c786a1d42407eb2593cd69 unchanged, ReadingWindow df8464470469fd4fa812c326450d657ce5c6f25c, ReaderLayout4672ad29ff316274d0978520928bb2db875239a4. Actual Codable UserDefaults save/load; load can default/clamp, therefore evidence checks raw present typed integer and decoded raw record before load.
- CollectionPassages.swift 18d0699a9d19f9b68dda86db44da8f3f61a3d088 exact nested Source only extracted with same actor/type declaration into Foundation-only identity file blob43e9d25f6b924e45044142f4151b45da14bc4236; no actual database/worker or CryptoKit. Digest authority here is fixture donor pinned by independent prep SHA256 and equality of full bytes at both actual processes, not arbitrary digest asserted by actor.
- Actual PassageLocation resolver from ReadingRecord.swift used solely for independent synthetic witness (chapter "fixture-paragraph-7"), not existing imported reader state or a new product field. It may otherwise accept unique fallback after revision change; this fixture requires exact source edition/revision/index/ordinal+quote/offset/uniqueness before invoking it.

## Exact build/test recipe (not yet executed)
Use prior frozen EPUB prepare.py 0246f744 and Linux compat apply_compat.py 8f182df4 with approved exact product/dependency commits to produce separate verified compatible compile inputs. Then:
```sh
python3 -I -B ci/epub8-cold-stock-record-draft/prepare.py /path/to/product-git /private/compatible /fresh/private/cold-inputs
```
Require D04 EPUB8 COLD STOCK RECORD SOURCE VERIFIED. Output exactly 8 product Swift units, same compatible upstream source files and one official CZlib modulemap/shim. Use same pinned read-only/no-net official Swift6.4.3 Debian13 x86_64 image, fresh private 0700 temp HOME and state dir, no secrets or user data, no uploads. Compile actual compatible ZIP module exactly as prior successful run, then full parser/actual record source units:
```sh
swiftc -swift-version 5 -parse-as-library -module-cache-path /tmp/module-cache \
  -I /tmp/epub-modules -I /inputs/cz -Xcc -D_GNU_SOURCE=1 -L /tmp/epub-modules \
  -lZIPFoundation -lz /inputs/fixture/*.swift -o /tmp/epub8-check
mkdir -m 700 /tmp/epub8-home /tmp/epub8-state
export HOME=/tmp/epub8-home
export XDG_CONFIG_HOME=/tmp/epub8-home/.config
export LD_LIBRARY_PATH=/tmp/epub-modules
/tmp/epub8-check write /inputs/fixture/original.epub /inputs/fixture/expected.json /tmp/epub8-state
/tmp/epub8-check read /inputs/fixture/original.epub /inputs/fixture/expected.json /tmp/epub8-state
```
Two separately launched real processes, writer exits before reader; fixture checks different PID but does not claim Apple process/boot/lease evidence. Writer exact marker D04 EPUB8 STOCK DEFAULTS WRITE SOURCE OK only after actual in-memory stock save/load inputs and actual captured/staged byte checks. Reader first independently re-opens synthetic retained file with bounded same-fd capture and exact donor equality, full actual original parser 16 rows/title/creator/language, exact #8 first source sentence, emits D04 EPUB8 COLD SOURCE REPARSER OK DISTINCT_PID. Reader has no live pendingStore owner, does not claim restart durable stage authority. Then reads actual UserDefaults suite; no sleep, retries, synchronize, file injection or fallback. Prior bundled Linux defaults absence means this may fail: fixed D04 EPUB8 COLD STOCK DEFAULTS MISSING (exit3) is truthful failure, not success/inferred Apple defect. Only actual cold record/typed paragraph/actual source witness success plus 10 negatives yields D04 EPUB8 COLD STOCK DEFAULTS SOURCE OK negative_cases=10. Negative control suite uses actual raw loaded record/actual source rows altered only in memory: wrong witness key, stale revision, wrong #index, wrong ordinal, duplicate first source sentence, stale/clamped record.page, Boolean raw paragraph, wrong integer, absent raw record, foreign source. If actual defaults absent, these later controls were not executed.

First source sentence exact: “第08段潮汐回声：晨光照着石桥和木船，记录员沿着旧码头逐一核对标牌。” (actual source row index7), with eight original following paragraphs. Distinguish source sentence from full first rendered line; no SwiftUI viewport or scrolling, no cold shelf-return optics, no physical iPhone Duo/app profile, no catalog publication, no user data. If Linux defaults absent, a separately reviewed and named exact file receipt may test cold source navigation bytes only; never label it stock UserDefaults success.
