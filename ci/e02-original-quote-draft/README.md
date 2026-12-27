# E02 curated annotation original quote mismatch · isolated source candidate

Source-proven on exact prepared actual combined36 (actual third compile
52008882181). ContinuousText.annotationTarget returns the entire selected
original paragraph; actual source LibraryText.harbor page0 second paragraph
contains two sentences. KnowledgeMap.sentences splits those sentences, and
its previous Passage.original only accepts a saved quote if it is exactly
one split line, otherwise returning the unrelated first sentence of the first
paragraph. The real StarAtlas notes list uses hit.original for both displayed
text and its source action. This is a concrete source mismatch, not a new
native observation.

Narrow change only KnowledgeMap.swift, independent ordered actual36→37 map
fe7e29e92efea8f793deec685c36e249b142046b79abb6ac908558174dc092f9.
For a curated source note, use its exact original quote only if the actual
unmodified full source page contains its identical UTF-8 bytes from Character
boundary to Character boundary. Invalid/foreign legacy quote retains old
source fallback, never accepted as original. No imported graph-row expansion,
revision rules, ranking, line splitter, progress, storage, callbacks, gesture,
network, or actual source mutation. No multi-note or precise selection-range
migration; one per-page note remains existing boundary. E05 caption candidate
touches KnowledgeMap independently: do not combine by applying both patches
blindly; re-review ordered overlay if ever requested.

Offline Python actual-source replay and projection tests:
    python3 -B ci/e02-original-quote-draft/test_source.py "$PWD" -q

A distinct pure Swift fixture exercises actual ContinuousText and curated
source, exact saved quote/reload, invalid wrong-page and canonically equivalent
quote, grapheme boundary, imported legacy behavior; future actual host only.
No genuine Swift locally, native UI or formal merge/activation.
