#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 1
ref="$1"
test "$(git rev-parse HEAD)" = "$ref"
unset PHONE_UDID
prepared=$(python3 -I -B ci/a06-owned-cold-native-v4-picker-diagnostic-draft/source_diag.py prepare --ref "$ref")
out=citation-proof
mkdir -m 700 "$out"
exec >"$out/run.log" 2>&1
printf '%s\n' "$prepared"
xcodebuild -version > "$out/toolchain.txt"
xcrun --sdk iphonesimulator --show-sdk-version >> "$out/toolchain.txt"
cleanup_started=0
bound="$PWD/ci/a06-owned-cold-native-draft/bound.py"
decoder=$(mktemp -d "${TMPDIR:-/tmp}/a06-decoder.XXXXXXXX")
cleanup() {
  rc=$?
  trap - EXIT
  if [[ -n "${PHONE_UDID:-}" && "$cleanup_started" = 0 ]]; then
    cleanup_started=1
    python3 -I -B ci/a06-owned-cold-native-draft/native.py cleanup || rc=1
  fi
  rm -rf -- "$decoder"
  exit "$rc"
}
trap cleanup EXIT
# Exact new product precision helper extracted from the prepared UI
# product source, not a separate old feedback policy. Only one new pure host.
test "$(cat "$out/toolchain.txt")" = $'Xcode 27.3\nBuild version 27C47\n27.3'
python3 -I -B ci/a06-owned-cold-native-v4-picker-diagnostic-draft/source_diag.py host-source --ref "$ref" --out "$decoder/precision.swift"
python3 -I -B "$bound" 120 xcrun --sdk macosx swiftc -swift-version 5 "$decoder/precision.swift" -o "$decoder/precision"
test -x "$decoder/precision"
python3 -I -B "$bound" 30 "$decoder/precision"
test "$(grep -xc 'A06_PAPER_BRIGHTNESS_PRECISION_HOST_OK' "$out/run.log")" = 1
python3 -I -B "$bound" 300 xcrun swiftc -O ci/phone_decode.swift -o "$decoder/decode"
test -x "$decoder/decode"
PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)
[[ "$PHONE_UDID" =~ ^[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}$ ]]
export PHONE_UDID
printf 'A06_CREATED_UUID %s\n' "$PHONE_UDID"
args=(-destination "platform=iOS Simulator,id=$PHONE_UDID" -configuration Debug
  IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=-)
(
  cd ci/d09/Donor
  python3 -I -B "$bound" 60 xcodegen generate
  python3 -I -B "$bound" 600 xcodebuild build -quiet -project OrbitCourier.xcodeproj -scheme OrbitCourier -derivedDataPath donor-build "${args[@]}"
)
python3 -I -B "$bound" 60 xcodegen generate
python3 -I -B ci/a06-owned-cold-native-v4-picker-diagnostic-draft/source_diag.py audit-before --ref "$ref"
python3 -I -B "$bound" 900 xcodebuild build-for-testing -quiet -scheme DuoReader -project DuoReader.xcodeproj -derivedDataPath build "${args[@]}"
python3 -I -B ci/a06-owned-cold-native-v4-picker-diagnostic-draft/source_diag.py audit-after --ref "$ref"
python3 -I -B ci/a06-owned-cold-native-v4-picker-diagnostic-draft/diag.py built --ref "$ref"
python3 -I -B - <<'PY'
import json,os,sys
sys.path[:0]=["ci/start-ab","ci"]
import ab,record_phone_layout as ph
r={}
try:ab.boot_device(os.environ["PHONE_UDID"],r,ph,retry_list=True)
finally:print("A06_BOOT",json.dumps(r,sort_keys=True),flush=True)
PY
python3 -I -B "$bound" 120 xcrun simctl install "$PHONE_UDID" ci/d09/Donor/donor-build/Build/Products/Debug-iphonesimulator/OrbitCourier.app
set -- build/Build/Products/DuoReader*.xctestrun
test "$#" = 1 && test -f "$1"
rc=0
record_failed=0
collect_failed=0
python3 -I -B ci/a06-owned-cold-native-draft/native.py record "$1" || { rc=1; record_failed=1; }
python3 -I -B ci/a06-owned-cold-native-draft/native.py collect || { rc=1; collect_failed=1; }
# Failure-only, private fixed diagnostic. No retry, no added native UI,
# and never turn a failing native operation into a successful result.
if [[ "$record_failed" = 1 || "$collect_failed" = 1 ]]; then
  python3 -I -B ci/a06-owned-cold-native-v4-picker-diagnostic-draft/failure_ledger.py --record-failed "$record_failed" --collect-failed "$collect_failed" || true
fi
python3 -I -B "$bound" 120 xcrun xcresulttool get test-results summary --path "$out/Phone.xcresult" > "$out/summary.json" || rc=1
test "$rc" = 0
# Explicit exact UUID cleanup (trap owns failure fallback, no duplicate cleanup).
cleanup_started=1
python3 -I -B ci/a06-owned-cold-native-draft/native.py cleanup
unset PHONE_UDID
python3 -I -B "$bound" 420 "$decoder/decode" > "$out/pts.txt"
python3 -I -B ci/a06-owned-cold-native-v4-picker-diagnostic-draft/diag.py final --ref "$ref"
python3 -I -B ci/a06-owned-cold-native-v4-picker-diagnostic-draft/diag.py validate
# Caller seals only exact existing D09 allowlist with current receiver.
