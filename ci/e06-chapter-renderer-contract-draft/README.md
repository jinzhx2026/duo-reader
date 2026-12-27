# E06 actual imported chapter-end renderer evidence plan (source-bound, dormant)

## Actual boundary

- 52082058963 actually passed old/new pure identity host contrast; activation
  592a42b1e43df7a76d8719ca80c83fb01a46afed / 15765318c43ee7e649f429164eea6f748da28b3a.
- 52041742777 actually passed corrected real snapshot/EPUB metadata host;
  combined39 52037031641 passed strict app compilation even though its
  E06 host compile initially failed. Existing pure grapheme/dwell/offer
  tests 51983551374 remain historical. None is renderer or chapter-end UI.
- Exact independent E06 source reconstructed from actual36 78e94919:
  map c0bf450514700006fe9cddfbcd65bfe47892ad376084c9fa8196b51a14e40d66;
  PersonalShelf 07e4a1a14886eef10530fd3a55aa1d1faba287a242fdf038b7f57200bab4b2f8,
  ChapterSnapshotProvenance 8726f42a9b9b771f98666673e3a1638a0979a214f9efb880967deb5ad9220983.
  The formal product is not this candidate. E01 overlap must retain its
  later annotation admission; existing exact E01/E06 composition remains
  separate, not automatic integration.
- Actual candidate VolumeText uses SwiftUI Text for every normalized
  paragraph in a LazyVStack. Row GeometryReader / one scaled em intersection
  selects a reading anchor; existing 1.4s dwell captures prefix(240), not
  exact displayed sentence/range. Progress and annotation state are not
  chapter evidence. VolumeSnapshot.chapterAvailability is worker-only,
  returns needsVerifiedDisplay, not called by this view. It rechecks exact
  live bytes and returns validated EPUB chapter spans; TXT/PDF/ambiguous
  EPUB have no eligible chapter. No curated/sample chapter identity may
  be invented.
- Current appearance/controls/settings/annotation/lamp/closing state,
  scroll restore and programmatic position, parent ShelfView opening/
  closing jacket and HingeBookWindow viewport supply independent
  occlusion/lifecycle boundaries. A hidden tool panel still leaves a
  PaperMargin; its actual bounds or conservative exclusion matter.
- ChapterLab is simulator-only and records its visible page ranges on
  initial mount. ContinuousReader draws a separate source.pages edition
  and its CoreText cue is not the actual imported text renderer. Neither
  can provide an E06 chapter-end proof.

## Decision: do not attach the offer UI to the existing row anchor

Apple documents SwiftUI Text.Layout.CharacterIndex as opaque, intended
for layout-relative positioning rather than mapping to source strings
([CharacterIndex](https://developer.apple.com/documentation/swiftui/text/layout/characterindex)).
It has no supported conversion to the original String.UTF16 index.
Counting glyphs/runs/indices, ordering them, assuming 1 glyph=1 Character,
or matching glyphs by the text of a neighboring row is invalid (ligatures,
combining marks, emoji ZWJ, bidi, newlines, truncation). A separate CoreText
measurement of SwiftUI Text is also not evidence that those glyphs were
the ones displayed. Typographic bounds are not actual ink or panel pixels.

### Gate R1 — passive actual renderer observation, diagnostic only

Use isolated exact E0637 disposable normal-reader source; no production
surface or new button, no alternate renderer, no progress/timing changes.
A test-only paragraph tag (TextAttribute via Text.customAttribute) can
label each actual Text with its paragraph ID and immutable generation.
Read actual Text.LayoutKey.AnchoredLayout preference within the real
ScrollView and resolve its origin in the same GeometryProxy coordinate
space as the measured viewport/overlays. Apple documents
[AnchoredLayout](https://developer.apple.com/documentation/swiftui/text/layoutkey/anchoredlayout),
[customAttribute](https://developer.apple.com/documentation/swiftui/text/customattribute(_:)),
[layout truncation](https://developer.apple.com/documentation/swiftui/text/layout/istruncated)
and [typographicBounds](https://developer.apple.com/documentation/swiftui/text/layout/typographicbounds).
Observe actual line/run/slice typographic rectangles, unique tag/version,
untruncated status, location, viewport, scroll geometry/phase and
occluding actual region/screen state. Do not convert opaque character
indices to integer/source offsets, and do not emit a source range,
reading claim or chapter-end event even if the whole row fits.

Passive observer collects bounded private diagnostic rows, not in body
side effects: resolve layout in view evaluation, dispatch immutable
snapshot on actual changed observation in an outer diagnostic callback;
deduplicate exact generation only, preserve chronology, fail closed on
missing/duplicate/inconsistent tags, stale geometry, unsupported layouts,
truncation, nonfinite/overlimit rects, or incomplete logs. No raw paragraph
text or private user data; fixture-only paragraph ID/hash and numeric
geometry. Any report needs actual runtime data, no synthetic substituted
assertions. No UI permission model change or source verification bypass.

Before claiming R1 useful: real Apple Swift API compile and ordinary
iPhone 27.3 real reader layout; exact old/new default visual parity
(font, line spacing, text breaks, AX/accessibility IDs, physical viewport,
anchor and tool hit targets), both original untouched full-speed clips
with independent sample/visual review if comparing sources. Test clipped
tall row, offscreen/lazy row, truncation, mixed CJK/bidi/emoji, appearance
and overlay changes, phone rotation/fold transition. R1 can only say an
actual layout was observed, not which original characters were viewed.
A fallback proof is unavailable if missing; do not add a dead button.

### Gate R2 — actual renderer-owned original source ranges (new review)

For reliable partial ranges use actual text-drawing path with source
mapping, not a parallel invisible layout. Candidate direction: a
CoreText-backed paragraph surface whose exact attributed source and
CTFrame are both used for drawing and for line/run range capture.
[CTLineGetStringRange](https://developer.apple.com/documentation/coretext/ctlinegetstringrange(_:)),
[CTRunGetStringRange](https://developer.apple.com/documentation/coretext/ctrungetstringrange(_:))
and [CTRunGetStringIndices](https://developer.apple.com/documentation/coretext/ctrungetstringindices(_:_:_:))
provide original backing-string ranges/index data. For first limited
release admit only fully contained actual rendered lines with exact
grapheme-bounded source spans and all runs/ink bounds within effective
viewport, no truncation, overlay, scaled/clipped/animated texture or
partial grapheme. Check actual rendered transform/orientation and
reject unsupported range/ink mapping; do not derive partial clusters
from monotonic glyph index assumptions. Actual visibility is device
geometry/render evidence, not proof of human perception or physical
panel pixels. Higher fidelity partial glyph-cluster support can follow.

This is a renderer change and is not safe to apply blindly. Preserve
exact same source bytes, paragraph IDs and storage, Dynamic Type and
desk font/paper/dim, line/row spacing, width/RTL, headings, annotation
highlight/tap, position, scrolling, settings return, all accessibility,
focus/controls and placement. Require real side-by-side default UI
parity and exact before/after source, anchor, controls and motion
evidence before promotion. CoreText in existing ChapterLab/SpreadReader
is design reference only; don't silently switch real VolumeText to that
simulator-only sample. No new model/narration, auto download or storage
migration. Product paths remain untouched here.

### Gate R3 — semantic source coordinate and forward landing

Bind only actual verified VolumeSnapshot chapter identity, exact source
digest/revision, mappingVersion, base64 path and manifest ID bytes with
unambiguous framing, exact paragraph index span; construct stable chapter
coordinate map from immutable normalized paragraphs. Original parser
paragraph text/indices remain unchanged. If flattening into chapter text
for current pure extractor, one explicit structural separator per
paragraph is required to prevent cross-paragraph false sentences.
Separator is a coordinate sentinel, **never** displayed source range.
Map each real paragraph-local UTF16 span by exact original source bytes,
full Character endpoints, safe arithmetic, within chapter only.
Keep row/source identity and byte-verification ticket; no canonical
normalization, no matching against another paragraph or repeated quote.
Reject synthetic separators in any observed range or output quote.

Current pure Presentation.commit's final.lowerBound <= oldLast+1
requires contiguous integer coordinates. Across paragraph boundaries
the structural separator creates a gap; never mark that separator as
shown to trick the current gate. Future distinct reviewed transition
adapter must explicitly prove adjacent original paragraph indices and
allow only their known structural boundary (one sentinel coordinate),
while keeping actual shown ranges disjoint. An intervening unshown
source character/paragraph remains a gap and blocks forward-end.
Existing pure helper remains unchanged until this adjacency proof and
new regression are reviewed. For excerpts, retain complete sentences
wholly contained within one original paragraph, no cross-sentinel quote.
Display exact original quote, same chapter/paragraph source label.

Real UI landing state machine:
- Stable initial mount/restore and reflow may collect valid genuine
  display ranges but never count as forward-end. Any seek, programmatic
  scroll, font/orientation/hinge/layout/appearance change, background,
  settings, tools, annotation/lamp, parent transition or source change
  invalidates pending ticket and forward adjacency, even if final
  geometry equals old. Proven earlier exact coverage may remain in
  session only if same source, per existing adapter semantics.
- Use real onScrollPhaseChange with ScrollPhaseChangeContext.geometry
  (Apple [context](https://developer.apple.com/documentation/swiftui/scrollphasechangecontext))
  and actual measured user .interacting then .idle, optional deceleration.
  Reject programmatic .animating, bounce, reverse, discontinuity, unknown
  phase, changed host generation; require actual settled positive logical
  forward scroll and adjacent original ranges, not position counter or
  velocity alone. No forward event on initial or restored final row.
- Candidate snapshot includes exact source/chapter, viewport+occluders,
  layout/render generation, actual ranges, foreground/landed state;
  begin only after stable render. Cancel/restart on any intervening
  event, even if equal final fields. Use >=1.4s uninterrupted active
  dwell then worker-only source file/key/revision digest recheck, after
  work re-validate same generation, ranges, lifecycle and active
  collection membership immediately before commit. No main actor hash.
  Cannot promise atomic external file freshness; recheck before showing/
  manual regeneration, invalidate on observed source changes.
- True next forward settled display reaches last actual source character,
  previous committed non-final display adjacent, no unobserved gap,
  same verified chapter identity. Offer only complete previously covered
  original sentences; skipped content excluded. No hidden page, unseen
  chapters or global progress percent substitutes.
- Surface label 原文摘录（本地）, exact chapter/source, ignore/dismiss
  and explicit regenerate only from committed same-source coverage;
  no auto model, network, storage, notes, progress, narration or
  permissions. No auto-navigation. No offer without proof.

## Minimal real acceptance order (one serial native lane, later only)

1. R1 actual normal seeded fixture diagnostics on same exact app source,
   not a successful E06 acceptance. Source matching exact and private
   untouched original film. Then independently review R2 source parity;
   don't skip R2 merely because R1 shows frames or tags.
2. One deterministic self-authored EPUB with validated nav+spine chapters,
   front matter without chapter, two chapters, repeated sentence in
   different paragraph, long split paragraph, CJK+combining+emoji+RTL.
   Native normal app import through actual Files if available, preserve
   original digest and real catalog; seeded fixture is explicitly narrower.
   R2 actual renderer capture, explicit fresh source and known ranges,
   same UI geometry/appearance and no test-injected scroll positions.
3. Positive ordinary chapter-end: real adjacent forward scroll, at
   least one earlier genuine non-final commit, whole final grapheme,
   stable >=1.4s dwell and source recheck, one exact local original
   suggestion; skipped sentence and other identical quote not included.
   Dismiss/ignore, no spontaneous reopen, manual regenerate exact.
4. Negative as independent actual observations in same appropriate
   fixture or separate one-case runs: mount/restore directly to final,
   one-em/partial/covered/tall glyph, jump over an unobserved paragraph,
   reverse/bounce, reflow/font/orientation/fold/background or overlay
   during dwell (before and after async commit), equal-length source
   swap and restored bytes, stale generation, missing/ambiguous metadata,
   other format and other chapter. No offer in negatives. Exact original
   notes/progress only change via existing reader interactions, not E06.
5. Actual original HEVC and strict native sample ledger/clean owned device,
   private authenticated exact source/commit and actual raw epoch path,
   independently reviewed optics. Human physical Duo acceptance separate.
   No user text goes to any provider; fixture-only observation. Actual
   renderer/permission/product/physical acceptance stays separate.

Current deliverable is architecture and source verification, not Swift
renderer code, diagnosis of actual present pixels, or product completion.
No source edit/native/push. Explicit approval/parity needed for R2.
