# E06 independent local chapter-end extracts candidate (source only)

Roadmap E06 lacks dismissible chapter-end suggestions/manual regeneration.
Existing ChapterEvidence (chapter lab only), CitationReview and shared reader
remain unchanged. E07 optional on-device Foundation Models remains a separate
consent/device/locale verification task, not claimed here. No model calls,
cloud requests, source fetching, progress or note updates.

chapter-suggestions.patch adds exactly one new pure Foundation product file,
DuoReader/ChapterSuggestions.swift. It is not applied here. Original source
pins checked by test_offline.py (ChapterEvidence, ChapterLab, CitationReview,
ReadingRecord). The local helper takes a verified immutable edition/chapter/
revision and original text plus actual displayed UTF-16 ranges from caller.
Complete Chinese terminal/question/exclamation sentences only; no guessed
period abbreviations, newline fragments or trailing partial sentence.
Closing punctuation retained exactly, no truncation (240-character cap).
All UTF-16 units must have been displayed. Distinct exact UTF-8 quotes,
subject hit count then original offset deterministic order, at most 5.
Each entry carries exact edition/chapter/revision/offset/length/quote and
revalidation checks identity, exact bytes and actual coverage. No relocation
to a changed edition or matching substring.

Ephemeral Session supports a one-time automatic chapter-end offer only on
a fully visited final original range, explicit request anywhere, dismiss or
ignore with no mutation of reader/record and no persistent writes. Reopening
is explicit; refresh invalidates stale entries. The caller must bind revision
to verified source bytes, not use stale displayed ranges from another
revision. The helper cannot itself prove physical visibility or consent;
actual chapter-end event must come from confirmed active displayed final
original range, never merely a page counter, prewarm or progress estimate.
New UI should show label 原文摘录（本地）, source chapter/edition/revision,
and offer ignore/dismiss/manual regenerate. No automatic navigation.

Avoid shared reader changes while formal product baseline is pinned. The
simulator-only ChapterLab currently records shown during onChange of visible;
do not treat that mounted/prewarm range as proven active display.
Integration must adapt actual visible and active chapter lifecycle, including
overlay/foreground exclusion and genuine end event. Existing CitationReview
uses revision-bound extract/annotation evidence for imported paragraphs;
do not use page-index-only visits or partial paragraphs as verified originals.
A future imported adapter should supply only exact captured content of
current digest and full sentence evidence (no backfill).

Offline (Linux): 4 tests PASS, actual exact one-file patch application,
original source pins, read-only contract and independent synthetic model.
Swift compiler unavailable; Tests.swift is runnable pure Swift synthetic
regression (not executed here). On Mac/Swift:

    swiftc ChapterSuggestions.swift Tests.swift -o /tmp/chapter-suggestions-test
    /tmp/chapter-suggestions-test

Then integrate dedicated actual chapter-end UI separately and verify real
displayed range, dismissal/ignore/manual regeneration, no progress/notes
mutation, reflow, stale replacement and max five. Source-only, no native
execution, no formal product edit/push.
