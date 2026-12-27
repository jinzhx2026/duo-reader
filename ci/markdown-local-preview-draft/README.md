# Markdown .md local Files slice, isolated source proposal
Formal 1cede001 is untouched. Only .md is proposed, not .markdown, RTF,
HTML or CommonMark compatibility. Strict UTF-8 roundtrip and NUL check,
1 MiB file limit, adaptive 20k-line cap. Default is original source
text, byte-preserving storage and CRLF/BOM kept in source API. Adaptive
is explicit and only styles basic ATX headings outside literal fence
blocks. All markup, images, links and HTML/script stay plain literal,
not clickable, fetched, executed or rendered by the parser. Initial
adaptive view should be marked a limited preview, not full Markdown.
File type fallback or a successful decoder is not a product Files pass.

Proposed minimal integration (all together, not applied):
1. ShelfDocumentPicker appends only resolved UTType(filenameExtension:
   "md"), not a broad .data, and preserves existing acceptance. Actual
   Files UTType availability must be observed. Local stage .md only on
   the app's copyLocal call via an explicit allowMarkdown parameter
   default false in shared BookInbox. No Share/plist/OS Open changes;
   explicitly fail this novel extension on their paths. Constrain size,
   symlink/security scope and verify copied bytes with existing bounds.
2. CollectionStore allow .md only in app-owned local Incoming (not a
   new BookInbox/Share type). For exact staged bytes, check .md once
   with the source-mode policy and use the same bytes for SHA/no duplicate
   admission. Keep digest-named .md archive; validate copied destination
   against original digest, never write reformatted text back. Preserve
   existing EPUB/TXT/PDF/DOCX staging, index and receipts unchanged.
3. Add explicit .md reader route in ShelfView before generic VolumeText
   (which currently chops/filters text and lacks an original-source
   view). Read same byte-checked owned archive and render Text(verbatim:)
   for both modes, using font styling only. Do not use inferred SwiftUI
   Markdown, attributed strings, URL handling or clickable links. Default
   to original source on each read initially; add per-original hashed mode
   later only if required and separately tested. No native preview or
   original publisher typography claim. Single-run native fixture must
   verify real Files single selection/unique catalog, exact bytes,
   toggling adaptive and original incl. inert malicious syntax, target
   text/markup and unmodified original, owned cleanup and recorded result.

`python3 -B test_contract.py /exact/public/checkout -v` runs five Linux
source-audit and independent Python contract tests with synthetic bytes.
Not Swift compilation/parity, App integration, system Files or UI.
No app, workflow, real document, network, or public edit was performed.

Native-independent executable contract source (uncompiled in this local
scratch; requires already-installed Swift toolchain and Foundation):
`swiftc -swift-version 5 MarkdownPreview.swift main.swift -o /tmp/md-contract && /tmp/md-contract`.
This additionally checks actual Swift UTF-8 code paths including preservation
of encoded BOM/CRLF/combining characters and literal replacement glyph,
malformed/overlong/surrogate/truncated encodings, unsafe-looking literal
payload and exact immutability in a uniquely owned synthetic directory.
No XCTest framework, libraries/packages/ZIP, networking or app import.
