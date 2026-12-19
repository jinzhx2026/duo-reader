#!/bin/bash
# Use the same parser and pinned ZIPFoundation version as the app, in a throwaway folder.
set -euo pipefail
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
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
    } catch { print("REJECTED",name,error) }
}
CODE
cd "$build"
swift build
function probe_book() {
    if curl --max-time 75 --connect-timeout 15 -fsSL --proto '=https' --proto-redir '=https' --max-filesize 134217728 "$2" -o "$1.epub"; then
        .build/debug/Probe "$1.epub"
    else
        echo "UNAVAILABLE $1"
    fi
}
probe_book py4e https://do1.dr-chuck.com/pythonlearn/EN_us/pythonlearn.epub
probe_book eloquent https://eloquentjavascript.net/Eloquent_JavaScript.epub
probe_book wiki 'https://ws-export.wmcloud.org/?format=epub&lang=zh&page=%E6%A1%83%E8%8A%B1%E6%BA%90%E8%A8%98'
probe_book austen 'https://standardebooks.org/ebooks/jane-austen/pride-and-prejudice/downloads/jane-austen_pride-and-prejudice.epub'
if curl -fsS --max-time 20 https://api.github.com/repos/progit/progit2-zh/releases/latest -o release.json; then
    url=$(python3 -c 'import json; print(next((a["browser_download_url"] for a in json.load(open("release.json"))["assets"] if a["name"].endswith(".epub")), ""))')
    if [[ "$url" == https://github.com/progit/progit2-zh/releases/download/* ]]; then
        echo "Published by Pro Git: $url"
        probe_book progit "$url"
    fi
fi
