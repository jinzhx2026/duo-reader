#!/bin/bash
set -euo pipefail
python3 -B ci/test_duo_pose.py
id=com.jin.DuoMotionCheck
app="$RUNNER_TEMP/Probe.app"
mkdir -p "$app"
sdk=$(xcrun --sdk iphonesimulator --show-sdk-path)
test "$(xcrun --sdk iphonesimulator --show-sdk-version)" = 27.3
grep -in 'deviceMotionBody' "$sdk"/System/Library/Frameworks/CoreMotion.framework/Headers/CMMotionManager.h || true
xcrun swiftc -parse-as-library -sdk "$sdk" -target arm64-apple-ios27.3-simulator ci/MotionProbe.swift -o "$app/Probe"
p="$app/Info.plist"
plutil -create xml1 "$p"
for pair in CFBundleIdentifier=$id CFBundleExecutable=Probe CFBundleName=Probe CFBundlePackageType=APPL CFBundleVersion=1 CFBundleShortVersionString=1.0 MinimumOSVersion=27.3; do
  plutil -insert "${pair%%=*}" -string "${pair#*=}" "$p"
done
plutil -insert UILaunchScreen -dictionary "$p"
plutil -insert UIApplicationSceneManifest -dictionary "$p"
plutil -insert NSMotionUsageDescription -string "Check simulator motion availability" "$p"
codesign --force --sign - "$app"
sim() { xcrun simctl "$1" "$DUO_UDID" "${@:2}"; }
sim boot || true
sim bootstatus -b
version=$(sim getenv SIMULATOR_RUNTIME_VERSION)
model=$(sim getenv SIMULATOR_MODEL_IDENTIFIER)
echo "Booted iOS $version model $model"
test "$version" = 27.3
test "$model" = "$EXPECTED_MODEL"
sim install "$app"
file="$(sim get_app_container "$id" data)/Documents/result.txt"
test ! -e "$file"
sim launch "$id"
for n in {1..30}; do
  if test -s "$file"; then
    cat "$file"; echo
    grep -q 'gate=passed .*cleared=true' "$file"
    exit 0
  fi
  sleep 1
done
echo "::error::No probe response"
exit 1
