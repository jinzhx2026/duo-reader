# F03 verified-source hit cap (reversible candidate only)

The existing F03 cold-count candidate keeps healthy cached rows across
cancelled or incomplete reconciliation. CollectionPassages.search used
global PassageIndex.find's default 100-row limit before filtering for
verified admitted books. A cached, unverified earlier book with at least
100 literal matches could spend the entire limit and hide verified later
books. Synthetic SQLite execution using the existing schema and SQL
ordering reproduced zero admitted hits from 306 candidate rows for both
a long trigram literal and a short Chinese literal.

This two-path patch builds the admitted set only from the existing
verified, matching-stamp, revision and exact persisted-count checks and
passes it to the existing literal matcher. Membership is checked in its
ordered cursor before a row consumes the limit. Default unrestricted
callers, exact literal/UTF-16 semantics, original ordering, limit100,
cancellation, and post-match revision/verified checks remain intact.
It does not admit unverified books, modify stored rows, or claim
performance improvement. No product files are actually changed here.

Apply after exact index-lifecycle, index-terms-integrity and F03
cold-count patches (freeze 226cae75). Exact patch SHA256
9634f0bdab26f379b98ac2041f9c424fde90665c12da259b0ebaf02ca88f035a.
The F02 one-read snapshot and this search patch affect distinct hunks;
both orders and reverse application were separately checked on exact
cold-count source. Merged CollectionPassages hash
b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174
and PassageIndex
1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a.

Run `python3 -B ci/f03-admitted-hit-cap-draft/test_source.py "$PWD" -q`
for exact reversible source and synthetic SQLite controls. The future
distinct actual Swift host regression should construct three correctly
digest-key-sorted verified synthetic originals with 103 matching
paragraphs, reconcile only the later two, then add the earlier source
to actual cache without a worker witness; expect all-scope100 later
verified result, only-c100, explicit empty scope zero, unrestricted
index100 earlier, and exact original input/literal UTF-16 range.
No Swift compile, actual product/native run or performance benchmark,
no existing benchmark changes.
