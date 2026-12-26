#!/bin/bash
# Run on a disposable checkout AFTER applying exactly the rebased DOCX patch.
# This is native macOS parser/staging evidence, not actual iOS Files or UI.
set -euo pipefail
umask 077
test "${DEVELOPER_DIR:-}" = /Applications/Xcode_27.3.app/Contents/Developer
if [[ "${1:-}" = --combined && "$#" = 1 ]]; then
  python3 -I -B - <<'COMBINED'
import sys
sys.path.insert(0, "ci/d09")
import d09
d09.verify_combined()
COMBINED
else
  test "$#" = 0
  cat <<'END' | shasum -a 256 -c -
ada33e6a1a08018b81f2d301195f745136e7956b1a38a8522a3e6487070dd872  Config/Inbox.swift
ccc886bbd2344e6c34f1e99ab7f3831f902fad4c60b69d05cf8706e02fd833e4  DuoReader/CollectionStore.swift
b5c0eb8dcead9bd572595e24e7f2949d9426da6d5403a87cd9fffdb5b00abd0f  DuoReader/ImportedBook.swift
88de9b0e4f87fed9ceb558289cfb33c9dd864f24f5a7b01a253341c0270104ed  DuoReader/PersonalShelf.swift
END
fi
temp=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/docx-matrix.XXXXXXXX")
trap 'rm -rf -- "$temp"' EXIT
base64 -D -i ci/docx-sdk273/Harbor.b64 -o "$temp/Harbor.docx"
python3 -I -B ci/docx-matrix/build_fixtures.py "$temp/Harbor.docx" "$temp/fixtures"
echo "a5810b82cc5046e7e935db59d751ea63719617b8411a746c39f783a09f9a9790  $temp/fixtures/manifest.json" | shasum -a 256 -c -
# Same pinned ZIPFoundation revision used in the previous native preflight.
git init -q "$temp/zip"
git -C "$temp/zip" -c credential.helper= fetch -q --no-tags --depth=1 https://github.com/weichsel/ZIPFoundation.git 02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0
test "$(git -C "$temp/zip" rev-parse FETCH_HEAD)" = 02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0
git -C "$temp/zip" checkout -q --detach FETCH_HEAD
mkdir "$temp/lib"
macsdk=$(xcrun --sdk macosx --show-sdk-path)
test -d "$macsdk"
xcrun --sdk macosx swiftc -sdk "$macsdk" -O -parse-as-library -module-name ZIPFoundation -emit-library -emit-module \
    -emit-module-path "$temp/lib/ZIPFoundation.swiftmodule" "$temp/zip"/Sources/ZIPFoundation/*.swift -o "$temp/lib/libZIPFoundation.dylib"
xcrun --sdk macosx swiftc -sdk "$macsdk" -I "$temp/lib" -L "$temp/lib" -lZIPFoundation -Xlinker -rpath -Xlinker "$temp/lib" \
    DuoReader/ImportedBook.swift Config/Inbox.swift ci/docx-matrix/main.swift -o "$temp/matrix"
"$temp/matrix" "$temp/fixtures" "$temp/stage"
