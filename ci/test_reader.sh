#!/bin/bash
set -euo pipefail
build=$(mktemp -d)
swiftc DuoReader/ReadingWindow.swift ci/ReadingWindowTests.swift -o "$build/reader-tests"
"$build/reader-tests"
