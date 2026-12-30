# Dormant PDF shelf bookmark authoritative-count adapter (Apple-only)

Current CollectionStore creates an owned one-page teaser as display text;
LibraryView.shelfBookmarks feeds record.paragraphCount ?? teaser count into
ReadingRecord.shelfBookmark. PDFVolume.select has real PDFKit pageCount when
open, but does not set paragraphCount. Therefore an otherwise visited PDF
collapses to the one-position middle of the spine. Do not use text paragraph
count to fix PDF or accept a naked sidecar/page guess.

This package is an exact typecheck-only overlay plus native adapter source.
It has NOT executed or compiled on Apple. Reconstruct the corrected existing
envelope and strict lexical parser from the exact pinned reversible recipes,
then add VerifiedPDFShelfBookmark.swift and the one reversible LibraryView
edit in a disposable copy. No new SDK/runtime/workflow or app source changes
are activated. Adapter only accepts existing typed same-publication pair and
exact frame from the current owned source; production has not adopted that
pair yet. Future caller must prove live catalog identity/revision, immutable
owned path and current exact publication frame in the current actor; bare
URL/owner string or a guessed legacy sidecar is not a witness. The current
heldForCurrentProduct unconditionally returns nil and must not be replaced
with a fake success, guessed count, or blind legacy migration.

Strong route: existing VolumePDF.read verifies true stored PDF digest; the
adapter decodes those same immutable bytes using actual PDFKit and obtains
pageCount; selected and last pages must exist. It derives actual eligible line
count from selected page and re-decodes the exact corrected pair frame with
true count, checks typed identity/page and bounds, no paragraphCount state.
Current catalog+frame is rechecked after detached bounded read, before native
parse, before returning projection. No file/store writes or normalization.
The after-build adapter still needs native runtime and ownership integration;
do not cache across unverified catalog/file/record epochs or run from body.

Consumer HOLD omits a PDF marker, rather than reporting a false midpoint.
Existing Shelf3DView and ShelfVolume.reshelve both default missing key to
.unopened; ShelfVolume.updateRibbons sets count=0 and disables all ribbon
children, so no physical visited marker appears while evidence is missing.
This is evidence-unavailable, not changing saved reading state to unopened.
Stock sample/ordinary and all non-PDF branches stay byte-identical; a true
single-page PDF may only use normal one-page midpoint once genuinely admitted.

Native later: use exact existing public synthetic originals (two-page A/B
and mixed three-page scan), record same source digests, actual PDFKit counts
and selected page identity, exact same corrected publication frame; separately
test first, middle (3+ pages), last, one-page case, foreign/missing/ambiguous
pair, stale catalog and archived/changed source. Hold if runtime/toolchain or
source/record pairing is unknown. Then actual shelf ribbon and reentry recording
on ordinary and real Duo. No Linux pageCount assumption or alternative parser
can establish the PDFKit result and no native visual proof currently exists.
