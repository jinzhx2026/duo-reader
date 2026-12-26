# A03 actual RTL phone failure: physical-to-logical toolbar offset

Native run 51987691904 on iPhone17/iOS27.3 completed actual LTR arm,
then failed first RTL collapsed controls at x328 vs required >=366.
LTR fixture origin x237, width400, collapsed button width88. RTL fixture
uses the same geometry, logical trailing inset130 (physical left).
Actual RTL text/title alignment reportedly switched, supporting genuine
RTL environment propagation. Fixture badge alone checks launch arguments,
not the ReaderScreen environment; no claim of conclusive native cause.

Exact source: region uses logical inset values to compute a physical
horizontal interval and physical offset. LTR [0,270], center135,
offset -65, actual x237+135-44=328. RTL [130,400], center265, offset +65.
SwiftUI automatically reverses x placement in RTL; feeding physical +65
to its logical offset(x:) produces physical center135 and x328 again,
exactly observed. Required x458 is obtained by logical -65 in RTL.
The arithmetic is exact; genuine native rerun is still necessary.
Apple docs:
https://developer.apple.com/documentation/swiftui/layoutdirection
https://developer.apple.com/documentation/swiftui/unitpoint
https://developer.apple.com/documentation/swiftui/viewdimensions

Minimal independent patch after exact A03 failed prepared source:
PaperToolRegion.logicalOffset(rightToLeft:) converts physical to logical
only once at the boundary; ReaderScreen.chrome and ContinuousReader
toolbar use it. No change to physical interval/width, controls,
geometry assertion, navigation, test source, capture, cleanup, ledger
or receipt. Exact A03 test rerun is the actual UI regression; do not
relabel the failed run or assert native proof from pure tests.

If a new native diagnostic is desired, add simulator-only actual
ReaderScreen/ContinuousReader AX value containing environment direction,
physical min/max and chosen logical offset, and read it before the
first frame assertion. The current test's fixture label is inadequate
for that distinction. Changing generated XCTest source would require a
new exact source/gate/receipt identity; do not slip it into this patch
or reuse old generated test hash. The actual visual RTL corroboration
and expected x make the minimal sign candidate independently testable.

The separately ordered imported A03 D10 follow-up has the same physical
.offset(x: region.offset) at collapsed and opened toolbar boundaries.
It was not part of failed phone fixture and is not touched here; when
constructing future ordered combined source, rebase and correct those
two calls plus any overlapping E02/other reader changes under a separate
exact gate. Do not alter frozen 30/34/35 source inputs or existing
workflow/receipt.

Save as ci/a03-rtl-logical-offset-draft. Apply only after exact A03
capture.prepare on disposable activation source 3d093c8e209da4e3058379ac5f5c7ed16027f483.
Offline exact preparation and source-bound x counterexample test:
    python3 -I -B ci/a03-rtl-logical-offset-draft/test_candidate.py /complete/repo
Pure Swift fixture after patch:
    swiftc DuoReader/ReaderLayout.swift ci/a03-rtl-logical-offset-draft/RTLToolOffsetChecks.swift -o /tmp/a03-rtl-logical-offset
    /tmp/a03-rtl-logical-offset
Linux offline test passed, no Swift compiler/native execution here.
