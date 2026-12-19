#!/bin/bash
# Use the same parser and pinned ZIPFoundation version as the app, in a throwaway folder.
set -euo pipefail
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
bash ci/test_collection.sh "$build/catalog"
mkdir -p "$build/Sources/Probe"
cp DuoReader/ImportedBook.swift "$build/Sources/Probe/"
mkdir -p "$build/DuoReader"
cp ci/import_fixture.py "$build/"
cat > "$build/Package.swift" <<'SPEC'
// swift-tools-version: 5.10
import PackageDescription
let package = Package(name: "Probe", platforms: [.macOS(.v14)],
    dependencies: [.package(url: "https://github.com/weichsel/ZIPFoundation.git", exact: "0.9.19")],
    targets: [.executableTarget(name: "Probe", dependencies: ["ZIPFoundation"])])
SPEC
cat > "$build/Sources/Probe/main.swift" <<'CODE'
import Foundation
for name in CommandLine.arguments.dropFirst() {
    do {
        let book = try ImportedBook.open(URL(fileURLWithPath: name))
        let data = ImportedBook.coverJPEG(at: URL(fileURLWithPath: name))
        if name.hasPrefix("with-") { precondition(data?.starts(with: [255,216]) == true) }
        if name.hasPrefix("without-") { precondition(data == nil) }
        print("PARSED", name, book.paragraphs.count, "paragraphs", book.language ?? "?", "art bytes", data?.count ?? 0)
    } catch { print("REJECTED",name,error); exit(1) }
}
CODE
cd "$build"
swift build
python3 import_fixture.py
python3 - <<'PY'
from zipfile import ZipFile
with ZipFile("DuoReader/ImportProof.epub") as z:
    files = {n:z.read(n) for n in z.namelist()}
for case in ("with-modern", "with-legacy", "without-missing", "without-broken", "without-remote"):
    clone = files.copy()
    opf = clone["OPS/book.opf"]
    if case == "with-legacy":
        opf = opf.replace(b'properties="cover-image"', b'').replace(b'</metadata>', b'<meta name="cover" content="art"/></metadata>')
    if case == "without-missing": del clone["OPS/art/front board.png"]
    if case == "without-broken": clone["OPS/art/front board.png"] = b"not a png"
    if case == "without-remote": opf = opf.replace(b'art/front%20board.png', b'https://example.invalid/front.png')
    clone["OPS/book.opf"] = opf
    with ZipFile(case + ".epub", "w") as out:
        for k,v in clone.items(): out.writestr(k,v)
PY
.build/debug/Probe with-*.epub without-*.epub
failed=0
n=0
while IFS= read -r url; do
    n=$((n+1))
    case "$url" in
        https://ws-export.wmcloud.org/*|https://eloquentjavascript.net/*|https://do1.dr-chuck.com/*|https://github.com/progit/progit2-zh/releases/download/*) ;;
        *) echo "Unknown catalog host"; exit 1 ;;
    esac
    echo "Checking $n $url"
    if curl --retry 1 --max-time 54 --connect-timeout 12 -fsSL --proto '=https' --proto-redir '=https' --max-filesize 134217728 "$url" -o "$n.epub"; then
        .build/debug/Probe "$n.epub" || failed=1
    else
        echo "UNAVAILABLE $n"
        failed=1
    fi
done < catalog
[[ "$n" -gt 0 && "$failed" == 0 ]]
