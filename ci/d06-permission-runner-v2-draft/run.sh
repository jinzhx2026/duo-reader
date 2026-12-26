#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 1
ref="$1"
unset PHONE_UDID
test "$(git rev-parse HEAD)" = "$ref"
out=citation-proof
test ! -e "$out" && test ! -L "$out"
adapter=ci/d06-permission-runner-v2-draft/native.py
prep=${D06_PREP_LOG:?}
test ! -e "$prep" && test ! -L "$prep"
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
[[ "$PHONE_UDID" =~ ^[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}$ ]]
export PHONE_UDID
readonly PHONE_UDID
cleanup_started=0
cleanup() {
    rc=$?
    trap - EXIT
    if [[ "$cleanup_started" == 0 ]]; then
        cleanup_started=1
        python3 -I -B "$adapter" cleanup "$PHONE_UDID" || rc=1
    fi
    exit "$rc"
}
trap cleanup EXIT
python3 -I -B "$adapter" created "$PHONE_UDID"
args=(-destination "platform=iOS Simulator,id=$PHONE_UDID" -configuration Debug
    IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=-)
bound=ci/a06-owned-cold-native-draft/bound.py
test "$(shasum -a 256 "$bound" | cut -d' ' -f1)" = a70e2a320f55e7fce85b7f15d58e25b17b0544208e39b0e3bd8c29c1758072a3
python3 -I -B "$bound" 60 xcodegen generate
python3 -I -B "$adapter" generated-before "$ref"
python3 -I -B "$bound" 900 xcodebuild build-for-testing -quiet -scheme DuoReader -project DuoReader.xcodeproj -derivedDataPath build "${args[@]}"
python3 -I -B "$adapter" built "$ref"
python3 -I -B - <<'BOOT'
import json,os,sys
sys.path[:0]=["ci/start-ab","ci"]
import ab,record_phone_layout as ph
r={}
try:ab.boot_device(os.environ["PHONE_UDID"],r,ph,retry_list=True)
finally:print("D06_BOOT",json.dumps(r,sort_keys=True),flush=True)
BOOT
set -- build/Build/Products/DuoReader*.xctestrun
test "$#" = 1 && test -f "$1"
rc=0
python3 -I -B "$adapter" record "$1" || rc=1
python3 -I -B "$adapter" collect "$PHONE_UDID" || rc=1
python3 -I -B "$bound" 120 xcrun xcresulttool get test-results summary --path "$out/Phone.xcresult" > "$out/summary.json" || rc=1
test "$rc" = 0
cleanup_started=1
python3 -I -B "$adapter" cleanup "$PHONE_UDID"
trap - EXIT
python3 -I -B "$adapter" decode
python3 -I -B "$adapter" final "$ref"
python3 -I -B "$adapter" gate "$ref"
