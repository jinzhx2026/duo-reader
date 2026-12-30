# Strict copied Markdown source/stage/preview composition (dormant)

Exact review base fe24ffc3f6af297906955b5c68dc6634c41360f9; formal PersonalShelf ad378abb old EPUB fallback .data/TXT/PDF/DOCX picker, LibraryView73ee907b L495–510 actual ordinary callback, CollectionStore523db497 L651–827 ordinary receive/Incoming scanner and drain, BookInbox0e6f3683 whitelist, ImportedBook e757f01a. Existing routes unchanged: generic ImportedBook otherwise treats non-EPUB/PDF/DOCX as source text, not actual HTML or Markdown support. Do not expand .data fallback, background scan, Share or OS Open. D04 strict actual owner and D10 archive/no-clobber/catalog generation/release transaction still unimplemented in App. Existing carrier review 7a5b5b44e1145efe8bbcd0b18155f5b7c8e54f44 stays closed. Genuine prior TXT regression must precede any new Files entry.

Actual independently tested sources reused:
- StrictCopiedSourceRead 4b7c1c51349b8e8020d0239fe79896d91d2b3807 / PendingFixtureStore 953c8c590c119844386b3a09257f40c61e3d8d7a, actual 52715856110 15 cases and actual DOCX/EPUB combinations thereafter. Detached one edit per enum only, explicit md cap1MiB; existing epub128MiB/docx8MiB unchanged, no App/other route change. Afterimages cb25274e01e64874617838c1fe3d22faf00a5d61 and 506248be5a931d78dbf5be4478c62cb468d2986b, exact inverses.
- MarkdownPreview 848467a5df4e28a5a6284f6b75323f4582554634: direct strict UTF8/NUL/FEFF gate, source verbatim, optional basic headings; literal link/image/HTML/fences, no script execution or external fetch. Prior real Linux52168495190 and Apple FEFF52291361610.
- CombinedMarkdownReaderModeDecision 0984256949cf8165f01beeb715f5a11e0bd994d2 actual Apple52299989467; per-book preference effects returned only on explicit successful selection, no actual preference persistence.
- Actual D10ScopedArchiveSizeReview 697816aeccf55ccaedf240430d6352299a7b1ca6 prior Linux52626236186 12 cases; extract exact enum a454374b61ce336a62060429b7eff6518e8be6da before old fixture main. Explicit md cap only/default denied, no real archive authority.

## Reproduction (not yet executed)
```sh
python3 -I -B ci/d04-strict-markdown-stage-draft/prepare.py /path/to/public-git /fresh/private/out
cd /fresh/private/out
swiftc -swift-version 5 -parse-as-library StrictCopiedSourceRead.swift PendingFixtureStore.swift MarkdownPreview.swift CombinedMarkdownReaderModeDecision.swift ArchiveScopeReview.swift StrictCopiedMarkdownChecks.swift -o check
./check /fresh/private/out
```
Require D04 STRICT COPIED MARKDOWN SOURCE VERIFIED and D04 STRICT COPIED MARKDOWN SYNTHETIC OK 14, same approved pinned Swift6.4.3 Linux image read-only/no-net, no packages, private temp root. Source preparation computes exact host SHA256 of all fixed synthetic test originals and emits digest map; Swift fixture compares actual captured immutable bytes with those exact mounted donors, ties stage to same bytes and known IDs, not a production CryptoKit digest authority.

14 controls: explicit md scope/default reject and unchanged old caps; A source verbatim BOM+CRLF; B source separate; A explicit adaptive basic heading and literal links/images/script/fenced heading, correct per-book preference effect; B source preference isolated; stale/cross-book/cancel denied; malformed UTF8 retained and rejected; FEFF-only retained and rejected; source fallback for 20,000 newline adaptive bound; explicit failed adaptive throws and no effect; >1MiB actual descriptor denied before stage; direct >1MiB stage denied; HTML extension denied even valid text; duplicate request refused. Actual same-descriptor capture → existing private pending stage → parser/mode tested against one immutable pair, retainedObservation before and after each parse, every selected/staged original unchanged. No catalogue, archive, no-clobber publication, actual user preferences, native UI, system picker or iOS file provider. Prior actual Apple standalone evidence remains separate.

HTML/HTM remains unsupported in this route. No WebKit, NSAttributedString HTML, URL resource resolution or permissive .data fallback. A separately reviewed explicit plain-source and bounded non-executing XHTML subset could follow, with malformed markup/DTD/entities/external reads rejected; no HTML parser or UI claim here. Preserve TXT/EPUB/PDF/DOCX and existing shared routes, no automatic relabel, per-book adaptive remains explicit.
