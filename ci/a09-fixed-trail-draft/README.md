# A09 fixed left-leaf truthful important count · isolated source candidate

Concrete product source gap, not a visual clipping diagnosis. ROADMAP A09
requires a left-page title, chapter, progress trail, topics and important
marks count, with decorations hidden when no space remains. Actual formal
`SpreadReader.readingTrail` uses
`annotations.filter { $0.key <= page }.count`, counting an ordinary note
as a mark even when `ReadingAnnotation.important == false`. The UI text
only says “已标记”. A valid current/earlier ordinary note alone means the
old caption cannot represent the requirement's **important** count.
The old percent is a position formula, not committed seen completion.

One precise presentation-only correction: new pure
`FixedTrailCaption.value(page:count:annotations:)` reports “阅读位置 N% ·
至此重点 M 处”, with only valid marked-important entries through this
left printed leaf, including the current leaf. Existing prior cumulative
scope retained and now explicit, not a count of all book notes/visited
pages, no proof the user read all earlier leaves. The original
position arithmetic unchanged for valid leaves, invalid anchors return
empty. A no-text starred note counts; an ordinary note, future note, or
invalid key does not. No change to stored ReadingRecord, notes, seen,
books, topic extraction, Canvas dots or typography/style, paper renderer,
opening or gestures; existing left-side, noncompact, >90pt surplus-only
overlay remains byte-identical. Native caption readability and layout
sizing still need real evidence.

Exact source anchor 7db59178f6ee96f2ef3ad4aa970a75d671dcc18e /
c84b3d69ca3acaec09e7c2f5ea93b786f988baef; formal base
1cede001a6f0767e31b81f4980e47b206ff31c60. Patch is separately checked
and reversed on formal SpreadReader 2397cc56… → 17ee2409… and already
proven cue-cleared combined36 source reconstruction map
29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f,
SpreadReader 14046b24… → 5b29b8ee…, independent same36 product map
f0340f46d62038fb208d3f0556199eb8ea74a1a8736984949820ccb091f75214.
The other35 postimages stay exact. Do not blindly stack with E02 source
or diagnostics touching SpreadReader. Existing real native and formal
code unchanged; this is a dormant source candidate.

Offline exact source tests:
    python3 -B ci/a09-fixed-trail-draft/test_check.py . <exact-ref> -v
Actual pure Swift future host from actual extracted product function and
exact real combined36 ReadingRecord/ReadingWindow (not replacement stubs):
    python3 -I -B ci/a09-fixed-trail-draft/check.py --repo . --ref <exact-ref> --out /private/new-a09
    swiftc -swift-version 5 -parse-as-library /private/new-a09/ReadingRecord.swift /private/new-a09/ReadingWindow.swift /private/new-a09/A09FixedTrailProbe.swift -o /private/new-a09/a09
    /private/new-a09/a09  # A09_FIXED_TRAIL_ACTUAL_CAPTION_OK

## Remaining A09 boundaries (not solved here)

Actual fixed branch shows title/author, chapter heading, and the trail
only on nonstacked dual left leaf with noncompact height and >90pt
available inside its existing Spacer. No actual short/long geometry
or overlap established by this source check. Future actual iPhone Duo
27.3 dual-leaf short chapter, long chapter, large font and tools open/close:
genuine normal note and no-text star at distinct original page indices,
future star ignored until the corresponding position, delete/star toggle,
at rest left correct count and same exact original ink/footer; verify
both actual left/right paper and system avoidance, no trail when compact
or insufficient actual surplus, no body displacement or overlays.
Ordinary phone is a contrast, not physical Duo proof.

Actual continuous `SpreadReader.pageView` chapter branch bypasses this
entire fixed trail; it renders a title, CoreText and page footer. Its
actual `ContinuousReader.Edition` maps repaginated leaves to original
source offsets; it intentionally passes annotations[:] into SpreadReader.
A future genuine continuous metadata implementation must derive chapter
and valid mark/subject scope from original page or passage mapping, not
the repaginated index, and not alter the CoreText canvas metrics,
source offsets, record or body fit. Test short/long chapter, real
font change, actual open/fold/reopen and same original anchor; avoid
invented chapter from a preceding separator. Existing fixed correction
does not claim continuous left information.

Actual imported TXT/EPUB/DOCX use one full-width VolumeText scroll,
without fixed leaves/trail. PDF dispatches a separate PDFVolume;
original/reflow modes have different evidence semantics. A dedicated
left metadata rail would change accepted full-screen A01 geometry and
needs distinct design + actual dual-screen validation, not an inferred
padding/column patch. Test genuine Files import with and without
confirmed chapter headings (no invented chapter), short/long content,
real current paragraph/position and starred notes, rapid scrolling
without false visit, actual fold/return/same anchor. PDF original or
text reflow remains a separate case, never infer OCR/text from original
images. No claim all A09 layout types are now implemented or accepted.
No native/push, private data or formal product edits.
