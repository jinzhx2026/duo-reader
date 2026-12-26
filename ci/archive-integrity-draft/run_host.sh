#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 0
test "${DEVELOPER_DIR:-}" = /Applications/Xcode_27.3.app/Contents/Developer
temp=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/archive-draft.XXXXXXXX")
trap 'rm -rf -- "$temp"' EXIT
xcrun --sdk macosx swiftc -sdk "$(xcrun --sdk macosx --show-sdk-path)" \
    ci/archive-integrity-draft/ArchiveFileCheck.swift ci/archive-integrity-draft/main.swift -o "$temp/test"
"$temp/test" "$temp/input"
