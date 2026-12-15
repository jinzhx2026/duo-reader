#!/bin/bash
# Apple documents XCUIDevice.hinge, but some 27.x XCTest distributions omit it.
# Compile the exact public API against each installed Duo-capable simulator SDK.
set -euo pipefail
cat > "$RUNNER_TEMP/HingeProbe.swift" <<'SWIFT'
import XCTest
import XCUIAutomation
@MainActor func setPose() {
    XCUIDevice.shared.hinge?.angle = .pi / 2
}
SWIFT
seen="|"
for app in /Applications/Xcode_27.1.app /Applications/Xcode_27.*.app /Applications/Xcode.app; do
    [[ -d "$app" ]] || continue
    export DEVELOPER_DIR="$app/Contents/Developer"
    sdk=$(xcrun --sdk iphonesimulator --show-sdk-path)
    # Several runner aliases can resolve to the same physical developer directory.
    [[ $sdk != *Simulator27.0.sdk && "$seen" != *"|$sdk|"* ]] || continue
    seen="$seen$sdk|"
    dev=$(xcrun --sdk iphonesimulator --show-sdk-platform-path)/Developer
    echo "Checking $sdk"
    if xcrun swiftc -typecheck -target arm64-apple-ios27.1-simulator -sdk "$sdk" \
        -F "$dev/Library/Frameworks" -I "$dev/usr/lib" "$RUNNER_TEMP/HingeProbe.swift" \
        2>"$RUNNER_TEMP/hinge.log"; then
        echo "DEVELOPER_DIR=$DEVELOPER_DIR" >> "$GITHUB_ENV"
        echo "DUO_HINGE_FLAG=HAS_XCUI_HINGE" >> "$GITHUB_ENV"
        xcodebuild -version
        exit 0
    fi
    grep -m 1 'error:' "$RUNNER_TEMP/hinge.log" | sed 's/^.*error: /Probe unavailable — /' || head -n 3 "$RUNNER_TEMP/hinge.log"
done
export DEVELOPER_DIR=/Applications/Xcode_27.1.app/Contents/Developer
echo "DEVELOPER_DIR=$DEVELOPER_DIR" >> "$GITHUB_ENV"
xcodebuild -version
echo "::warning::XCUIHinge not available. Active inner screen and half-open tests remain unverified."
echo "⚠️ 当前 SDK 缺少铰链自动化接口。外屏会记录应用收到的姿态，模拟布局独立核验，实际展开和半折未验收。" >> "$GITHUB_STEP_SUMMARY"
