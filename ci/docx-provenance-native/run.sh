#!/bin/bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
# Must run in clean disposable checkout (not original product checkout).
python3 -B "$here/harness.py" prepare
out=docx-provenance-proof
mkdir -m 700 "$out"
read -r PHONE_UDID PHONE_NAME < <(python3 -B "$here/harness.py" create)
[[ -n "$PHONE_UDID" && -n "$PHONE_NAME" ]]
export PHONE_UDID
cleanup() {
  rc=$?
  trap - EXIT
  python3 -B - <<'PY' || rc=1
import json,os,sys
sys.path.insert(0,"ci/start-ab")
import ab
r={}
ab.cleanup_device(os.environ["PHONE_UDID"],r)
print("PROVENANCE_CLEANUP",json.dumps(r,sort_keys=True))
raise SystemExit(0 if r.get("cleanupConfirmed") is True else 1)
PY
  exit "$rc"
}
trap cleanup EXIT
args=(-destination "platform=iOS Simulator,id=$PHONE_UDID" -configuration Debug IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=-)
(
  cd ci/d09/Donor
  xcodegen generate
  xcodebuild build -quiet -project OrbitCourier.xcodeproj -scheme OrbitCourier -derivedDataPath donor-build "${args[@]}"
)
xcodegen generate
xcodebuild build-for-testing -quiet -scheme DuoReader -project DuoReader.xcodeproj -derivedDataPath build "${args[@]}"
python3 -B - <<'PY'
import json,os,sys
sys.path[:0]=["ci/start-ab","ci"]
import ab,record_phone_layout as ph
r={}
try:ab.boot_device(os.environ["PHONE_UDID"],r,ph)
finally:print("PROVENANCE_BOOT",json.dumps(r,sort_keys=True))
PY
xcrun simctl install "$PHONE_UDID" ci/d09/Donor/donor-build/Build/Products/Debug-iphonesimulator/OrbitCourier.app
set -- build/Build/Products/DuoReader*.xctestrun
[[ "$#" = 1 && -f "$1" ]]
python3 -B "$here/harness.py" perform "$PHONE_UDID" "$PHONE_NAME" "$1" "$out"
xcrun xcresulttool get test-results summary --path "$out/Phone.xcresult" > "$out/summary.json"
python3 -B - <<'PY'
import json,pathlib
p=pathlib.Path("docx-provenance-proof")
s=json.loads((p/"summary.json").read_text())
assert s["result"]=="Passed" and s["totalTestCount"]==s["passedTests"]==1 and s["failedTests"]==s.get("skippedTests",0)==0
print("DOCX_PROVENANCE_SEARCH_NATIVE_PASS")
PY
