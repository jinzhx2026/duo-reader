#!/bin/bash
set -euo pipefail
build=$(mktemp -d)
swiftc DuoReader/ReaderLayout.swift DuoReader/ReadingWindow.swift DuoReader/ReadingRecord.swift ci/ReadingWindowTests.swift -o "$build/reader-tests"
"$build/reader-tests"
