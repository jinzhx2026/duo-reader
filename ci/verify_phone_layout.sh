#!/bin/bash
set -euo pipefail
test "$CM_TRIGGER_SOURCE" = api && test "$CM_PULL_REQUEST" = false || exit 1
rev="${1:?exact product commit required}"
test "$(git rev-parse HEAD)" = "$rev"
out=citation-proof
mkdir "$out"
printf 'harness=%s\nproduct=%s\n' "$CM_COMMIT" "$rev" > "$out/source.txt"
xcodebuild -version | tee "$out/toolchain.txt"
xcrun --sdk iphonesimulator --show-sdk-version | tee -a "$out/toolchain.txt"
xcrun simctl list devicetypes -j > "$out/types.json"
xcrun simctl list runtimes -j > "$out/runtimes.json"
PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)
export PHONE_UDID
collect() {
  set +e
  if data=$(xcrun simctl get_app_container "$PHONE_UDID" com.jin.duoreader data); then
    cp "$data/tmp/shelf-events.tsv" "$out/" || echo "Missing shelf audit" >> "$out/missing.txt"
  else
    echo "App container unavailable" >> "$out/missing.txt"
  fi
  if test ! -s "$out/pts.txt" && test -d "$out/Phone.xcresult"; then
    ditto -c -k --keepParent "$out/Phone.xcresult" "$out/Phone.xcresult.zip"
  fi
}
trap collect EXIT
if ! xcrun --sdk iphonesimulator metal --version; then
  xcodebuild -downloadComponent MetalToolchain
fi
for attempt in 1 2 3 4 5 6; do
  if xcrun --no-cache --sdk iphonesimulator metal --version && xcrun --sdk iphonesimulator metal --version; then break; fi
  if [ "$attempt" -eq 6 ]; then exit 1; fi
  sleep 5
done
if ! command -v xcodegen >/dev/null; then HOMEBREW_NO_AUTO_UPDATE=1 brew install xcodegen; fi
xcodegen generate
xcodebuild build-for-testing -quiet -project DuoReader.xcodeproj -scheme DuoReader \
  -destination "platform=iOS Simulator,id=$PHONE_UDID" -configuration Debug \
  -derivedDataPath build IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES \
  CODE_SIGN_IDENTITY=- 2>&1 | tee "$out/build.log"
# Build first, then explicitly boot the selected phone and prove that the
# selected UDID really appears as Booted, not merely that bootstatus returned.
boot_verified=false
for attempt in 1 2 3; do
  {
    printf '\nBoot attempt %s for %s\n' "$attempt" "$PHONE_UDID"
    xcrun simctl boot "$PHONE_UDID" || true
    xcrun simctl bootstatus "$PHONE_UDID" -b || true
  } 2>&1 | tee -a "$out/boot.log"
  if xcrun simctl list devices booted -j > "$out/booted.json" &&
     test "$(xcrun simctl getenv "$PHONE_UDID" SIMULATOR_RUNTIME_VERSION)" = 27.3 &&
     test "$(xcrun simctl getenv "$PHONE_UDID" SIMULATOR_MODEL_IDENTIFIER)" = iPhone18,3 &&
     python3 -B -c 'import json,os,sys; rows=json.load(open(sys.argv[1]))["devices"].get("com.apple.CoreSimulator.SimRuntime.iOS-27-3",[]); sys.exit(not any(d["udid"] == os.environ["PHONE_UDID"] and d["state"] == "Booted" and d["deviceTypeIdentifier"] == "com.apple.CoreSimulator.SimDeviceType.iPhone-17" for d in rows))' "$out/booted.json"; then
    boot_verified=true
    break
  fi
  sleep 4
done
test "$boot_verified" = true || { echo "Selected iPhone 17 did not remain booted"; exit 1; }
set -- build/Build/Products/DuoReader*.xctestrun
test "$#" = 1 && test -f "$1" || exit 1
printf '%s\n' "$1" >> "$out/source.txt"
python3 -B ci/record_phone_layout.py "$1" 2>&1 | tee "$out/test.log"
xcrun xcresulttool get test-results summary --path "$out/Phone.xcresult" > "$out/summary.json"
xcrun swift ci/phone_decode.swift > "$out/pts.txt"
python3 -B - <<'PY'
import json, hashlib
from pathlib import Path
p = Path('citation-proof')
s = json.loads((p/'summary.json').read_text())
if s['result'] != 'Passed' or s['passedTests'] != 1 or s['failedTests'] or s.get('skippedTests', 0):
    raise SystemExit('Expected exactly one passing test')
events = [json.loads(x) for x in (p/'clips.jsonl').read_text().splitlines()]
for name in ['01-categories', '02-tools']:
    rows = [x for x in events if x['clip'] == name]
    if [x['phase'] for x in rows] != ['request','ready','released','result','stop','original']:
        raise SystemExit('Incomplete action recording: '+name)
    digest = hashlib.sha256((p/(name+'.mp4')).read_bytes()).hexdigest()
    if rows[-1]['sha256'] != digest:
        raise SystemExit('Hash mismatch: '+name)
    with (p/'SHA256SUMS.txt').open('a') as f:
        f.write(f'{digest}  {name}.mp4\n')
PY
trap - EXIT
(collect)
test -s "$out/shelf-events.tsv"
grep -F 'reading' "$out/shelf-events.tsv"
