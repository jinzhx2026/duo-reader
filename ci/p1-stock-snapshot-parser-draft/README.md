# Dormant P1 same-snapshot typed fact parser (synthetic only)

Exact public design source `0732d55608ffea4ed52e69ff2367bcf6435d4fe3`.
`DuoReader/ReadingRecord.swift` has an encoded JSON `page: Int` in
Data saved at the selected stock storage key, no embedded storage-key
field; the stock `DuoReader/DuoReaderApp.swift` binds `reader.sample.mist`
to 雾港来信. `DuoReader/LampSettings.swift` uses global `desk.points`.
Stock blobs: ReadingRecord.swift `fd912b6e91bb853492c786a1d42407eb2593cd69`
(lines21–24,60,160–161), DuoReaderApp.swift `016e75ab3f5888f3d121016eb8859f39d3468cd2`
(line69), LampSettings.swift `07c6a8a544dc6f88f1c625424c53848a4f078c66` (line329).
Existing `ci/a03-normal-launch-draft/checkpoints.py` checks page=1
only; `ci/e02-fixed-page-note-acceptance-draft/verify_source_and_record.py`
checks page=0 with font22 only. Do not reuse those exact receipt schemas.

This parser consumes only caller-owned immutable bytes from a bounded
synthetic plist. It reads no files, preferences, devices, processes, or
containers, performs no writes, no receipts, no network actions, and
does not retain or return the raw plist, record data, or unrelated
values. It uses standard Python plistlib and strict dict hooks for
duplicate decoded dictionary keys, plus exact XML structure/UTF-8
validation, nested JSON duplicate/finite-number checks, and binary
container cycle/depth/size guards. Accepted encodings: ordinary
UTF-8 XML plist v1.0 (non-UTF-8 declarations reject) or `bplist00`; no other encoding is accepted.
The synthetic test exercises actual duplicate top-level target/font keys,
nested plist keys, and nested/escaped JSON keys for both encodings.
This is not a general binary plist structural/canonicality validator:
all decoded/reachable dictionaries are checked, but no claims about
unreferenced binary objects, platform plist serialization, or malicious
non-synthetic inputs. Always rerun the synthetic controls with the
exact interpreter selected by a future approved host.

Only the exact BOOK key is admitted, with typed int page=1 (not bool),
required bookmarks array of typed integers (no imposed empty-set policy),
fixed continuous nil/false, no imported paragraph or flow position,
and global typed int font=22 (not bool). The book identity is the
dictionary key only, not independent evidence of the actual install
or book provenance. The required bookmarks field is checked because
ReadingRecord Codable includes it; this is still not full Swift
ReadingRecord decoding, validity, or proof of all optional fields. Result contains the two typed facts, fixed key,
size and SHA-256 only. Nothing is serialized or output by the module.
`compare_stable` requires two caller-supplied complete immutable bytes
and their independently supplied exact lower-case SHA-256 strings;
recomputes both digests and compares whole bytes; same values in changed
whole bytes reject. This is equality of the supplied snapshots only,
not evidence of the device, process stopped, same install, absence of an
intermediate write, real timing or capture. Exceptions have fixed messages
and no raw content; this does not promise Python memory zeroization.

From authorized separate scratch, with both exact files:
```sh
/usr/bin/python3 -B test_parser.py
```
Actual local control run: /usr/bin/python3 3.13.5, `-I -B` in-memory
compiled execution of these same files, 124 synthetic controls passed.
Filesystem was read-only, so no source files or bytecode created, and
no real plist read. Source text preserved separately. No App, signed
build, native or CI action. This is only a prerequisite helper, not
authorized wiring or raw transfer. A future P1 host/receipt must have
its own exact model/UUID/container/build/time/process/authorization and
optical/source scope, not inherit a pass from this parser.
