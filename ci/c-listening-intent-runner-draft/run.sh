#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 1
ref="$1"
test "$(git rev-parse HEAD)" = "$ref"
unset PHONE_UDID D09_PREFLIGHT_DECODER_DIR
adapter="$PWD/ci/c-listening-intent-runner-draft/native.py"
source="$PWD/ci/c-listening-intent-native-draft/source.py"
host="$PWD/ci/c-listening-intent-native-draft/host.py"
bound="$PWD/ci/a06-owned-cold-native-draft/bound.py"
out=citation-proof
test ! -e "$out" && test ! -L "$out"
temp=$(mktemp -d "${TMPDIR:-/tmp}/c-intent-native.XXXXXXXX")
chmod 700 "$temp"
cleanup_started=0
cleanup() {
  rc=$?
  trap - EXIT
  if [[ -n "${PHONE_UDID:-}" && "$cleanup_started" = 0 ]]; then
    cleanup_started=1
    python3 -I -B "$adapter" cleanup --ref "$ref" --arg "$PHONE_UDID" || rc=1
  fi
  rm -rf -- "$temp"
  exit "$rc"
}
trap cleanup EXIT
# Explicit AND chain, since the conditional suppresses shell errexit.
if ! (
  python3 -I -B "$adapter" pins --ref "$ref" &&
  python3 -I -B "$source" check --ref "$ref" &&
  python3 -I -B "$source" prepare --ref "$ref" &&
  python3 -I -B "$adapter" capture --ref "$ref" &&
  python3 -I -B "$adapter" donor --ref "$ref"
) >"$temp/prepare.log" 2>&1; then
  mkdir -m 700 "$out"
  cp "$temp/prepare.log" "$out/run.log"
  exit 1
fi
mkdir -m 700 "$out"
cp "$temp/prepare.log" "$out/run.log"
exec >>"$out/run.log" 2>&1
xcodebuild -version > "$out/toolchain.txt"
xcrun --sdk iphonesimulator --show-sdk-version >> "$out/toolchain.txt"
mkdir -m700 "$temp/decoder"
D09_PREFLIGHT_DECODER_DIR="$(cd "$temp/decoder" && pwd -P)"
export D09_PREFLIGHT_DECODER_DIR
python3 -I -B "$adapter" compile --ref "$ref"
fresh=$(python3 -B ci/record_phone_layout.py create)
[[ "$fresh" =~ ^[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}$ ]]
PHONE_UDID="$fresh"
export PHONE_UDID
python3 -I -B "$adapter" created --ref "$ref" --arg "$PHONE_UDID"
args=(-destination "platform=iOS Simulator,id=$PHONE_UDID" -configuration Debug
  IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- ARCHS=arm64 ONLY_ACTIVE_ARCH=YES)
(
  cd ci/epub-d09
  python3 -I -B "$bound" 60 xcodegen generate
  python3 -I -B "$bound" 600 xcodebuild build -quiet -project OrbitCourier.xcodeproj -scheme OrbitCourier -derivedDataPath donor-build "${args[@]}"
)
python3 -I -B "$bound" 60 xcodegen generate
python3 -I -B "$adapter" audit-before --ref "$ref"
python3 -I -B "$bound" 900 xcodebuild build-for-testing -quiet -scheme DuoReader -project DuoReader.xcodeproj -derivedDataPath build "${args[@]}"
python3 -I -B "$adapter" audit-after --ref "$ref"
python3 -I -B "$adapter" boot --ref "$ref" --arg "$PHONE_UDID"
python3 -I -B "$bound" 120 xcrun simctl install "$PHONE_UDID" ci/epub-d09/donor-build/Build/Products/Debug-iphonesimulator/OrbitCourier.app
set -- build/Build/Products/DuoReader*.xctestrun
test "$#" = 1 && test -f "$1"
rc=0
python3 -I -B "$bound" 1200 python3 -I -B "$adapter" record --ref "$ref" --arg "$1" || rc=1
python3 -I -B "$bound" 60 python3 -I -B "$host" --ref "$ref" || rc=1
python3 -I -B "$bound" 120 xcrun xcresulttool get test-results summary --path "$out/Phone.xcresult" > "$out/summary.json" || rc=1
python3 -I -B "$bound" 120 xcrun xcresulttool get test-results tests --path "$out/Phone.xcresult" > "$temp/native-tests.json" || rc=1
test "$rc" = 0
python3 -I -B "$adapter" test-tree --ref "$ref" --arg "$temp/native-tests.json"
cleanup_started=1
python3 -I -B "$adapter" cleanup --ref "$ref" --arg "$PHONE_UDID"
unset PHONE_UDID
python3 -I -B "$adapter" decode --ref "$ref"
python3 -I -B "$adapter" gate --ref "$ref"
