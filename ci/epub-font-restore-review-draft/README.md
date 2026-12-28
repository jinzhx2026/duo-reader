# Inert EPUB font test review: 24 → 22 → 24
Source-only delta for the generated XCTest from exact public commit
78a6ccbae8c179f2a81f6007bc0425d86cc4dda3. Do not apply in the product checkout.
No new activation, app code, dependency, receipt, or native acceptance.

In an isolated checkout of that commit, set PATCH to the absolute path of the
included diff and run:
```sh
python3 -B ci/epub-font-anchor-native-draft/test_source.py "$PWD" -q
out=$(mktemp -d)
python3 -B ci/epub-font-anchor-native-draft/check.py --repo "$PWD" --out "$out/generated"
cd "$out/generated"
sha256sum DuoReaderUITests/EPUBFontAnchorTests.swift
git apply --check "$PATCH"
git apply "$PATCH"
sha256sum DuoReaderUITests/EPUBFontAnchorTests.swift
git apply -R "$PATCH"
sha256sum DuoReaderUITests/EPUBFontAnchorTests.swift
```
Expected preimage and exact reverse: 6d07aa87881a92f081f650f7b34271292f4604ec237dc48df3d8b66a689258d8.
Expected postimage: 9e4e915d0d11e4731f3e276e345be4f53cc2a8cee5e64244b415b346f91d2d1e.

Only the generated test changes: the real plus control is desk-font (label
放大字号), not desk-larger; check visible, enabled, exactly 22, tap once and
check exactly 24. Dismiss settings, verify the original AX paragraph immediately
and after the three-second hold, and do not scroll after the original baseline.
Same AX paragraph does not prove the same sentence. The authorized original
clip must show the same complete first-readable sentence at all three stages;
repeat independently for the other sentence within the long paragraph.
No Swift compile, Files import or simulator run was performed here.
