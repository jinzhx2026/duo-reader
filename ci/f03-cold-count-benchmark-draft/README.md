# F03 same-source synthetic Apple-host cold-count benchmark (dormant)

Independent benchmark only, not another source optimization or device/native result. Exact already compiled36 activation78e94919ff2500b96f36e271248faf99b0763621/tree6d0a2ebc1246d6cae466db487b587b5fe17bb7c0, compiler runner727d335e..., map29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f. Exact F03 source freeze226cae75/tree8d56ac14, reversible patch4eda8ff6..., worker before6df6cc1f...→37688dbd..., index before96bb584a...→8ecb9882.... Only these two actual source files each variant; identical explicit synthetic parser prefix770 bytes SHA9dafc2cf... (from actual ColdCountCheck) and identical Benchmark.swift. No formal source modification, native workflow, provider or push.

Synthetic 169 distinct books ×128 paragraphs =21,632 rows, 2,757,745 UTF-8 bytes, exact source SHA and file bytes unchanged at every phase. One target unique healthy hit at row117 and separate unique tail at row127; actual UTF16 hit book/revision/paragraph/selection/body/phrase and genuine no-hit query. Seed baseline process establishes real parser counts (169/1/168), actual hit/tail/miss and no additional parses. Witnessed candidate checks every count row 128 and revision equals import-1 plus book digest (substr(book,7)); actual PassageIndex snapshots after measured calls require exact source keys, revision and contiguous count128 except baseline damaged target127. Damage setup deletes exactly one trailing derived SQLite row with rank1 FTS integrity check; no worker query/search, sentinel tailHits/unavailable=-1, no timing or false successful result. Baseline damaged phase intentionally shows wrong result (missing tail) with zero reparse; candidate repairs only one target parser call and returns correct tail. That difference is correctness, not a performance win.

Future Apple Silicon Mac only, actual Xcode27.3/27C47 exact. Each variant separately compiled using:
    xcrun --sdk macosx swiftc -swift-version 5 -O -parse-as-library CollectionPassages.swift PassageIndex.swift SyntheticImportedBook.swift Benchmark.swift -lsqlite3 -o BINARY
Both actual binaries hashed and arm64 architecture checked. No simulator, device, actual format parser, user library or OS-cache-cold claim. Five paired iterations, variant copy/execution order alternates AB/BA; each pair fresh baseline seed process then closed DB, no wal/shm/journal or unexpected files. Independent byte-identical directories and explicit complete tree fingerprint for both copies; no hardlinks. Legacy migration measurement uses same baseline seed for both variants. Fresh process for legacy, healthy (hot reconcile/hit/long-miss on same actor inside this process), untimed damage, damaged repair. PID uniqueness and exact report/parse/hit/facts/nanos schema validated. Closed DB and original bytes rechecked between phases. No warm-up discarded, no manufactured results. All five complete before medians; paired differences/ratios only same-result phases, damaged raw medians explicitly wrong-result comparator/no ratio. Process-cold means new Swift process, not OS page cache cold.

Bounded compile 300s each, phase120s each, setup source preparation180s, actual total cooperative 1800s deadline with subprocess deadlines and reviewed 1MiB stream cap, no hard guarantee against host loss or filesystem stall. All output only after five complete authenticated local process reports; no partial median or fallback provider. No actual Apple Swift compiler in authoring Linux; no measured timing claim.

Offline exact source check and synthetic tests:

    umask 077
    env -u PYTHONPATH python3 -B ci/f03-cold-count-benchmark-draft/driver.py check --repo "$PWD"
    env -u PYTHONPATH python3 -B ci/f03-cold-count-benchmark-draft/test_driver.py "$PWD" -q

Future authorized exact Mac host execution only:
    python3 -B ci/f03-cold-count-benchmark-draft/driver.py run --repo "$PWD" --out /private/new-f03-result.json

The check reconstructs exact actual36 inside a disposable clone, retains only the two variant source files, reverses/reapplies patch, pins parser and benchmark. Synthetic Python report tests reject incorrect/partial/counter/hit/timing/facts/paired order/PID and closed DB fingerprints; no fake Apple measurements. No native/workflow activation.
