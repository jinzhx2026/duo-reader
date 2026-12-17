#!/bin/bash
# Prefer the public hinge setter only with a matching Duo runtime.
set -euo pipefail
ls -d /Applications/Xcode*.app
export DEVELOPER_DIR=/Applications/Xcode_27.2.app/Contents/Developer
if [[ -d /Applications/Xcode_27.3.app/Contents/Developer ]]; then
    export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
elif [[ "${HINGE_REQUIRED:-0}" == 1 ]]; then
    echo "::error::This runner lacks Xcode 27.3. Cannot exercise XCUIHinge."
    exit 1
fi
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

# The test framework ships with Xcode. Ask the compiler which OS it supports
# independently of which Duo runtimes happen to be preinstalled.
if [[ "$DEVELOPER_DIR" != *Xcode_27.3* ]]; then
    echo '::warning::Xcode 27.2: testing the SwiftUI hinge callback only.'
    exit 0
fi
minimum=27.1
if ! probe_hinge 27.1; then
    minimum=27.2
    if ! probe_hinge 27.2; then
        minimum=27.3
        probe_hinge 27.3
    fi
fi
echo "XCUI hinge setter available from test target $minimum"
find_duo_runtime() {
    xcrun simctl list devices available -j | python3 -c 'import json,sys
runtimes=json.load(sys.stdin)["devices"]
print(next((r for r in sorted(runtimes, reverse=True)
            if r.startswith("com.apple.CoreSimulator.SimRuntime.iOS-27-3")
            and any(d["name"]=="iPhone Duo" for d in runtimes[r])), ""))'
}
# Xcode 27.3 links XCUIHinge for older deployments, but iOS 27.2 rejects angle reads (#190).
runtime=$(find_duo_runtime)
if [[ -z "$runtime" && "${HINGE_REQUIRED:-0}" == 1 ]]; then
    xcodebuild -downloadPlatform iOS -buildVersion 27.3
    xcrun simctl list runtimes
    runtime=$(find_duo_runtime)
    if [[ -z "$runtime" ]]; then
        # A newly installed runtime may not have created any devices yet.
        for identifier in $(xcrun simctl list runtimes -j | python3 -c 'import json,sys
for r in json.load(sys.stdin)["runtimes"]:
    if r.get("isAvailable") and r["identifier"].startswith("com.apple.CoreSimulator.SimRuntime.iOS-27-3"):
        print(r["identifier"])'); do
            if xcrun simctl create "iPhone Duo" "iPhone Duo" "$identifier"; then
                runtime=$(find_duo_runtime)
                break
            fi
        done
    fi
fi
if [[ -z "$runtime" ]]; then
    if [[ "${HINGE_REQUIRED:-0}" == 1 ]]; then
        echo '::error::No compatible iOS 27.3 Duo simulator'
        exit 1
    fi
    echo '::warning::No compatible Duo runtime. Checking hinge callback only.'
    exit 0
fi
if [[ -n "$runtime" ]]; then echo "DUO_RUNTIME=$runtime" >> "$GITHUB_ENV"; fi
if [[ "$minimum" != 27.1 ]]; then echo "HINGE_TEST_MIN=$minimum" >> "$GITHUB_ENV"; fi
echo "DUO_HINGE_FLAG=HAS_XCUI_HINGE" >> "$GITHUB_ENV"
