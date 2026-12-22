#!/bin/bash
set -euo pipefail
export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
test -d "$DEVELOPER_DIR" || { echo "::error::Xcode 27.3 required"; exit 1; }
xcodebuild -version | grep -Fx 'Xcode 27.3'
test "$(xcrun --sdk iphonesimulator --show-sdk-version)" = 27.3
echo "DEVELOPER_DIR=$DEVELOPER_DIR" >> "$GITHUB_ENV"
xcodebuild -version
xcrun swiftc -version
# The compiler shim can be present before the Metal component is mounted.
if ! xcrun --sdk iphonesimulator metal --version >/dev/null 2>&1; then
    echo 'Preparing missing Metal compiler for the page renderer'
    xcodebuild -downloadComponent MetalToolchain
fi
xcrun --sdk iphonesimulator --show-sdk-version
xcrun simctl list runtimes
xcrun simctl help 2>&1 | grep -Ei 'hinge|fold|posture' || true
cat > "$RUNNER_TEMP/HingeProbe.swift" <<'SWIFT'
import XCTest
import XCUIAutomation
@MainActor func setPose() {
    XCUIDevice.shared.hinge?.angle = .pi / 2
}
SWIFT
sdk=$(xcrun --sdk iphonesimulator --show-sdk-path)
dev=$(xcrun --sdk iphonesimulator --show-sdk-platform-path)/Developer
probe_hinge() {
    xcrun swiftc -typecheck -target "arm64-apple-ios${1}-simulator" -sdk "$sdk" \
        -F "$dev/Library/Frameworks" -I "$dev/usr/lib" "$RUNNER_TEMP/HingeProbe.swift"
}

probe_hinge 27.3
echo "HINGE_TEST_MIN=27.3" >> "$GITHUB_ENV"
echo "DUO_HINGE_FLAG=HAS_XCUI_HINGE" >> "$GITHUB_ENV"
# A failure to create a device on an installed runtime is not a missing runtime.
runtime=$(xcrun simctl list runtimes -j | python3 -c 'import json,sys;print("present" if any(r.get("version")=="27.3" and r.get("identifier")=="com.apple.CoreSimulator.SimRuntime.iOS-27-3" and r.get("isAvailable") for r in json.load(sys.stdin)["runtimes"]) else "missing")')
echo "iOS 27.3 runtime: $runtime"
if [[ "$runtime" == missing ]]; then
    xcodebuild -downloadPlatform iOS -buildVersion 27.3
    xcrun simctl list runtimes
fi
python3 ci/select_simulator.py
