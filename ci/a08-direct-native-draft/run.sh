#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 0
cd -P .
out=citation-proof
adapter=ci/a08-direct-native-draft/capture.py
test ! -e "$out" && test ! -L "$out"
private=$(mktemp -d "${TMPDIR:-/tmp}/a08-native.XXXXXXXX")
private=$(cd "$private" && pwd -P)
lease=''
cleanup() {
  rc=$?
  trap - EXIT
  if [[ -n "$lease" ]]; then
    if ! python3 -I -B "$adapter" cleanup "$lease"; then rc=1; fi
  fi
  rm -rf -- "$private"
  exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
rc=0
(
  [[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] || exit 1
  python3 -I -B "$adapter" prepare
) > "$private/source.log" 2>&1 || rc=$?
if [[ ! -e "$out" && ! -L "$out" ]]; then mkdir -m 700 "$out"; fi
test -d "$out" && test ! -L "$out" && test ! -e "$out/run.log" && test ! -L "$out/run.log"
cp "$private/source.log" "$out/run.log"
exec >>"$out/run.log" 2>&1
test "$rc" = 0
xcodebuild -version > "$out/toolchain.txt"
xcrun --sdk iphonesimulator --show-sdk-version >> "$out/toolchain.txt"
test "$(cat "$out/toolchain.txt")" = "$(printf 'Xcode 27.3\nBuild version 27C47\n27.3')"
[[ "$(xcodegen --version)" =~ ^(Version:\ )?2\.46\.0$ ]]
mkdir -m 700 "$private/decoder"
export D09_PREFLIGHT_DECODER_DIR="$private/decoder"
python3 -I -B "$adapter" decoder compile
lease=$(python3 -B ci/record_phone_layout.py create)
[[ "$lease" =~ ^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$ ]]
PHONE_UDID=$lease
export PHONE_UDID
readonly PHONE_UDID
python3 -I -B "$adapter" created "$PHONE_UDID"
python3 -I -B -c 'import subprocess;subprocess.run(["xcodegen","generate"],check=True,timeout=120)'
python3 -I -B "$adapter" generated-before
python3 -I -B "$adapter" build "$PHONE_UDID"
python3 -I -B "$adapter" build-pins
python3 -I -B "$adapter" boot "$PHONE_UDID"
rc=0
python3 -I -B "$adapter" record || rc=1
python3 -I -B -c 'import subprocess;subprocess.run(["xcrun","xcresulttool","get","test-results","summary","--path","citation-proof/Phone.xcresult"],check=True,timeout=120)' > "$out/summary.json" || rc=1
python3 -I -B -c 'import subprocess;subprocess.run(["xcrun","xcresulttool","get","test-results","tests","--path","citation-proof/Phone.xcresult"],check=True,timeout=120)' > "$out/native-tests.json" || rc=1
test "$rc" = 0
python3 -I -B "$adapter" decoder decode
# Exact first cleanup, no retry/relabel by trap after explicit failure.
uid=$lease; lease=''
python3 -I -B "$adapter" cleanup "$uid"
python3 -I -B "$adapter" gate
