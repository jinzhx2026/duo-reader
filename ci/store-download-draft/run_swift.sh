#!/bin/bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
root=${1:?formal repo root required}
command -v swiftc >/dev/null || { printf '%s\n' 'Swift compiler unavailable; pure Swift checks not run.' >&2; exit 77; }
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
git -C "$root" archive 32783c9084f9c797e7d42e445ce0e027c87b1001 | tar -x -C "$temp"
(cd "$temp"; for p in ci/group-draft-d05/group-draft.patch ci/source-policy-route-draft/route.patch ci/archive-transaction-draft/archive-transaction.patch ci/archive-transaction-followup-draft/archive-recovery-followup.patch "$here/download-lifecycle.patch"; do git apply --check --whitespace=error "$p"; git apply --whitespace=error "$p"; done)
{ printf 'import Foundation\n'; sed '/^@MainActor/,$d' "$temp/DuoReader/SourcePolicy.swift" | sed '/^import /d'; } > "$temp/Rules.swift"
swiftc "$temp/Rules.swift" "$here/DownloadLifecycleChecks.swift" -o "$temp/check"
"$temp/check"
