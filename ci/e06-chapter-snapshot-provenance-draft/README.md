# E06 actual digest-verified chapter metadata bridge · dormant

Roadmap E06 requires chapter-end suggestions, dismiss/ignore and manual
regeneration with provenance (local extracts vs model generation).
Actual 51983551374 passed E06 pure presentation and grapheme boundary
fixtures, not application integration. The actual reviewed EPUB V2
parser emits an ephemeral optional chapter sidecar only from immutable
snapshot bytes, but the product VolumeSnapshot **discarded** that field.
VolumeText currently sees one-em row intersection, not complete source
glyph/UTF-16 coverage or a genuine chapter-end landing. Therefore it
would be false to show a chapter-end extract or add a globally dead
button pretending to deliver a feature. This candidate bridges the
real metadata prerequisite only. No new UI, model invocation, model
download, data egress, progress/note change, automatic offer or summary.

## Exact ordered source

Apply separately **after** the actual successful combined36 cue-cleared
strict compile 52008882181, activation
78e94919ff2500b96f36e271248faf99b0763621/tree6d0a2ebc1246d6cae466db487b587b5fe17bb7c0,
source map 29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f
using exact ci/combined36-purge-filelist-draft source checker/prepare.
It retains actual later D04 purge LibraryView and the reviewed final30
EPUB provenance V2 parser. The two candidate product paths are:

- PersonalShelf.swift pre
  088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059,
  post 07e4a1a14886eef10530fd3a55aa1d1faba287a242fdf038b7f57200bab4b2f8.
- New ChapterSnapshotProvenance.swift (absent pre), post
  8726f42a9b9b771f98666673e3a1638a0979a214f9efb880967deb5ad9220983.

Patch SHA 2d9fb7920f0474c911cf5b655b05f3ce8afc4ff4cb7d1210bec2be1dcdcee00d.
Exact future map 37 paths SHA
c0bf450514700006fe9cddfbcd65bfe47892ad376084c9fa8196b51a14e40d66
(canonical sorted JSON). Other 35 old postimages remain unchanged.
LibraryView remains the actual cue-cleared postimage dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc. Never modify the historical old36 checks or actual old30/36 claims.

The existing VolumeSnapshot.open checks actual SHA256 of immutable
archive bytes against CollectionPassages.Source, then parses exactly
those bytes. Bridge retains the optional parser sidecar only after
exact digest/expected digest and current import-1 source revision
agreement. It binds stable mapping version epub-chapter-provenance-v2,
exact UTF-8 internal path/manifest ID, unchanged ordered normalized
paragraph spans and source digest/revision. Invalid/duplicate or
canonically aliased identities, repeated/overlapping/empty/out-of-range
spans, unsupported/missing metadata fail closed for the entire sidecar,
not for legacy reader. Nonchapter gaps are not filled. Existing
parser normalization, paragraph indices, original digest, ReadingRecord
keys/notes, capture semantics, UI and position all unchanged.

Worker-only read-only query requires exact original source key and URL,
rechecks actual live source bytes through existing VolumeSnapshot
matchesFile (and cancellation), and returns only:
- sourceUnavailable (wrong/stale source or cancelled),
- noVerifiedChapter (missing sidecar or outside validated chapter span),
- needsVerifiedDisplay with exact chapter metadata.

There is deliberately no ready/summary/prompt case. Missing metadata
does not need a speculative reread and never identifies a chapter.
A later real reader consumer must verify live collection membership,
exact original/displayed UTF-16 ranges with full grapheme bounds,
uninterrupted unobscured active dwell, genuine adjacent forward end,
fresh source and lifecycle; then and only then can the existing local
E06 adapter generate an ephemeral original-extract surface. No
Foundation Models or consent route is introduced by this module.
A returned mapping is not proof of physical display and cannot prove
future source currency after the method returns.

## Offline and future actual compiler fixture

    python3 -I -B ci/e06-chapter-snapshot-provenance-draft/test_candidate.py . -q

4/4 actual local offline tests passed: complete exact validated 36→37
reconstruction and reversible patch, only actual snapshot body modified
with capture/UI/legacy record source unchanged, real source extractor
hashes, independent metadata policy negative test. The last policy
model is Python, not Swift or native. No local swiftc available.

Future Mac host test uses the actual prepared product snapshot and
actual CollectionPassages.Source declaration, extracted byte-exactly
with only their enclosing imports/actor. The parser, sidecar, helper,
ReadingRecord and ReadingWindow are real full product source copies, no
shadow importer or stub snapshot:

    python3 -I -B ci/e06-chapter-snapshot-provenance-draft/extract_host.py --repo <exact-prepared-checkout> --extract-only <fresh-extract-dir>
    python3 -B ci/epub-chapter-provenance-v2-draft/make_fixtures.py <fresh-epub-fixtures-dir>

Use the previously pinned/approved ZIPFoundation 02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0
host library from the existing second-batch Mac build (no new provider,
model or download introduced here). Under exact reviewed Mac SDK, use:

    xcrun --sdk macosx swiftc -sdk "$MACSDK" -O -I "$ZIPLIB" -L "$ZIPLIB" -lZIPFoundation -Xlinker -rpath -Xlinker "$ZIPLIB" "$EXTRACT"/*.swift ci/e06-chapter-snapshot-provenance-draft/ChapterSnapshotChecks.swift -o "$OUT/chapter-snapshot"
    "$OUT/chapter-snapshot" "$EPUBFIXTURES"

Separate actually runnable Swift fixture requires exact source chapter
identity/spans, wrong digest open rejection, equal-length real local
file replacement refusal/restore, wrong key/URL, true unsupported
TXT and PDF snapshot rejection, real absent/ambiguous EPUB metadata,
repeated/overlapping/invalid spans and canonical archive alias rejection,
unchanged in-memory reader record, and never a positive display case.
Only actual marker E06_CHAPTER_SNAPSHOT_PROVENANCE_HOST_OK can denote
that new host fixture passed. This fixture is currently **unexecuted**;
the source-only extractor tests do not prove it compiled. Real app
compilation, renderer and any actual chapter-end UI remain separate.
No network/model/native activation/push or formal product edit.
