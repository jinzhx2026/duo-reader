#!/usr/bin/env bash
# Future actual public Linux host only; no install/network, no app/simulator.
set -euo pipefail
umask 077
test "$#" = 3
repo="$(cd "$1" && pwd -P)"
ref="$2"
root="$(cd "$3" && pwd -P)"
here="$(cd "$(dirname "$0")" && pwd -P)"
[[ "$ref" =~ ^[a-f0-9]{40}$ ]]
test "$(git -C "$repo" rev-parse HEAD)" = "$ref"
test -z "$(find "$root" -mindepth 1 -maxdepth 1 -print -quit)"
case "$root/" in "$repo/"*) exit 2;; esac
case "$repo/" in "$root/"*) exit 2;; esac
test "$(uname -s):$(uname -m)" = Linux:x86_64
source /etc/os-release
test "$ID:$VERSION_ID" = ubuntu:24.04
swift="$(command -v swiftc)"
test -x "$swift"
tool="$(timeout 20 "$swift" --version)"
grep -Eq '^Swift version 6[.]4[.]3([[:space:]]|$)' <<< "$tool"
grep -Fxq 'Target: x86_64-unknown-linux-gnu' <<< "$tool"
pkg-config --exists sqlite3
python3 -B "$here/prepare.py" --repo "$repo" --ref "$ref" --out "$root/source" > "$root/source.json"
check_inputs() {
  local v="$1" expected="$2"
  printf '%s  %s\n' "$expected" "$root/source/$v/PassageIndex.swift" \
    '6230e13ffceddf1188693fa128eaaca6c5960b700b04d37272cdb29c54eaf585' "$root/source/$v/PositionDomainCheck.swift" \
    '6822c400e32b349385458fd701eeb88b1fd95a0e46a46439ac7aea9ea8efaa7f' "$root/source/SQLite3/module.modulemap" \
    'b052d8e561e942f97b503033ecd2eaa2b35213bdbf374983efe9e68eabdfc024' "$root/source/SQLite3/shim.h" | sha256sum -c - >/dev/null
}
for v in legacy candidate; do
  args=()
  if [[ "$v" = legacy ]]; then
    expected='1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a'
    marker='F03_LINUX_SWIFT_LEGACY_POSITION_COLLAPSE_OBSERVED'
  else
    expected='57923ed840627bfe2f325f886bb5cc0bb7caa28148fc6e3637f61448c03579b2'
    marker='F03_LINUX_SWIFT_INTEGER_POSITION_GUARD_RECOVERY_OK'
    args=(-D F03_POSITION_GUARD)
  fi
  check_inputs "$v" "$expected"
  binary="$root/$v-host"
  test ! -e "$binary"
  timeout 180 "$swift" -swift-version 5 -Onone -parse-as-library -I "$root/source/SQLite3" "${args[@]}" \
    "$root/source/$v/PassageIndex.swift" "$root/source/$v/PositionDomainCheck.swift" -lsqlite3 -o "$binary" > "$root/$v.compile.log" 2>&1
  test -f "$binary" && test ! -L "$binary" && test -x "$binary"
  digest="$(sha256sum "$binary" | cut -d' ' -f1)"
  check_inputs "$v" "$expected"
  mkdir -m 700 "$root/$v-db"
  timeout 90 "$binary" "$root/$v-db" > "$root/$v.stdout" 2> "$root/$v.stderr"
  printf '%s\n' "$marker" | cmp -s - "$root/$v.stdout"
  test ! -s "$root/$v.stderr"
  test "$(sha256sum "$binary" | cut -d' ' -f1)" = "$digest"
  check_inputs "$v" "$expected"
  printf '%s\n' "$digest" > "$root/$v.binary.sha256"
done
test "$(cat "$root/legacy.binary.sha256")" != "$(cat "$root/candidate.binary.sha256")"
printf '%s\n' 'F03_LINUX_SWIFT_POSITION_DOMAIN_COMPLETE'
