#!/bin/bash
set -euo pipefail
umask 077
here="$(cd "$(dirname "$0")" && pwd -P)"
[[ "$#" == 1 ]]
candidate="$(cd "$1" && pwd -P)"
[[ "$(git -C "$candidate" rev-parse HEAD)" == 1cede001a6f0767e31b81f4980e47b206ff31c60 ]]
[[ "$(shasum -a 256 "$candidate/DuoReader/LocalInsightRequest.swift" | cut -d' ' -f1)" == 3edca6c801edd1fc136851c8bc84672f039e01864bd285bf4642b2132a114212 ]]
[[ "$(shasum -a 256 "$here/LocalInsightChecks.swift" | cut -d' ' -f1)" == b0c68cc752d6f6ca578ef3901ee845362f44bc2b9268ae3cfce345ca6f0068d7 ]]
tmp="$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/local-insight.XXXXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
swiftc -swift-version 5 -parse-as-library "$candidate/DuoReader/LocalInsightRequest.swift" "$here/LocalInsightChecks.swift" -o "$tmp/check"
"$tmp/check"
