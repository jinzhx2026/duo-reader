#!/bin/bash
# Run on an isolated checkout AFTER the exact share route draft patch is applied.
set -euo pipefail
umask 077
test "$#" = 0
test "${DEVELOPER_DIR:-}" = /Applications/Xcode_27.3.app/Contents/Developer
tmp=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/share-route.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
xcrun --sdk macosx swiftc -sdk "$(xcrun --sdk macosx --show-sdk-path)" Config/Inbox.swift ci/share-route-draft/main.swift -o "$tmp/check"
"$tmp/check" "$tmp/input"
