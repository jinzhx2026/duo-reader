# Dormant actual Word core embedding-case fixture

Uses exact previously successful Linux source shape/WordPackage+WordFlow core from run 52242829656 (source e757f01a…, prior workflow 59aad800), plus current reviewed explicit strict recipe 4a7e82c4… (candidate full source 00ad2bf3…). Generates the exact historical long synthetic donor (837195 bytes SHA256 19298706a99364aadbf2e10d048d9b1e1f50d433162f6dd41b38b04c7b06d486) using pinned builder, a deterministic otherwise identical stored-entry ZIP with one added non-bin uppercase embedding path, and two source files. All original ZIP part bytes, valid CRC, deterministic alias and source/patch inverse checked by preparer. No actual user content, no full ImportedBook/ZIPFoundation or App. No production strict caller.

Run on authorized Linux Swift with existing system zlib header/library (no downloads or installs):

```sh
python3 -B ci/docx-embedding-word-core-draft/prepare.py /path/to/public-checkout /fresh/private/scratch
cd /fresh/private/scratch
test -r /usr/include/zlib.h
swiftc -swift-version 5 -I . stock.swift -o stock-check
swiftc -swift-version 5 -I . -D CANDIDATE candidate.swift -o candidate-check
./stock-check original.docx alias.docx expected.json
./candidate-check original.docx alias.docx expected.json
```

Require preparation marker DOCX WORD EMBEDDING SOURCE AND SYNTHETIC ZIP VERIFIED, then both exact terminal markers from fixture. Stock and default candidate both accept the alias with the same exact 29 UTF8 rows and two headings; candidate strict accepts original and rejects alias as invalid. Both source byte files unchanged. Guard placement before inflate is a source fact, not runtime per-entry tracing. No Apple, Files, catalog, optical or native restoration claim. This source-only commit has not executed Swift.
