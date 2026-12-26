#!/bin/bash
set -euo pipefail
out=citation-proof
mkdir -m 700 "$out"
exec >"$out/run.log" 2>&1
suffix=""
capture=original
observe=none
case "${1:-default}" in
  default) test "$#" = 0; prepare=prepare ;;
  --combined) test "$#" = 1; prepare=prepare-combined ;;
  --resume) test "$#" = 1; prepare=prepare-resume; suffix="-resume" ;;
  --resume-hevc) test "$#" = 1; prepare=prepare-resume; suffix="-resume"; capture=hevc ;;
  --return-controls) test "$#" = 1; prepare=prepare-return-controls; suffix="-resume"; capture=hevc ;;
  --return-ax) test "$#" = 1; prepare=prepare-resume; suffix="-resume"; capture=hevc; observe=return-ax ;;
  *) exit 2 ;;
esac
python3 -I -B ci/epub-d09/epub_d09.py "$prepare"
if [[ "$capture" = hevc ]]; then
  python3 -I -B ci/epub-d09/epub_d09.py capture-hevc
fi
if [[ "$observe" = return-ax ]]; then
  python3 -I -B ci/epub-return-controls/observe.py prepare
fi
xcodebuild -version > "$out/toolchain.txt"
xcrun --sdk iphonesimulator --show-sdk-version >> "$out/toolchain.txt"
PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)
export PHONE_UDID
cleanup() {
  rc=$?
  trap - EXIT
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
python3 -I -B ci/epub-d09/epub_d09.py record "$1" || rc=1
if [[ "$observe" = return-ax ]]; then
  python3 -I -B ci/epub-return-controls/observe.py collect || rc=1
fi
python3 -I -B ci/epub-d09/epub_d09.py "collect$suffix" || rc=1
xcrun xcresulttool get test-results summary --path "$out/Phone.xcresult" > "$out/summary.json" || rc=1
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
if [[ "$capture" = hevc ]]; then
  # Compile once; decode every sample in NV12 instead of high-memory BGRA.
  # The original files and original presentation timestamps remain untouched.
  python3 -I -B - <<'DECODE_HEVC'
import pathlib, subprocess, tempfile
with tempfile.TemporaryDirectory(prefix="d09-decoder-") as folder:
    decoder = pathlib.Path(folder) / "decode"
    subprocess.run(["xcrun", "swiftc", "-O", "ci/phone_decode.swift", "-o", str(decoder)],
                   check=True, timeout=120)
    with open("citation-proof/pts.txt", "xb") as out:
        subprocess.run([str(decoder)], stdout=out, check=True, timeout=420)
DECODE_HEVC
  python3 -I -B ci/epub-d09/epub_d09.py validate-resume-hevc
  exit 0
fi
python3 -B - <<'DECODE_D09'
import subprocess
with open("citation-proof/pts.txt", "wb") as out:
    subprocess.run(["xcrun","swift","ci/phone_decode.swift"],stdout=out,check=True,timeout=180)
DECODE_D09
python3 -I -B ci/epub-d09/epub_d09.py "validate$suffix"
