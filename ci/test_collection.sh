#!/bin/bash
set -euo pipefail
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
# Compile the app's pure rules, without the location delegate or the SwiftUI screens.
sed '/^@MainActor/,$d' DuoReader/SourcePolicy.swift > "$build/Rules.swift"
sed '/^@MainActor/,$d' DuoReader/CollectionStore.swift > "$build/Index.swift"
sed -n '/^struct HallRack/,$p' DuoReader/CollectionStore.swift >> "$build/Index.swift"
echo 'import SwiftUI' > "$build/Book.swift"
sed -n '/^struct Book: Identifiable/,/^#if targetEnvironment/{ /^#if/!p; }' DuoReader/DuoReaderApp.swift >> "$build/Book.swift"
swiftc "$build"/{Rules,Index,Book}.swift DuoReader/{LibraryTexts,LibraryCatalog}.swift ci/CollectionChecks.swift -o "$build/check"
"$build/check" > "$build/sources"
if [[ -n "${1:-}" ]]; then
    cp "$build/sources" "$1"
else
    python3 ci/check_sources.py < "$build/sources"
fi
