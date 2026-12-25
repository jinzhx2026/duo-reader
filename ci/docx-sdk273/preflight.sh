#!/bin/bash
set +x
set -Eeuo pipefail
umask 077
exec 3>&1
exec >/dev/null 2>&1
phase=INPUTS
trap 'printf "%s FAIL\n" "$phase" >&3' ERR
test -z "${RUNNER_DEBUG:-}"
tmp=$(mktemp -d "$RUNNER_TEMP/docx-sdk.XXXXXXXX")
trap 'cd /; rm -rf -- "$tmp"' EXIT
cd "$tmp"
export GIT_TERMINAL_PROMPT=0
git init -q repo
cd repo
git -c credential.helper= fetch -q --no-tags --depth=12 https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA"
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
parent=95449b7234af21162fc98cc805dea1c7e9ea60e4
base=0b7bc3c796b09d9c8ba4d0db48192e56ad5e8d05
test "$(git show -s --format=%P HEAD)" = "$parent"
phase=PINNED_HISTORY
git cat-file -e "$base^{commit}"
git merge-base --is-ancestor "$base" "$parent"
printf 'PINNED_HISTORY OK\n' >&3
phase=INPUTS
{ echo .github/workflows/duo-docx-sdk273.yml; printf '%s\n' HANDOFF_TAKEOVER_273.md docs/testing/DUO_273_TEST_RUNBOOK.md ci/docx-sdk273/preflight.sh; } | LC_ALL=C sort > ../allow
git diff --name-only "$parent" HEAD | LC_ALL=C sort | cmp - ../allow
git diff --name-only --diff-filter=AM "$parent" HEAD | LC_ALL=C sort | cmp - ../allow
test -z "$(find ci/docx-sdk273 -type l -print)"
cp -R ci/docx-sdk273 ../inputs
git checkout -q --detach "$base"
test "$(git rev-parse HEAD)" = "$base"
echo 'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4  ci/compile_inner_ticks.py' | shasum -a 256 -c -
printf 'INPUTS OK\n' >&3
phase=PATCH
echo '68886821335fe174836334b12928bae447abee964837f2d3c3a97b3ad3d20c48  ../inputs/DOCX.patch' | shasum -a 256 -c -
git apply --check --whitespace=error ../inputs/DOCX.patch
git apply --whitespace=error ../inputs/DOCX.patch
printf 'PATCH OK\n' >&3
export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
helper() {
    python3 -I -B - "$@" 3>&- <<'PY'
import sys
sys.path.insert(0, "ci")
import compile_inner_ticks as c
for name in sys.argv[1:]:
    getattr(c, name)()
PY
}
phase=XCODE_SDK
helper xcode
printf 'XCODE_SDK OK\n' >&3
phase=IOS_SWIFT_BASE
sdk=$(xcrun --sdk iphonesimulator --show-sdk-path)
test -d "$sdk"
probe() {
    xcrun --sdk iphonesimulator swiftc -sdk "$sdk" -target arm64-apple-ios27.3-simulator -typecheck "$1"
}
printf 'import Foundation\nlet value = Data()\n' > ../swift-baseline.swift
probe ../swift-baseline.swift
printf 'IOS_SWIFT_BASE OK\n' >&3
phase=IOS_ZLIB_IMPORT
printf 'import zlib\n' > ../zlib-import.swift
probe ../zlib-import.swift
printf 'IOS_ZLIB_IMPORT OK\n' >&3
phase=IOS_ZLIB_SYMBOLS
checks_ok=1
check_symbol() {
    local tag="$1" code="$2"
    printf 'import zlib\n%s\n' "$code" > ../zlib.swift
    if probe ../zlib.swift; then
        printf '%s OK\n' "$tag" >&3
    else
        printf '%s FAIL\n' "$tag" >&3
        checks_ok=0
    fi
}
check_symbol IOS_ZLIB_STREAM 'func p() { let _ = z_stream() }'
check_symbol IOS_ZLIB_VERSION 'func p() { let _ = zlibVersion() }'
check_symbol IOS_ZLIB_INFLATE 'func p() { var s = z_stream(); let _ = inflate(&s, Z_FINISH) }'
check_symbol IOS_ZLIB_CRC 'func p() { let _ = crc32(0, nil, 0) }'
if [[ "$checks_ok" == 1 ]]; then
    printf 'IOS_ZLIB_SYMBOLS OK\n' >&3
else
    printf 'IOS_ZLIB_SYMBOLS FAIL\n' >&3
fi
# Attempt the real iOS target even if a separate ad hoc Swift probe fails.
phase=METAL
helper metal
printf 'METAL OK\n' >&3
phase=GEN_PROJECT
helper generator_fetch generator_install generate
printf 'GEN_PROJECT OK\n' >&3
phase=IOS_BUILD
if helper build > ../ios-build.log 2>&1; then
    printf 'IOS_BUILD OK\n' >&3
else
    python3 -I -B - <<'CLASS' >&3
from pathlib import Path
p=Path('../ios-build.log')
with p.open('rb') as f:
    b=f.read(2**22).decode('utf-8','replace')
lines=[l for l in b.splitlines() if 'error:' in l.lower()]
near=[l for l in lines if 'ImportedBook.swift:' in l]
if any(any(x in l for x in ('z_stream','zlibVersion','inflate','crc32','Z_FINISH','Z_OK','Z_STREAM_END')) for l in near):
    print('IOS_BUILD_ZLIB_SYMBOLS')
elif any('no such module' in l.lower() for l in lines):
    print('IOS_BUILD_MODULE')
elif any('Undefined symbols' in l for l in lines):
    print('IOS_BUILD_LINK')
elif near:
    print('IOS_BUILD_IMPORTED_BOOK')
else:
    print('IOS_BUILD_OTHER')
CLASS
    printf 'IOS_BUILD FAIL\n' >&3
    exit 1
fi
phase=HOST_DEP
git init -q ../zip
git -C ../zip -c credential.helper= fetch -q --no-tags --depth=1 https://github.com/weichsel/ZIPFoundation.git 02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0
test "$(git -C ../zip rev-parse FETCH_HEAD)" = 02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0
git -C ../zip checkout -q --detach FETCH_HEAD
mkdir ../lib ../samples
macsdk=$(xcrun --sdk macosx --show-sdk-path)
test -d "$macsdk"
xcrun --sdk macosx swiftc -sdk "$macsdk" -O -parse-as-library -module-name ZIPFoundation -emit-library -emit-module \
    -emit-module-path ../lib/ZIPFoundation.swiftmodule ../zip/Sources/ZIPFoundation/*.swift -o ../lib/libZIPFoundation.dylib
printf 'HOST_DEP OK\n' >&3
phase=HOST_DOCX_BUILD
xcrun --sdk macosx swiftc -sdk "$macsdk" -I ../lib -L ../lib -lZIPFoundation -Xlinker -rpath -Xlinker "$tmp/lib" \
    DuoReader/ImportedBook.swift Config/Inbox.swift ../inputs/main.swift -o ../docx-probe
printf 'HOST_DOCX_BUILD OK\n' >&3
phase=HOST_DOCX_PARSE
base64 -D -i ../inputs/Harbor.b64 -o ../samples/Harbor.docx
python3 -I -B - 3>&- <<'NEG'
from pathlib import Path
data=bytearray(Path('../samples/Harbor.docx').read_bytes())
assert len(data)==34090 and data[6]==data[33229]==0
data[6]=data[33229]=1
Path('../samples/Reject.docx').write_bytes(data)
NEG
echo '8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2  ../samples/Harbor.docx' | shasum -a 256 -c -
echo 'f442ad0c6b122785755e1f5ae3463191c736dbe6da4df93d1da03f85ee83ce9f  ../samples/Reject.docx' | shasum -a 256 -c -
../docx-probe ../samples
printf 'HOST_DOCX_PARSE OK\n' >&3
phase=IOS_OUTPUTS
products=../derived/Build/Products
app="$products/Debug-iphonesimulator/DuoReader.app"
test -s "$app/DuoReader"
test -s "$app/PlugIns/BookShare.appex/BookShare"
test -n "$(find "$products" -path '*/DuoReaderUITests.xctest/DuoReaderUITests' -type f -size +0c -print -quit)"
test -n "$(find "$products" -maxdepth 1 -name '*.xctestrun' -type f -size +0c -print -quit)"
python3 -I -B - 3>&- <<'PY'
from pathlib import Path
root=Path('../derived/Build/Intermediates.noindex')
lists=list(root.rglob('DuoReader.build/Objects-normal/arm64/*.SwiftFileList'))
files=['Config/Inbox.swift','DuoReader/ImportedBook.swift','DuoReader/CollectionStore.swift','DuoReader/PersonalShelf.swift']
assert any(all(str(Path(s).resolve()) in f.read_text() for s in files) for f in lists)
PY
printf 'IOS_OUTPUTS OK\n' >&3
