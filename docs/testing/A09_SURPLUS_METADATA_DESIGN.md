# A09 remaining continuous/imported inner-page information: design gate

**Design only; no product source, fixture geometry, workflow or native
activation.** Exact source review of current formal product (branch
head 22194f13e0ae663038de2a26b8a83c854fa5669c /
a63ac94d9cb39bf6929f0a31f7f056221bb72a6a); formal source paths unchanged.
Independent fixed A09 correction already exists, but neither current
continuous nor imported layout inherits that fixed-only decoration.
This note must not upgrade either native acceptance result.

ROADMAP A01 requires full-screen paper, no permanent sidebar/buttons,
and no overlap with system avoidance. A09 requests inner left-page
information only without squeezing the actual text. These jointly
prohibit reserving a permanent left rail, replacing a printed page
with an information card, or creating a split for a reader that
currently has only one content viewport.

## 1. Continuous: a real left paper leaf exists; optional measured ink-free tail

Current exact source:
- ContinuousReader.Edition concatenates original pages with separators
  and uses ChapterPagination (CoreText framesetter, actual visible
  UTF-16 ranges). Its printed book has repaginated leaves, not a new
  source-page namespace.
- ContinuousReader.metrics reserves 72pt for the existing title/footer
  within its geometry calculation; this is **not proof of spare space**
  and must stay unchanged.
- SpreadReader.reader uses actual two slots in side-by-side spread:
  left pageSlot(base), right pageSlot(base+1). Its chapter branch paints
  the real CTFrame in a fixed Canvas and displays title and footer,
  bypassing fixed readingTrail. Both leaves may contain real text.
- ContinuousReader passes annotations[:] to that renderer deliberately:
  stored notes are original page IDs, not repaginated leaf indexes.
  ContinuousText.firstPrintedOffset(in:) avoids treating the preceding
  separator as a new source location. Existing save/resume and seen
  logic must not be changed.

A feasible reversible future decoration is an **optional ink-free
tail within the existing actual left CoreText Canvas**, not a second
layout or a taller view:
1. Admit only an actual inner two-pane side-by-side reading window
   and actual left printed leaf. Wide size/forceSpread/fixture alone
   is not physical inner evidence; the current exposed fold can be nil
   when flat, so preserve the real system division proof as discussed
   below. Hide on unknown/closed/compact/stacked/single/comparison.
2. Use the same exact CTFrame that CTFrameDraw uses and require its
   visible UTF-16 range equal the stored ChapterPagination range.
   Derive line origins and conservative union of all typographic bounds
   and actual glyph/image bounds in that Canvas's real flipped coordinate
   system. Include descenders/overshoot/fallback fonts. If any required
   bounds/range are unknown, unsupported, nonfinite, or no actual
   printable source is established, hide; absence of measurement
   is not blank paper. Only the actual unused bottom region below
   all occupied bounds is admissible, intersected with the existing
   safe paper area, not a nominal rectangle or hard-coded spare height.
3. Measure the actual decoration using the same renderer/font/scale
   in that region. Only if its complete text/track fits and stays
   strictly inside the ink-free clip may it draw. Prefer paint-only in
   the existing Canvas after CTFrameDraw (save/restore graphics state,
   measured clip); no new layout proposal, Spacer, padding, safeAreaInset,
   body displacement or click/tap surface. If measurements fail or the
   tail is short, hide the whole decoration. Existing double-tap
   original-line rect test remains unchanged; decorative words must
   never become tappable original text or enter quote/reading state.
   Accessibility metadata, if added, is separate labeled noninteractive
   actual drawn region, hidden in preview and when decoration absent.
4. Data must use original-source semantics. Use the actual printed
   leaf's first non-whitespace offset within its exact range and actual
   contributing original pages (check printable intersections per
   original page; never use raw separator offsets or repaginated index
   as original page). Show original page/range position and explicit
   position track, not read/completion percentage. Fixed LibraryText
   has page-heading strings, not a semantic chapter table: show an
   unambiguous original page title as “原版页题” or omit when multiple/
   unknown, never infer chapter ID from repagination. Curated subjects
   only if literally in that actual slice. Mark counts use valid
   original ReadingRecord.notes important flags with explicit source
   scope (“涉及原页重点” or “全书重点”), not visible note/visited-page
   claim. No new capture/remember/visit/save/graph/model/network work.
5. Preserve original opening/turn renderer contracts. ShelfView.leaves
   uses the same ContinuousReader.Cache and preview SpreadReader;
   any eligible printed decoration must use the same immutable source
   descriptor for preview/live and moving/underlying faces, or remain
   disabled until matched. LeafLayout currently keys renderLeaf and
   onChange resets drag, pickup, landing. A decoration-only descriptor
   must never trigger a geometric reset or change CTFrame/leaf size;
   a future separate render cache identity must account for actual
   source/leaf geometry/marks without changing turn state or anchor.
   Hide when the tools/curtain/other overlay occupies the region.
   No visual flicker/pop or stale cached decoration claim without
   actual opening and turn verification.

This is a concrete paint-only path, not a source-only acceptance
claim. First collect read-only actual CTFrame/left-slot/fit evidence;
do not change current product until the measured safe path is proven.

## 2. Imported TXT/EPUB/DOCX: no existing left leaf; only a real content-end tail

Current exact VolumeText is one edge-to-edge BookPaper and a single
ScrollView/LazyVStack of original-indexed paragraphs, with .padding(insets),
existing safe-area notice, scrollPosition(id:anchor:.top), row frame
preferences and VisibleReading anchor. It intentionally uses one
scroll namespace on the whole viewport. rowBounds may be lazy,
partial, stale or from a previous layout; missing rows do NOT demonstrate
unused screen space. It contains no left printed page. Current
ReadingRecord.seen is only populated initially for an imported book,
not a reliable cumulative visited/completion ledger.

A possible future **rare optional content-end decoration**, not an
invented left page/rail:
- Only in a proven actual inner dual-pane side-by-side window, with
  truly empty area below the entire current content, not a gap between
  paragraphs or an unmaterialized lazy row. Add a passive measurement
  of the existing post-padding content-stack end (no new row or height)
  plus exact actual last source paragraph visibility. Require final
  row fully ended above viewport bottom and actual stack end measured
  in that same scroll/layout generation, current snapshot/revision,
  current real viewport, active scene and stable idle scroll, no
  note/lamp/tools/closing or other covering panel. If last paragraph
  is offscreen/clipped, geometry stale or incomplete, no decoration.
  Intersect only the genuine end-of-content empty rectangle with the
  actual physical left safe pane and measured decoration footprint.
  Do not infer blank area from row count, text lengths, viewport
  width, or missing frames. Never add content to scrollTargetLayout,
  substitute scroll target, adjust position/readingBounds or change
  existing keep/dwell capture semantics.
- Render noninteractive optional overlay on existing paper; no sidebar,
  new HStack, column, padding/inset, width change, fake left leaf,
  synthetic layout or permanent UI. Tool visibility, archive dismiss,
  scroll/rotation/fold or source revision invalidates immediately.
- Title from actual current volume title; paragraph position from
  exact currently visible admitted original paragraph, not stale
  reading.page when geometry is missing; valid paragraphCount is
  denominator of position only. Important count from actual stored
  valid original paragraph marks with explicit scope, no inferred
  visits. No generic imported vocabulary from catalog hints, jacket
  preview, NLTagger guess or regex. If desired show only existing
  source-attested literal terms for exact current visible paragraph
  and captured revision; otherwise omit.
- Existing VolumeSnapshot only stores paragraphs/wordHeadings and
  validates digest at opening. LampText.headings is a heuristic regex,
  not authoritative chapters. DOCX wordHeadings is original structural
  heading only; label “原文标题” if actually applicable, no assumption
  every heading is a chapter. TXT/missing metadata has no confirmed
  chapter. Only after separately accepted E06 exact EPUB chapter
  provenance bridge may a chapter title be shown based on current
  digest/revision, exact paragraph in a verified span, current live
  collection membership/source check, actual visible anchor and
  stable source ticket. E06 availability explicitly says
  needsVerifiedDisplay, not evidence of reading. Hide on stale/unknown
  or nonchapter gap; do not infer chapter from adjacent heading or
  write a graph candidate as a side effect.
- Current ReaderLayout.spread can be forced or inferred from width,
  posture, division and compactPane. It exposes fold only when division
  active; when fully open, physical region can be inactive and fold nil,
  spine may be a midpoint fallback. To prove a real left pane, retain
  optional read-only *actual* system reservedRegions(.division,
  .includeInactive) frame in BookViewport/HingeBookWindow from the same
  proxy without modifying ReaderLayout's existing decisions. Require
  actual API inner-open state and actual vertical division with both
  panes owned, noncompact; convert both actual division and content
  viewport/end into one coordinate space. No midpoint/forceSpread/
  fixture or wide geometry substitute. If absent, hide.

There is no current safe source-only way to provide a permanent left
information page in imported full-width layout without changing A01.
If the user requires always-present metadata, explicitly choose a
separate on-demand information view through existing paper tools or
a genuinely new two-leaf imported pagination design; latter needs
design approval, source-anchor mapping and separate A01 acceptance.
Do not silently replace the one scroll viewport.

## 3. PDF is a separate path, not included in imported tail proof

ShelfView passes PDFVolume only volume/insets/close (not BookViewport);
original PDFKit page display and text reflow use a different per-page/
line anchor and separate ReadingRecord. Blank-looking original PDF
pixels may be actual page artwork/scan/white space; no safe left
decoration inside original page without a separately measured area
outside the actual PDF page, and never infer OCR/text from image.
Original mode unchanged. Reflow might later share passive genuine
content-end measurement with actual native BookViewport passed
read-only, but must preserve page/line/points/mode anchors and exact
PDF text-layer refusal. No original or reflow implementation here.

## Minimal next independently authorized native observation

Use actual Duo 27.3 expanded, native API/posture and actual system
vertical division/left-right pane coordinates; not -folioLab,
-forceSpread, manufactured midpoint or ordinary-phone substitute.
Keep exact A01 current full-paper mode. Add read-only diagnostic
observation only, in isolated candidate, with no altered layout/actions.

Continuous: one genuinely short final left printed leaf with possible
tail and one long/full left leaf, normal and larger font; capture
actual left/right Canvas, real CoreText visible source ranges,
occupied line/glyph bounds and measured spare region in actual native
coordinates. Verify original fixed source/UTF16 anchor, record/page/
seen only actual existing changes, actual text/footer, paper and
tools overlap, fold/reopen/turn and opening resting handoff. Proof
of real eligible spare before decoration; prove absence on full leaf
and unknown/native unavailable. A later implementation must compare
same exact body ranges/ink geometry with/without optional decoration,
verify complete metadata fit/non-hit and untouched original recorder.

Imported: genuine small Files TXT/EPUB/DOCX short terminal content
and long paragraph/full viewport; actual native left/right pane,
row geometry, last actual row and post-padding stack-end observation
in same idle viewport, actual original current paragraph/record
before/after normal scroll and fold/reopen. Prove a real eligible
end-tail or report none, do not design a synthetic split. Confirm
chapter with/without genuine metadata separately after source proof.
PDF original unchanged; later reflow-only observation as independent
case with actual page/line anchor and no OCR claim.

All visual/native conclusions remain pending. No code or fake
geometry is supplied in this note.
