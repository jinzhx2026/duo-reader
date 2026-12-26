# A01 standard paper portrait/landscape native receipt (dormant)

Exact source freeze 078d29d84bf12ff9511c70002a9b97445f40bdc9
(tree 5b63ef15bb3cc5f2c0db96dd075bf59ef0534551). One ordinary iPhone 17
native XCTest case:
DuoReaderUITests/A01StandardPaperUITests/testPhoneStandardViewportThreePaperModes.
No workflow activation, native compile, simulator run or actual frames here.

The generated actual XCTest adds only private recorder barriers and explicit
real orientation checks around the six existing UI stages. Each capture
starts after mode/orientation/geometry are established; ends before any
orientation switch or next UI navigation. The final restore-to-portrait runs
only after last recorder stop ACK and allows the original baseline display
check. Six untouched, independent short native HEVC MP4 originals:
01-fixed-portrait, 02-fixed-landscape, 03-flow-landscape,
04-flow-portrait, 05-owned-portrait, 06-owned-landscape.
No recording spans a mid-clip rotation. The first portrait capture includes
the legitimate temporary first hint; optical assessment distinguishes it
from persistent toolbar presence and observes settled paper after its
normal lifetime. A02 independently owns that actual hint lifecycle.

Exact formal source, four source paths, generated Xcode project/plists,
three app and one UI test compiler records, arm64 bundle executable hashes
and exact plan are independently bound. The original pinned ci/import_fixture.py
generates fresh random-suffix synthetic TXT/EPUB before sole simulator create;
long-passage alternate env explicitly absent. Exact fresh input bytes, parsed
title and matching fixture number, actual built bundle bytes and final
local archive byte-addressed copies and catalog (two actual entries) are
bound independently. Imported paper geometry key equals actual EPUB digest.
The visible existing local fixture import is NOT Files/D09 ingress.

One real fresh simulator: exact Xcode27.3/27C47, iOS27.3, iPhone18,3,
arm64, native iPhone17 LCD baseline 1206x2622. Twelve bounded start/end
read-only native simctl io enumerate and app container/process observations
throughout one actual test bind same real LCD ID/name, app data container,
reader PID, exact original observation epoch/ACK, append-only geometry bytes
and actual final log. No opposite orientation geometry during any clip;
interactive root and actual printed Canvas/scroll viewport must already
be settled before that original starts and unchanged for that interval.
Actual AX/native geometry replay validates first page, normal native safe
area/extent, hidden controls and real paragraph/Canvas/viewport positions.
No synthetic viewport or physical/hinge proof.

Original native dimensions are NOT presumed by the landscape UI flag.
The existing baseline phone/summary, exact recorder events and hashes,
raw encoded sample-table parser and strict decoder row comparison are reused.
An additional raw ISO-BMFF tkhd parser independently binds exact affine
matrix/track dimensions to AVFoundation natural size/preferred transform
and full native decoded pixel size. Every original must be bound to the
actual native LCD pixel inventory. Portrait accepts natural upright
1206x2622 identity only. Landscape accepts natural 2622x1206 identity or
1206x2622 with actual exact unscaled native quarter-turn matrix and
positive presentation bounds; raw and native metadata must agree. Missing,
unexpected, reflective, projective, arbitrary translation, unsupported
orientation or duplicate samples fail closed. No transform is applied,
no retiming/remux/re-encode, no codec fallback. In particular, if actual
simctl produces portrait identity even in landscape, this candidate will
not admit it as landscape evidence. Actual 27.3 recording behavior remains
unverified. Exact native original six encoded sample counts, full native
decoded PTS/rows, hashes, strict monotonic timing, required duration and
first-PTS bounds are all mandatory. No optical synchronization claim.

Exact cleanup of sole native simulator UUID and one decoder precompile
before allocation. Private A01-UI-1/standard-paper-phone receipt, existing
v3 public age recipient and exact 25 allowlisted raw members including
six originals, bounded diagnostics and actual synthetic archive copies.
Each MP4 limited to 512 MiB and total transport remains <=4 GiB.
Only encrypted object.age may leave the future native job; no raw logs,
images, source bytes, keys or XCResult published. Partial evidence remains
failure-only. Receiver replays exact run/commit-bound source, fixture, archive,
actual original and geometry gates.

**fullEdgeOpticalAcceptance remains pending even if native lifecycle PASS.**
Independent authorized private optical review must examine the complete
six originals for actual four-edge paper coverage, ink not obscured by
system avoid areas, and absence of persistent floating or side tools.
Native geometry, AX and Canvas bounds alone are not optical/glyph proof.
No physical display, actual Files/share, fold or hardware claim.

Local tests are exact source/fixture preparation, generated source barrier
checks, synthetic six-original metadata/receipt and negative transforms,
wrong map/prefix/process, duplicate encoded PTS, omitted decoded sample
and truncated span, plus unchanged old original sample gate. Run:
`python3 -B ci/a01-native-runner-draft/test_runner.py . -v`.
