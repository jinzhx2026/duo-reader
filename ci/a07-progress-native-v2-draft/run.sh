#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 1
ref=$1
out=citation-proof
test ! -e "$out" && test ! -L "$out"
adapter=ci/a07-progress-native-v2-draft/a07.py
prep=${A07_PREP_LOG:?}
test ! -e "$prep" && test ! -L "$prep"
# Actual combined35 source prepare requires a clean checkout, so proof
# directory and log are created only after this exact preparation phase.
if ! python3 -I -B "$adapter" prepare "$ref" > "$prep" 2>&1; then
  mkdir -m 700 "$out"
  cp "$prep" "$out/run.log"
  exit 1
fi
mkdir -m 700 "$out"
cp "$prep" "$out/run.log"
exec >>"$out/run.log" 2>&1
xcodebuild -version > "$out/toolchain.txt"
xcrun --sdk iphonesimulator --show-sdk-version >> "$out/toolchain.txt"
python3 -I -B "$adapter" compile
PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)
export PHONE_UDID
readonly PHONE_UDID
cleanup() {
  rc=$?
  trap - EXIT
  if ! python3 -I -B "$adapter" cleanup "$PHONE_UDID"; then rc=1; fi
  exit "$rc"
}
trap cleanup EXIT
python3 -I -B "$adapter" created "$PHONE_UDID"
args=(-destination "platform=iOS Simulator,id=$PHONE_UDID" -configuration Debug
  IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=-)
xcodegen generate
xcodebuild build-for-testing -quiet -scheme DuoReader -project DuoReader.xcodeproj -derivedDataPath build "${args[@]}"
python3 -I -B "$adapter" verify-built "$ref"
python3 -I -B - <<'BOOT'
import json,os,sys
sys.path[:0]=['ci/start-ab','ci']
import ab,record_phone_layout as ph
r={}
try:ab.boot_device(os.environ['PHONE_UDID'],r,ph,retry_list=True)
finally:print('A07_BOOT',json.dumps(r,sort_keys=True),flush=True)
BOOT
set -- build/Build/Products/DuoReader*.xctestrun
test "$#" = 1 && test -f "$1"
rc=0
python3 -I -B "$adapter" record "$1" || rc=1
xcrun xcresulttool get test-results summary --path "$out/Phone.xcresult" > "$out/summary.json" || rc=1
test "$rc" = 0
python3 -I -B "$adapter" decode
trap - EXIT
python3 -I -B "$adapter" cleanup "$PHONE_UDID"
python3 -I -B "$adapter" verify-final "$ref"
python3 -I -B "$adapter" gate
