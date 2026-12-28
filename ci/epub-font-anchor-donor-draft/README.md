# EPUB same-paragraph later-sentence font-reflow donor (source only)

Independent new synthetic original EstuaryShift.epub, title 雾汐测绘簿,
author 合成校验. The original EPUB8 donor and first-readable reopen
candidate are untouched. No imported real book/user library/third-party
text, no external asset.

Deterministic stored ZIP (mimetype first, fixed metadata, manifest/spine
order differs, non-linear nav excluded). Exact EPUB SHA256
30871607b06235fbee5f5936f5d5ac0554cd39cad114f1cdec6a1aeba968ce03.
The independent package verifier walks container, OPF linear spine and
XHTML direct paragraph elements rather than trusting builder rows.
Expected seventeen source paragraphs, target zero-based #3 (the fourth),
344 BMP Chinese characters and punctuation, no whitespace/nested markup.
Thirteen trailing paragraphs give genuine scroll room after the target;
actual viewport geometry still must meet the before-state precondition.
This deliberately stays below the actual frozen ImportedBook's 350
character split threshold (source SHA b5c0eb8...); otherwise a long XHTML
paragraph could become different reader paragraphs. Actual macOS/iOS
parser has not run; verify real imported row count and sufficient trailing content, target complete
source hash and exact donor callback in a future native case.

Target exact UTF-8 SHA 7f2524a30c27f32619c265f852ba53d3a83a542e6b42f9893c92b0442c88e488.
Two complete, unique source sentences late in that same row:
- A: source sentence #6 (zero-based), begins 青铜罗盘, UTF-16 offset229 length38.
- B: source sentence #7, begins 黄色风筝, UTF-16 offset267 length38.
Immutable manifest contains exact UTF-8 and UTF-16LE checksums for both
and all seventeen paragraph source checksums. A and B are not the same
semantic source position. This is text identity, not rendered lines.

## Proposed future legitimate ordinary UI test, not implemented

1. Use an exact separately reviewed product source that supports native
   owned-text appearance (A06 scoped candidate) and ordinary actual real
   Files donor export/import. Verify original digest, callback, real
   parser rows, title, and exact target row. No fixture seeding.
2. Use ordinary existing appearance controls; read back selected effective
   font value (e.g. 24pt). Using actual ordinary scroll interaction
   before the font transition, reach a state where B is the first fully
   readable complete sentence in the target, at the top of the relevant
   text viewport, distinct from A. The actual uncut original must show
   the full sentence; paragraph AX full label or one em is insufficient.
   If 344 characters at permitted font fit or B cannot be established,
   report a precondition failure rather than declare same-sentence.
   An independently admitted actual OS Dynamic Type setting may be used
   as a separately declared case only if necessary; never fake geometry.
3. Begin original continuous evidence before opening normal owned-reading
   appearance. Actually hit/tap settings, change font via existing
   desk-smaller/desk-font control (e.g. 24→22), confirm new value and
   dismiss through actual Normal UI. Record settings interaction and
   settled return. No compensating scroll, coordinate fallback, injected
   state, paragraph splitting or synthetic hit/line mapping.
4. Independently inspect the original before/after for the same full
   B sentence as first-readable, target paragraph/source unchanged and
   new size confirmed. If A or an earlier sentence becomes first, report
   mismatch; if both are visible without a decisive first-readable
   position, report indeterminate; if only AX row identity survives,
   report same-paragraph only. No claim based on assumed SwiftUI offsets.
5. Preserve unchanged actual source, original video raw sample/PTS, actual
   recorder/UI lifecycle, optical review and cleanup gates in any future
   separate runner. No physical Duo folding, close/reopen or DOCX claim.

## Offline exact-source checks

    python3 -B build_fixture.py /tmp/EstuaryShift.epub --manifest /tmp/estuary-ranges.json
    python3 -B test_fixture.py /path/to/exact-public-repo -q

3/3 passed (0.013s) against exact bcbacf815816ba1cbf5b8e1776d2118e19243794.
Deterministic bytes, independent spine/XHTML/range digests, source parser
threshold pin, wrong bytes/range/index/digest/order negatives. No SwiftUI,
actual import, native layout, original video or optical proof generated.
