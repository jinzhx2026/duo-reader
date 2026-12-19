#!/bin/bash
# Use the same parser and pinned ZIPFoundation version as the app, in a throwaway folder.
set -euo pipefail
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
bash ci/test_collection.sh "$build/catalog"
mkdir -p "$build/Sources/Probe"
cp DuoReader/ImportedBook.swift "$build/Sources/Probe/"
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
        print("PARSED", name, book.paragraphs.count, "paragraphs", book.language ?? "?")
    } catch { print("REJECTED",name,error); exit(1) }
}
CODE
cd "$build"
swift build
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
