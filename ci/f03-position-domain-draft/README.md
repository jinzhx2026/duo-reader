# F03 integer-position domain integrity (source-only)

Exact selected F02/F03 combined PassageIndex.swift
1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a
to 57923ed840627bfe2f325f886bb5cc0bb7caa28148fc6e3637f61448c03579b2.
Exact unchanged CollectionPassages.swift b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174.
Reconstruct only prior exact frozen minimal integration patch
72f868968977bc55be64d1bd9c673a92572f928f/tree85cb74f41060fada64e6828f853d7e8dec7813ac.

Concrete synthetic cache fault: SQLite INTEGER affinity permits a real-valued position 0.5, and UNIQUE(book,pos) permits [0,0.5,2]. Existing exact snapshots SQL sees count3, min0, max2, matching revision and count witness, hence claims complete. Existing FTS integrity check passes because text index is healthy. A fractional match's sqlite3_column_int64 position becomes 0; lookup by that integer can return different text. Not a claim of observed user corruption.

Single-path patch counts only actual SQLite integer positions within the existing aggregate, requiring that count equal all rows; zero in count-only union. Existing structural/complete gates then reject the damaged book and retain existing explicit reconstruction behavior. Also reject non-integer positions in direct find before converting an admitted row to Int; unadmitted rows still cannot spend hit cap. Healthy integer rows, query ordering, literal/UTF16, existing terms integrity, row counts, replace/remove transaction, source and catalog unchanged. No schema migration, no new data deletion code; existing derived-cache invalidation only. No claim of general arbitrary database corruption resistance or performance gain.

    umask 077
    python3 -B ci/f03-position-domain-draft/test_source.py "$PWD" -q

Actual Linux SQLite 3.55.0 synthetic tests and exact git apply/reverse pass. Tests compare the exact SQL, actual stored REAL/INTEGER cast, wrong lookup and corrected aggregate, healthy, legacy count-less and count-only orphan. No Swift compiler available, actual Swift compilation and native/physical validation remain pending.
