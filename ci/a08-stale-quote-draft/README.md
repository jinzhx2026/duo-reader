# A08 stale curated original note guard (source-only successor)

Exact prior direct A08 source freeze 078d29d84bf12ff9511c70002a9b97445f40bdc9
tree 5b63ef15bb3cc5f2c0db96dd075bf59ef0534551. Exact actual compiled
candidate ReaderScreen post edb3a5fad3830855c2f16d9b8d5de132fba20ad0ea471f30ffdf8a81c0b38aa3
(actual combined39 app compile; no A08 UI proof), prior A08 map
5e8a28e2ea276d957037b4e2c61ef69d8244ad1ebec73884172f46c8cf9613e2.
ReadingNote prior bc8a7fe3... unchanged from formal. Dormant exact A08
direct note/Atlas UI candidate remains separate, its exact old receipt
and source not relabeled. New independent 37 product candidate map
6f8647cf4ad379b1f4bc4baecfbe1a7f763b82f8259e30781fc0c4e644aa990a.

Concrete source-only defect: a curated stored annotation may carry a
legacy wrong-page or byte-different quote; actual ReadingRecord.load
filters annotation indices but does not verify the quote. The existing
E02 exact-original candidate already tests a wrong-page stored note and
guards KnowledgeMap display. ReaderScreen.editor bypasses that guard by
preferring passage.annotation.quote over the independently verified
original. Actual Harbor page1 (zero-based0) does not contain the exact
page2 original “雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。”
The admitted record would show it under page1 in the editor. This is an
actual-source deterministic legacy-state projection, not an observed
user stale record or real UI reproduction. No claim that the historic
sample-text revision generated stale notes (it predates stored notes).

Narrow two-path patch only: ReaderScreen validates actual full source
UTF8 and original Character boundaries, filters original sentence menu,
takes existing note text/priority from authoritative current record.
Valid selected and saved exact paragraphs, including multi-sentence
originals, remain valid. Wrong-page/different bytes cannot be represented
as a current-page original. Existing unresolved stored old bytes are
retained, NEVER silently replaced with a fallback quote. ReadingNote
adds one default-false state for this fixed/curated caller only: clearly
shows an unavailable-original message instead of stale quote; existing
user words/priority editable; explicit selection of verified current
page menu line enables displaying that literal original. Saving user
words without selecting retains old quote, existing subject/evidenceTerms
and provenance via unchanged ReadingRecord.annotate. Explicit selection
updates note quote via existing semantics. Cancel never writes; delete
remains explicit existing operation. No automatic source migration,
new storage, imported/K2, graph/ranking, controls/anchor, normal note
save behavior, historical fixture or formal product changes. Other
ReadingNote callers default false; E02 graph fix remains independently
required for graph display. Shared ReadingNote E04 and ReaderScreen A03
ordered source contexts must be re-reconciled separately; do not apply
this exact A08-post patch blindly over formal A03 five-path candidate.

Local:
    umask 077
    env -u PYTHONPATH python3 -B ci/a08-stale-quote-draft/test_source.py "$PWD" "$(git rev-parse HEAD)" -q
The checker reconstructs exact actual36 and A08 in a disposable
detached clone, then applies/reverses only the two exact source files
outside formal checkout; source projection and new pure fixture are
not actual Swift/UI. Future pure host compiles exact extracted
CuratedNoteQuote (check.extract), actual ReadingRecord, LibraryTexts,
ReadingWindow and ReaderLayout (TurnPickup dependency), and sole
StaleCuratedNoteTests.swift with macOS Swift. Fixture uses only a new
isolated synthetic UserDefaults suite and actual storage save/load;
valid original, foreign quote, interrupted/no save, text-only save,
explicit reselect, exact byte and combining-boundary negatives.
No Swift toolchain here, no actual fixture/visual/native run or push.
