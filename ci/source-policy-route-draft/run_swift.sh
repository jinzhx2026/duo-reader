#!/bin/bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
root=${1:-$(git rev-parse --show-toplevel)}
command -v swiftc >/dev/null || { printf '%s\n' 'Swift compiler unavailable; pure Swift checks not run.' >&2; exit 77; }
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
mkdir "$temp/DuoReader"
git -C "$root" show HEAD:DuoReader/SourcePolicy.swift > "$temp/DuoReader/SourcePolicy.swift"
(cd "$temp"; git apply --check --whitespace=error "$here/route.patch"; git apply --whitespace=error "$here/route.patch")
{ printf 'import Foundation\n'; sed '/^@MainActor/,$d' "$temp/DuoReader/SourcePolicy.swift" | sed '/^import /d'; } > "$temp/Rules.swift"
swiftc "$temp/Rules.swift" "$here/RegionPolicyChecks.swift" -o "$temp/check"
"$temp/check"
