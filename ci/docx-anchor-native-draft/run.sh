#!/bin/bash
set -euo pipefail
out=citation-proof
test "$#" = 0
test ! -e "$out" && test ! -L "$out"
helper=ci/docx-anchor-native-draft/support.py
work=$(mktemp -d)
exec >"$work/run.log" 2>&1
early_cleanup() {
  rc=$?
  trap - EXIT
  if [[ -f "$work/run.log" ]]; then
    mkdir -m 700 "$out"
    mv "$work/run.log" "$out/run.log"
  fi
  rm -rf -- "$work"
  exit "$rc"
}
trap early_cleanup EXIT
export D09_PREFLIGHT_DECODER_DIR="$work/decoder"
mkdir -m 700 "$D09_PREFLIGHT_DECODER_DIR"
python3 -I -B "$helper" host "$work/parser.json"
python3 -I -B "$helper" prepare
mkdir -m 700 "$out"
mv "$work/run.log" "$out/run.log"
xcodebuild -version > "$out/toolchain.txt"
xcrun --sdk iphonesimulator --show-sdk-version >> "$out/toolchain.txt"
python3 -I -B "$helper" compile
PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)
export PHONE_UDID
cleanup() {
  rc=$?
  trap - EXIT
  rm_after="$work"
  if ! python3 -I -B - <<'CLEAN_D09'
import json, os, sys
sys.path.insert(0, "ci/start-ab")
import ab
r={}
ab.cleanup_device(os.environ["PHONE_UDID"],r)
print("D09_CLEANUP",json.dumps(r,sort_keys=True),flush=True)
raise SystemExit(0 if r.get("cleanupConfirmed") is True else 1)
CLEAN_D09
  then rc=1; fi
  rm -rf -- "$rm_after"
  exit "$rc"
}
trap cleanup EXIT
args=(-destination "platform=iOS Simulator,id=$PHONE_UDID" -configuration Debug
  IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=-)
(
  cd ci/d09/Donor
  xcodegen generate
  xcodebuild build -quiet -project OrbitCourier.xcodeproj -scheme OrbitCourier \
    -derivedDataPath donor-build "${args[@]}"
)
xcodegen generate
xcodebuild build-for-testing -quiet -scheme DuoReader -project DuoReader.xcodeproj \
  -derivedDataPath build "${args[@]}"
python3 -I -B - <<'BOOT_D09'
import json, os, sys
sys.path[:0]=["ci/start-ab","ci"]
import ab, record_phone_layout as ph
r={}
try:
    ab.boot_device(os.environ["PHONE_UDID"],r,ph,retry_list=True)
finally:
    print("D09_BOOT",json.dumps(r,sort_keys=True),flush=True)
BOOT_D09
xcrun simctl install "$PHONE_UDID" ci/d09/Donor/donor-build/Build/Products/Debug-iphonesimulator/OrbitCourier.app
set -- build/Build/Products/DuoReader*.xctestrun
test "$#" = 1 && test -f "$1" || exit 1
rc=0
python3 -I -B "$helper" record "$1" || rc=1
xcrun xcresulttool get test-results summary --path "$out/Phone.xcresult" > "$out/summary.json" || rc=1
if [[ "$rc" = 0 ]]; then python3 -I -B "$helper" collect "$work/parser.json" || rc=1; fi
if [[ "$rc" != 0 ]]; then
  python3 -B - <<'ENTER_DIAGNOSTICS' || true
import os, pathlib, subprocess, re, time
print("D09_BOUNDED_TERMINATION_DIAGNOSTICS", flush=True)
home = pathlib.Path.home()
device = home / "Library/Developer/CoreSimulator/Devices" / os.environ["PHONE_UDID"]
paths = (home / "Library/Logs/DiagnosticReports", device / "data/Library/Logs/CrashReporter")
count = 0
for folder in paths:
    for file in sorted(folder.glob("DuoReader*.ips"))[-4:]:
        if file.is_symlink() or not file.is_file() or time.time() - file.stat().st_mtime > 1200:
            continue
        if count == 2:
            break
        count += 1
        print("D09_APP_IPS", file.name, flush=True)
        with file.open("rb") as fh:
            print(fh.read(32768).decode("utf8", "replace"), flush=True)
try:
    result = subprocess.run(["xcrun","simctl","spawn",os.environ["PHONE_UDID"],"log","show",
        "--last","12m","--style","compact","--predicate",
        '(process == "DuoReader") OR (eventMessage CONTAINS[c] "com.jin.duoreader" AND (eventMessage CONTAINS[c] "terminat" OR eventMessage CONTAINS[c] "exited" OR eventMessage CONTAINS[c] "crash"))'],
        capture_output=True, timeout=18)
    rows = result.stdout.decode("utf8","replace").splitlines()
    relevant = [r for r in rows if re.search(r"terminat|exited|crash|watchdog|assert|fatal|exception|metal|GPU|jetsam",r,re.I)]
    print("\n".join(relevant[-60:])[-24000:], flush=True)
except (OSError, subprocess.TimeoutExpired):
    print("D09 simulator log query unavailable", flush=True)
ENTER_DIAGNOSTICS
fi
test "$rc" = 0
python3 -I -B "$helper" decode
python3 -I -B "$helper" verify "$work/parser.json"
python3 -I -B ci/d09_original_gate.py --case DuoReaderUITests/DOCXRootTests/testExportDOCXAndReopen
