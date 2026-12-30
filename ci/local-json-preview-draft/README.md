# Local JSON literal / explicit adaptive preview — dormant

Only proposed explicit .json, not generic .data, Files, Share, catalog, or automatic extension admission. This package has no app wiring. Original Data stays untouched; literal UTF-8 source (including BOM and CRLF) is default. Requested adaptive preview is a conservative typed lexeme stream with punctuation and depth, retaining every raw number/string/key token, not an object reconstruction, export, value evaluation or JSON roundtrip. Use inert verbatim text if a future UI is explicitly authorized. Keys alone are decoded by Foundation JSONDecoder to detect repeated decoded names, including Swift canonical-equivalence collisions; any duplicate is adaptive-refused. JSON grammar is strict, one root value, escaped UTF-16 surrogate pairs validated, no comments, NaN/Infinity/trailing commas or extra roots. Malformed or bounded adaptive failure preserves valid literal source. Invalid UTF-8/raw NUL/FEFF-only/empty/over 1 MiB source rejected. Max nesting24, rows20000, token64KiB. No IO within preview, dependencies, script/network, spreadsheet, native reader or persistence claim.

## Reproduce on trusted isolated Swift 6.4.3 Linux

Use fresh private output outside exact product checkout. Preparation checks fixed prior product source context plus exact two source unit blobs, generates only two fixed synthetic originals (147 and 92 bytes, immutable Git blob digests in prepare.py) and their SHA256 receipts. Mount fixture input read-only, no network during compile/test.

```
python3 ci/local-json-preview-draft/prepare.py "$checkout" "$new_private_output"
cd "$new_private_output"
sha256sum -c sha256sums
swiftc -swift-version 5 LocalJSONPreview.swift LocalJSONPreviewChecks.swift -o /tmp/local-json-preview-check
/tmp/local-json-preview-check a.json b.json
sha256sum -c sha256sums
```

Expected marker exactly `LOCAL JSON LITERAL OPT-IN CHECKS OK 69`. Includes actual immutable sample bytes, huge numbers and exponent lexemes, nested distinct keys, literal URL/formula/script and escapes, repeated decoded key/canonical-equivalent and malformed negatives, source and resource bounds, 24-depth proper boundary, adaptive fallback, SHA pre/post. This checks synthetic host parser only; no Apple, App, original visual layout, actual Files or recorded acceptance. Requires separate approved staged-copy/transaction, actual new-build Files and per-book preference tests before user-facing integration.
