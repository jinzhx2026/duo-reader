#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 1
ref="$1"
test "$(git rev-parse HEAD)" = "$ref"
test -z "$(git status --short --untracked-files=all)"
[[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]]
[[ "${DEVELOPER_DIR:-}" == /Applications/Xcode_27.3.app/Contents/Developer ]]
[[ "$(xcodegen --version)" =~ ^(Version:\ )?2\.46\.0$ ]]
adapter=ci/a02-midpoint-native-runner-draft/runner.py
bound="$PWD/ci/a06-owned-cold-native-draft/bound.py"
out=citation-proof
test ! -e "$out" && test ! -L "$out"
prepared=$(python3 -I -B "$adapter" prepare --ref "$ref")
mkdir -m 700 "$out"
printf '%s' "$prepared" > "$out/source-manifest.json"
exec >"$out/run.log" 2>&1
printf '%s\n' 'A02MID_SOURCE_PREPARED 01850105601c6eb6ab49f45fad0b51fdd12bfb6c1b6872d8553d9912cc69f3fc'
xcodebuild -version > "$out/toolchain.txt"
xcrun --sdk iphonesimulator --show-sdk-version >> "$out/toolchain.txt"
test "$(cat "$out/toolchain.txt")" = $'Xcode 27.3\nBuild version 27C47\n27.3'
private=$(mktemp -d "${RUNNER_TEMP:?}/a02mid-native.XXXXXXXX")
private=$(python3 -I -B -c 'import pathlib,sys;print(pathlib.Path(sys.argv[1]).resolve())' "$private")
mkdir -m 700 "$private/decoder"
export D09_PREFLIGHT_DECODER_DIR="$private/decoder"
PHONE_UDID=''
cleanup() {
  rc=$?
  trap - EXIT
  if [[ -n "$PHONE_UDID" ]]; then
    if ! python3 -I -B "$adapter" cleanup --ref "$ref" --uid "$PHONE_UDID"; then rc=1; fi
  fi
  rm -rf -- "$private"
  exit "$rc"
}
trap cleanup EXIT
# Compile decoder before creating any simulator. Same source/binary used later.
python3 -I -B "$adapter" decoder-compile --ref "$ref"
PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)
[[ "$PHONE_UDID" =~ ^[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}$ ]]
export PHONE_UDID
python3 -I -B "$adapter" created --ref "$ref" --uid "$PHONE_UDID"
args=(-destination "platform=iOS Simulator,id=$PHONE_UDID" -configuration Debug IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- ARCHS=arm64 ONLY_ACTIVE_ARCH=YES)
python3 -I -B "$bound" 90 xcodegen generate
python3 -I -B "$adapter" generated-before --ref "$ref"
python3 -I -B "$bound" 900 xcodebuild build-for-testing -quiet -scheme DuoReader -project DuoReader.xcodeproj -derivedDataPath build "${args[@]}"
python3 -I -B "$adapter" generated-after --ref "$ref"
python3 -I -B "$adapter" build-pins --ref "$ref"
python3 -I -B "$adapter" boot --ref "$ref" --uid "$PHONE_UDID"
rc=0
python3 -I -B "$adapter" record --ref "$ref" || rc=1
python3 -I -B "$bound" 120 xcrun xcresulttool get test-results summary --path "$out/Phone.xcresult" > "$out/summary.json" || rc=1
python3 -I -B "$bound" 120 xcrun xcresulttool get test-results tests --path "$out/Phone.xcresult" > "$out/native-tests.json" || rc=1
test "$rc" = 0
uid=$PHONE_UDID; PHONE_UDID=''
python3 -I -B "$adapter" cleanup --ref "$ref" --uid "$uid"
python3 -I -B "$adapter" decoder-decode --ref "$ref"
python3 -I -B "$adapter" gate --ref "$ref"
# Future separately reviewed caller seals only exact private A02MID allowlist.
