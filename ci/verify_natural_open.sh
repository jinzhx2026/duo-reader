#!/bin/bash
set -euo pipefail
rev="${1:?exact product commit required}"
test "$(git rev-parse HEAD)" = "$rev"
mode="${2:-opening}"
case "$mode" in
  inner) test_case=testShelfInnerFirstOpen; clip=13-inner-book ;;
  opening) test_case=testShelfNaturalOpen; clip=02-book ;;
  paper) test_case=testShelfPaperLandings; clip=03-turn76 ;;
  stack) test_case=testShelfPaperStack; clip=03-turn76 ;;
  *) echo "Unknown recording mode: $mode" >&2; exit 2 ;;
esac
export DUO_CLIP="$clip" DUO_OPEN_VERIFY_MODE="$mode"
out=citation-proof
mkdir "$out"
printf '%s %s\n' "$CM_COMMIT" "$rev" > "$out/source.txt"
xcodebuild -version > "$out/toolchain.txt"
grep -Fx 'Xcode 27.3' "$out/toolchain.txt"
grep -Fx 'Build version 27C47' "$out/toolchain.txt"
test "$(xcrun --sdk iphonesimulator --show-sdk-version)" = 27.3
echo 'Simulator SDK 27.3' >> "$out/toolchain.txt"
clock_test=$(mktemp -d)
xcrun swiftc DuoReader/OpeningFrameClock.swift ci/test_opening_frame_clock.swift -o "$clock_test/test-opening-clock"
"$clock_test/test-opening-clock" | tee "$out/open-clock-test.log"
rm -f "$clock_test/test-opening-clock"
rmdir "$clock_test"
if ! xcrun --sdk iphonesimulator metal --version; then
  xcodebuild -downloadComponent MetalToolchain
fi
for attempt in 1 2 3 4 5 6; do
  if xcrun --no-cache --sdk iphonesimulator metal --version &&
     xcrun --sdk iphonesimulator metal --version; then break; fi
  if [ "$attempt" -eq 6 ]; then exit 1; fi
  sleep 5
done
command -v xcodegen || HOMEBREW_NO_AUTO_UPDATE=1 brew install xcodegen
xcodegen generate
DUO_UDID=$(xcrun simctl create NaturalOpen com.apple.CoreSimulator.SimDeviceType.iPhone-Duo com.apple.CoreSimulator.SimRuntime.iOS-27-3)
export DUO_UDID
dest="platform=iOS Simulator,id=$DUO_UDID"
bundle="$out/Open.xcresult"
finish() {
  rc=$?
  trap - EXIT
  set +e
  echo "$rc" > "$out/exit.txt"
  if [ "$mode" = inner ] && [ -s "$out/13-inner-gate.mp4" ]; then
    (cd "$out" && shasum -a 256 13-inner-gate.mp4 > gate-sha256.txt)
  fi
  if [ "$rc" -ne 0 ] && [ -d "$bundle" ] && [ ! -e "$out/Open.xcresult.zip" ]; then
    ditto -c -k --keepParent "$bundle" "$out/Open.xcresult.zip"
  fi
  exit "$rc"
}
trap finish EXIT
xcodebuild build-for-testing -quiet -project DuoReader.xcodeproj -scheme DuoReader \
  -configuration Debug -destination "$dest" -derivedDataPath build \
  IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- \
  DUO_HINGE_FLAG="HAS_XCUI_HINGE SHELF76" 2>&1 | tee "$out/open-build.log"
xcrun simctl boot "$DUO_UDID" 2>&1 | tee "$out/boot.log" || true
xcrun simctl bootstatus "$DUO_UDID" -b 2>&1 | tee -a "$out/boot.log"
xcrun simctl list devices booted -j > "$out/booted.json"
test "$(xcrun simctl getenv "$DUO_UDID" SIMULATOR_MODEL_IDENTIFIER)" = iPhone19,4
test "$(xcrun simctl getenv "$DUO_UDID" SIMULATOR_RUNTIME_VERSION)" = 27.3
set -- build/Build/Products/*.xctestrun
test "$#" = 1 && test -s "$1"
python3 -B ci/record_shelf76.py xcodebuild test-without-building -xctestrun "$1" \
  -destination "$dest" -parallel-testing-enabled NO -resultBundlePath "$bundle" \
  "-only-testing:DuoReaderUITests/ShelfAtlasTests/$test_case" \
  2>&1 | tee "$out/open-test.log"
test -s "$out/$clip.mp4"
if [ "$mode" = opening ] || [ "$mode" = inner ]; then
  test -s "$out/opening-events.tsv"
  if [ "$mode" = inner ]; then
    test -s "$out/13-inner-gate.mp4"
    test -s "$out/gate-displays.txt"
    test -s "$out/inner-displays.txt"
    test -s "$out/opening-device.json"
    ditto -c -k --keepParent "$bundle" "$out/Open.xcresult.zip"
  fi
else
  test -s "$out/turns.jsonl"
fi
xcrun xcresulttool get test-results summary --path "$bundle" > "$out/tests.json"
(cd "$out" && shasum -a 256 "$clip.mp4" > SHA256SUMS.txt)
python3 -B - <<'PY'
import json
import os
from pathlib import Path
p=Path('citation-proof')
result=json.loads((p/'tests.json').read_text())
assert result.get('passedTests') == result.get('totalTestCount') == 1
recorded=[x['sha256'] for x in map(json.loads,(p/'clips.jsonl').read_text().splitlines()) if x.get('clip')==os.environ['DUO_CLIP'] and x.get('phase')=='original']
assert recorded == [(p/'SHA256SUMS.txt').read_text().split()[0]]
if os.environ['DUO_OPEN_VERIFY_MODE'] == 'inner':
    import hashlib
    gate = [x['sha256'] for x in map(json.loads, (p/'clips.jsonl').read_text().splitlines())
            if x.get('clip') == '13-inner-gate' and x.get('phase') == 'original']
    assert gate == [hashlib.sha256((p/'13-inner-gate.mp4').read_bytes()).hexdigest()]
elif os.environ['DUO_OPEN_VERIFY_MODE'] == 'paper':
    rows = [json.loads(line) for line in (p/'turns.jsonl').read_text().splitlines()]
    assert len(rows) == 4, rows
    for i, (row, base, target, direction) in enumerate(zip(rows, [0,1,1,2], [1,None,2,1], [1,1,1,-1])):
        assert row['base'] == base and row['target'] == target and not row['spread'], (i, row)
        assert row['printed'] and 0.02 < direction * row['drag'] <= 1, (i, row)
    print('Four real outer-screen releases: forward, rebound, forward, reverse')
elif os.environ['DUO_OPEN_VERIFY_MODE'] == 'stack':
    rows = [json.loads(line) for line in (p/'turns.jsonl').read_text().splitlines()]
    actual = [(r['base'], r['target'], r['spread'], r['printed']) for r in rows]
    expected = [(i, i+1, False, True) for i in range(6)] + [(6, 5, False, True)]
    assert actual == expected, rows
    print('Native folded stack checkpoints: p1, p3, p7, reverse to p6')


PY
