#!/bin/bash
# Prefer the public hinge setter only with a matching Duo runtime.
set -euo pipefail
ls -d /Applications/Xcode*.app
export DEVELOPER_DIR=/Applications/Xcode_27.2.app/Contents/Developer
for candidate in /Applications/Xcode_27.3{,.0}.app/Contents/Developer; do
    [[ -d "$candidate" ]] || continue
    runtime=$(DEVELOPER_DIR="$candidate" xcrun simctl list devices available -j |
        python3 -c 'import json,sys
print(next((r for r,devices in json.load(sys.stdin)["devices"].items()
            if r.startswith("com.apple.CoreSimulator.SimRuntime.iOS-27-3-")
            and any(d["name"]=="iPhone Duo" for d in devices)), ""))')
    if [[ -n "$runtime" ]]; then
        export DEVELOPER_DIR="$candidate"
        echo "DUO_RUNTIME=$runtime" >> "$GITHUB_ENV"
        break
    fi
done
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
@available(iOS 27.3, *)
@MainActor func setPose() {
    XCUIDevice.shared.hinge?.angle = .pi / 2
}
SWIFT
sdk=$(xcrun --sdk iphonesimulator --show-sdk-path)
dev=$(xcrun --sdk iphonesimulator --show-sdk-platform-path)/Developer
if xcrun swiftc -typecheck -target arm64-apple-ios27.1-simulator -sdk "$sdk" \
    -F "$dev/Library/Frameworks" -I "$dev/usr/lib" "$RUNNER_TEMP/HingeProbe.swift" \
    2>"$RUNNER_TEMP/hinge.log"; then
    echo "DUO_HINGE_FLAG=HAS_XCUI_HINGE" >> "$GITHUB_ENV"
    echo 'XCUI hinge setter available'
else
    if [[ "$DEVELOPER_DIR" == *Xcode_27.3* ]]; then
        cat "$RUNNER_TEMP/hinge.log"
        exit 1
    fi
    head -n 5 "$RUNNER_TEMP/hinge.log"
    echo '::warning::No automated hinge setter. A layout fixture is not an unfolded device.'
fi
