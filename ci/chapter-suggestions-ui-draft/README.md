# E06 actual-reader boundary and dormant presentation adapter

Base: formal product 1cede001. Frozen helper: 32783c9084f9c797e7d42e445ce0e027c87b1001 exact bytes. No formal checkout/UI change, progress/notes writes, model calls or network. This is a source-only adapter; it does NOT close E06.

## Actual source facts

- LibraryText has subjects/pages only. Embedded page headings are not an explicit chapter map. ContinuousReader.Edition paginates ContinuousText(source.pages) as a single body; ReadingRecord.ContinuousText.mark labels the body "continuous" with revision "1". The last flow page is not certified chapter end. ContinuousReader onChange(of: visible, initial:true) visits on mount; ReaderScreen similarly commits initial window. Neither verifies active physical display.
- ImportedBook.parse reads EPUB OPF spine but flattens each part.blocks into one blocks array, then normalizes/splits into paragraph array (350-character chunks, trims). Independent spine provenance and chapter landmarks are lost. TXT and DOCX likewise lack verified chapter boundaries in this API.
- VolumeText's existing active 1.4-second dwell checks scene, stable anchor, no annotation/lamp/closing, revision and file digest. VisibleReading.anchor explicitly permits a single scaled em of a tall paragraph in viewport. Dwell captures prefix(240), not a proven viewed full sentence/span. CitationReview/record evidence cannot become stronger by relabeling.
- ShelfView ReaderScreen opening/closing transitions and parent hit-test controls must participate in future proof. Adapter does not observe renderer events itself.

## Contract

Actual chapter-aware renderer supplies verified immutable edition/chapter/revision + exact original text, full visible original UTF-16 range(s), foreground/unobscured/landed conditions and semantic arrival. No counter inference. Begin fresh ticket and commit only after uninterrupted active dwell and independent source/geometry recheck; cancel/restart on every relevant intervening event even if final fields return to previous values. In-flight ticket invalidates predecessor if replaced before commit. Only contiguous forward arrival from prior committed non-final display reaching chapter end offers once; initial restore/seek/reflow to end cannot. Never infer skipped sentences.

Bytes compared exactly, including equal-length replacements. Source/identity change clears evidence/offers. Interrupt invalidates sequence/pending and dismisses surface; proven coverage stays in memory only. Explicit regeneration uses committed same-source ranges and revalidates entries. UI must run rows(...) on state events, not mutate SwiftUI state during body evaluation; render returned snapshot only while source/display still bound. Label 原文摘录（本地）, show chapter/source provenance, dismiss, ignore, manual regenerate. No automatic navigation, save, note/progress mutation, model generation or persistence. Actual UI intentionally absent.

## Future EPUB metadata design (separate review)

1. Keep existing blocks order and normalization EXACT; add optional provenance sidecar. At OPF spine iteration capture stable item id, resolved normalized internal path, occurrence index (duplicate references possible), and block ordinal alongside each block. As unchanged normalizer emits paragraph chunks, retain source block association and existing paragraph index, group stable half-open spans per spine occurrence. Empty/skipped entries remain empty, never renumber paragraphs. EPUB spine item is not inherently a chapter: split/coalesce only when validated EPUB navigation/NCX targets or authoritative chapter markers map uniquely to emitted blocks. No reliable explicit map means metadata nil and automatic suggestions unavailable.
2. Bind sidecar to immutable existing file digest and exact parser normalization/version; additive and optional on old snapshots/caches. Do not change digest definition, paragraph counts/text/index, ReadingRecord keys, positions, bookmarks, evidence, or citation paths. Rebuild only from digest-checked original bytes, never renumber or reinterpret old seen sets as newly visited ranges. Exact old/new parser parity tests: trim, duplicate spine refs, empty blocks, long split, repeated headings, multiple chapter landmarks in same spine item.
3. Renderer supplies actual measured line/glyph coverage, not one-em row intersection or prefix240. Convert paragraph visible UTF-16 ranges into stable chapter-text coordinates preserving exact bytes and defined separators; reject gaps or split grapheme boundaries. Active foreground no-overlay no-close dwell and digest immediately before commit. End event from true forward navigation/scroll reaching final source range after earlier committed adjacent display; mount/seek/font/fold never synthesize. Only fully covered sentences; no generated summary.
4. Existing progress logic unchanged; E06 ephemeral state separate. Real acceptance: immutable multilingual EPUB with known metadata, actual chapter-end read, skipped paragraph excluded, close/restore no auto offer, ignore/dismiss/regenerate, exact source/revision, equal-length replacement invalidation, unchanged notes/progress except existing native reading behavior, fold/reflow/background/overlay and stale task rejection. Missing/ambiguous map keeps feature dormant.

## Verification

Linux python test_offline.py 6/6 PASS: exact-source anchors and independent simple end-policy model, not Swift compilation. No swiftc on host. Run next on Swift:
    swiftc ChapterSuggestions.swift ChapterSuggestionPresentation.swift Tests.swift -o /tmp/chapter-suggestions-presentation-tests
    /tmp/chapter-suggestions-presentation-tests
No native UI, iOS compile or hardware claim.
