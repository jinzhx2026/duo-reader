#!/bin/bash
set -euo pipefail
umask 077
test "$#" = 1
case "$1" in phone|fold) mode=$1;; *) exit 2;; esac
out=citation-proof
test ! -e "$out" && test ! -L "$out"
mkdir -m 700 "$out"
exec >"$out/run.log" 2>&1
adapter=ci/a03-geometry-host-draft/capture.py
python3 -I -B "$adapter" prepare
xcodebuild -version > "$out/toolchain.txt"
xcrun --sdk iphonesimulator --show-sdk-version >> "$out/toolchain.txt"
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
python3 -I -B - <<'BOOT'
import json,os,sys
sys.path[:0]=['ci/start-ab','ci']
import ab,record_phone_layout as ph
r={}
try:ab.boot_device(os.environ['PHONE_UDID'],r,ph,retry_list=True)
finally:print('A03_BOOT',json.dumps(r,sort_keys=True),flush=True)
BOOT
set -- build/Build/Products/DuoReader*.xctestrun
test "$#" = 1 && test -f "$1"
rc=0
python3 -I -B "$adapter" record "$mode" "$1" || rc=1
xcrun xcresulttool get test-results summary --path "$out/Phone.xcresult" > "$out/summary.json" || rc=1
test "$rc" = 0
python3 -I -B - <<'DECODE'
import pathlib,subprocess,tempfile
with tempfile.TemporaryDirectory(prefix='a03-decoder-') as folder:
    decoder=pathlib.Path(folder)/'decode'
    subprocess.run(['xcrun','swiftc','-O','ci/phone_decode.swift','-o',str(decoder)],check=True,timeout=120)
    with open('citation-proof/pts.txt','xb') as out:subprocess.run([str(decoder)],stdout=out,check=True,timeout=420)
DECODE
# Cleanup must finish successfully before original ledger check; no retry or relabel.
trap - EXIT
python3 -I -B "$adapter" cleanup "$PHONE_UDID"
python3 -I -B "$adapter" gate "$mode"
