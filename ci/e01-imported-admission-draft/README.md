# E01 imported text direct annotation admission (ordered source-only)

ROADMAP E01 asks actual fixed/continuous/imported double tap without long
press/scroll/page-turn conflict, and no wrong nearby page for a long paragraph.
Concrete imported source admission defect: the actual VolumeText row gesture
unconditionally assigns PageAddress(book: volume.storageKey,page:i), unlike
its existing stable active dwell guard. This code admits a non-idle, inactive,
stale snapshot/store, clipped/offscreen, closing/settings/overlay, or already
pending-editor callback if delivered by the recognizer; a pending target could
be replaced before presentation. This is a source-level state admission gap,
not evidence that native SwiftUI recognizers actually collide. Do not tune
recognizer timing or claim real gesture resolution without actual native test.

Source fix only existing `DuoReader/PersonalShelf.swift` after actually
validated combined36 purge/filelist prior run52008882181 (activation
78e94919ff2500b96f36e271248faf99b0763621/tree
6d0a2ebc1246d6cae466db487b587b5fe17bb7c0). Review parent
86bb6627fc4fabb042b5b9349045db4ee804a30b, exact prior complete map
29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f.
PersonalShelf pre088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059
→ postcc95beb50d4a8920b8b46ad1a87b35c787f139db599c168a6a00ced71c70cbcc;
new complete same36 product map
937767ef92eda580b85a4d20223908a761a27b4fdca38a7bc12a1e752eff761b.

Use existing `VisibleReading.anchor(rows,viewport,tapped,em:...)` exact
preferred row, never readingAnchor/first/nearest visible; actual scaled
visible-row criterion permits a very long paragraph whose center is offscreen
and visible segment at least one scaled em. Reuse unchanged `candidate`
active/idle/no block/current admission. The actual direct row action accepts
only valid exact i, current snapshot/book/paragraph count and current store
id/file, active scene and idle scroll, no failed/closing/tool/annotation/lamp/
settings overlay. Existing annotation sheet/save/quote/capturedRevision,
reading progress, scroll/dwell, paper long press, rendering and existing
reader gesture recognizers remain byte-identical. No E02 Canvas/ReadingRecord,
A08 ReaderScreen, E06 VolumeSnapshot, fixed/continuous SpreadReader changes.
This is ordered on prior compiled36 only; separate E06/EPUB rebase if later
composed must use exact new preimages (do not apply to those variants blindly).

Fixed and continuous actual SpreadReader already check `!previewOnly`,
`landing == nil`, `drag == 0`; no deterministic conflicting recognizer event
or wrong-anchor admission proven from inspected source. Existing E02
continuous source transaction/Unicode offset candidate remains intact. The
future actual E01 verification must exercise fixed double tap/right/left
page anchor, long press and genuine drag/no edit, and real imported long
paragraph scroll/tap, earlier visible adjacent row vs exact touched row,
no edit during scroll or overlay, save/reopen correct row. Native recognizer
ordering and visual behavior are still unverified; no fixed/continuous
product fix or full E01 claim.

Install five files at `ci/e01-imported-admission-draft/`. Source tests:

    python3 -I -B ci/e01-imported-admission-draft/test_source.py . "$PARENT" -q
    python3 -I -B ci/combined36-purge-filelist-draft/run.py prepare --ref "$ACTIVATION"
    python3 -I -B ci/e01-imported-admission-draft/prepare.py prepare --ref "$ACTIVATION"
    python3 -I -B ci/e01-imported-admission-draft/prepare.py verify --ref "$ACTIVATION"

Exact actual source reconstruction/one path apply/reverse, same36 full map,
unchanged fixed/continuous/A08 predecessor and existing scroll/dwell/progress/
annotation commit source, wrong source/path negative. Independent Python
geometry fixture only expresses expected admission, not actual Swift runtime.
Future pure Swift fixture compiles exact actual `VisibleReading` extraction
(e16baa2f2fe52c5ba9dcb9587483f1a2e4b521a1129894d4f847d9ac4395874f) from
reconstructed source; no product shim or test-only runtime callback:

    python3 -I -B ci/e01-imported-admission-draft/prepare.py extract --ref "$ACTIVATION" --out "$PRIVATE/actual"
    swiftc "$PRIVATE/actual/VisibleReading.swift" ci/e01-imported-admission-draft/AnnotationAdmissionTests.swift -o "$PRIVATE/e01"
    "$PRIVATE/e01"

Local Linux has no Swift compiler; the optional actual Swift fixture is
explicitly skipped, not passed. Future native compile/UI/capture/cleanup
required separately. No formal product edit, native run, push or workflow.
