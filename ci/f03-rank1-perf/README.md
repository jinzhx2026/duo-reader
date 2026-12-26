# F03 rank-1 integrity-check synthetic performance observation

Standalone evidence bundle for future review, not product code or a native
result. Rerun with Python 3 and SQLite compiled with FTS5 trigram support, in a
clone containing formal base `1cede001a6f0767e31b81f4980e47b206ff31c60`:

    python3 -B measure.py <complete_local_repo> > new-result.json

The script reads only exact schema source from the specified Git commit;
creates 169 fabricated source books/21,632 rows using the existing public
synthetic PassageBaseline fixture pattern (2,757,715 UTF-8 bytes); constructs
an isolated temporary SQLite DB, then removes all data at exit. It never reads
a user's library, modifies the checkout, activates CI, accesses secrets or
runs native audio/UI. Seven bounded warm repeats, alternating paired order,
150-second benchmark deadline with SQLite progress cancellation. Exact
FTS5 external-content schema/trigger SQL, actual snapshot aggregate, trigram
query and rank-1 integrity check. Healthy retry model includes real synthetic
file stat/read/SHA-256, no parse/rebuild. It does not reproduce Swift actor,
SwiftUI, actual source parser, simulator or physical-device performance.

## Recorded observations (median milliseconds)

| Measure | Median |
|---|---:|
| Long no-hit query only | 0.516 |
| Rare hit query only | 0.794 |
| Snapshot aggregate only | 6.417 |
| Rank-1 integrity check only | 102.963 |
| Open + snapshot + long no-hit query | 7.762 |
| Same plus rank-1 | 110.268 |
| Healthy retry (SQLite + synthetic source hash) | 10.456 |
| Same plus rank-1 | 111.186 |

Linux x86_64, SQLite 3.55.0, Python 3.12.16, 9 reported logical CPUs,
13,225,984-byte derived DB, warm local file cache. Full timing samples and
min/max are in result.json. The original measured script and output have only
been sanitized to omit kernel/path identification; no new measurements or
changed timing values. No host names, absolute internal paths, real source
content or real user data retained.

Rank-1 adds about 103 ms to the long-miss path and dominates local DB latency.
Explicit retry overhead is reasonable for an intentional action on this
synthetic host; frequent zero-hit queries may be noticeable, particularly
with the existing 250ms UI debounce. Do not extrapolate to Mac/Duo/iPhone or
claim unacceptable native latency before measuring actual same-device baseline.
Keep fail-closed correctness. Only if measured integration performance demands
it, separately review a reliably unchanged DB-generation integrity witness
(same connection SQLite data_version, exact file identity/replacement and own
mutation invalidation, explicit retry always checking); never reuse a witness
on unknown/change, nor compare data_version across different connections. No
optimization or product modification in this bundle. Rank-1 zero-result
follow-up still does not guarantee detection of incomplete positive matches.

Independent second run of the same script and exact synthetic corpus on the
same class of Linux environment is retained as repeat.json: median open +
snapshot + long miss 6.813 ms → 105.231 ms with rank-1; healthy retry 9.382 ms
→ 110.327 ms; rank-1 alone 101.805 ms. This independently reproduces the
roughly 100 ms additional cost; neither run establishes Apple-device latency.
