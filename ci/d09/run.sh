#!/bin/bash
set -euo pipefail
out=citation-proof
mkdir -m 700 "$out"
exec >"$out/run.log" 2>&1
python3 -I -B ci/d09/d09.py prepare
xcodebuild -version > "$out/toolchain.txt"
xcrun --sdk iphonesimulator --show-sdk-version >> "$out/toolchain.txt"
PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)
export PHONE_UDID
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
xcrun simctl boot "$PHONE_UDID" || true
xcrun simctl bootstatus "$PHONE_UDID" -b
test "$(xcrun simctl getenv "$PHONE_UDID" SIMULATOR_RUNTIME_VERSION)" = 27.3
test "$(xcrun simctl getenv "$PHONE_UDID" SIMULATOR_MODEL_IDENTIFIER)" = iPhone18,3
xcrun simctl install "$PHONE_UDID" ci/d09/Donor/donor-build/Build/Products/Debug-iphonesimulator/OrbitCourier.app
set -- build/Build/Products/DuoReader*.xctestrun
test "$#" = 1 && test -f "$1" || exit 1
rc=0
python3 -I -B ci/d09/d09.py record "$1" || rc=1
python3 -I -B ci/d09/d09.py collect || rc=1
xcrun xcresulttool get test-results summary --path "$out/Phone.xcresult" > "$out/summary.json" || rc=1
test "$rc" = 0
xcrun swift ci/phone_decode.swift > "$out/pts.txt"
python3 -I -B ci/d09/d09.py validate
