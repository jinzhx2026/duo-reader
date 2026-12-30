# Dormant stock DOCX parser + source anchor joint witness

This test-only source joins the complete current ImportedBook.swift (identical to
the historical formal parser) and existing SentenceAnchor.swift with the two
previous public synthetic DOCX builders, without editing either parser or fixture.
On a trusted isolated Swift Linux host, compile the actual stock parser with exact
official ZIPFoundation 0.9.19 (existing audited Linux cookie compatibility needed),
system zlib, FoundationXML, and this client. Use the existing independent EPUB
parser CI dependency provenance, not a fake ZIP module or truncated Word core.

Preparatory source references: 646f68dabcd2cfb094f78b52468d680e7b3e5a2c,
1cede001a6f0767e31b81f4980e47b206ff31c60,
4aa692301e70d4169c569963324a4852dd2e34fd. Run in a fresh isolated source tree:
`python3 -I -B prepare.py SOURCE_REPO FRESH_OUT`. The preparer verifies all
source blobs, deterministic two distinct archives; the native target donor
HarborAnchorSentence.docx remains 19298706a99364aadbf2e10d048d9b1e1f50d433162f6dd41b38b04c7b06d486
and two unique actual sentences in its zero-based source row 10. The prior
long-control fixture separately preserves its exact A/B row10 spans and newline,
including combining sequence and emoji. No new Word XML editing is introduced.

Revision framing is count + for each ordered row UTF-8 byte length + exact bytes,
all integers unsigned big-endian 64-bit. The Python recipe independently computes
SHA-256 of the expected framed byte sequence from the pinned builders; CI must
verify archive and frame hashes against contract both before and after execution.
The Swift client independently reconstructs and compares both actual parser routes
(open file/openSnapshot) against the exact full framed bytes, then exercises
the actual dormant gate with that bound source identity. Expected 34 controls.
Source range is supplied by the known synthetic fixture, NOT obtained from actual
rendering. An absent renderer map returns paragraph fallback; this cannot prove
a first-readable line, native/physical layout, saved App state, or a real user
record. Exact A/B same-row swap, cross-book and cross-revision, grapheme interiors,
citation priority, nil/endpoint, original unchanged are checked separately.

Native remains distinct: previous 52120284895 failed target-first absence;
use ci/docx-distinct-native-review-draft with both separately bound real Files
imports, exact original long donor, no post-open scroll, one 60s deadline,
first readable complete sentence independently confirmed from each original
untouched targeted clip before close and after reopen. AX row labels or source
identity alone are insufficient. Current PersonalShelf stores paragraph index
and uses one Text per paragraph; motivating future real source-to-layout mapping.
No App or workflow modifications and no native claim.
