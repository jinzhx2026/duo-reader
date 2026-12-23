#!/bin/bash
set -euo pipefail
brew install xcodegen
sim() { xcrun simctl "$1" "$DUO_UDID" "${@:2}"; }
args=(-destination "platform=iOS Simulator,id=$DUO_UDID" -configuration Debug IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- DUO_HINGE_FLAG="$DUO_HINGE_FLAG")
(
 cd ci/Donor
 xcodegen generate
 xcodebuild build -quiet -scheme OrbitCourier -project OrbitCourier.xcodeproj -derivedDataPath donor-build "${args[@]}"
 sim install donor-build/Build/Products/Debug-iphonesimulator/OrbitCourier.app
 sim launch com.jin.orbitcourier
)
src="$(sim get_app_container com.jin.orbitcourier data)/Documents/OrbitHarbor.txt"
for n in {1..30}; do if test -s "$src"; then break; fi; sleep 1; done
printf '落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n' > "$RUNNER_TEMP/expected.txt"
cmp "$src" "$RUNNER_TEMP/expected.txt"
sha=$(shasum -a 256 "$src" | cut -d' ' -f1)
echo "DONOR verified OrbitHarbor.txt $sha"
xcodegen generate
xcodebuild build -quiet -scheme DuoReader -project DuoReader.xcodeproj -derivedDataPath build "${args[@]}"
check_copy() {
 local container
 container=$(sim get_app_container com.jin.duoreader data) || return 1
 cmp "$RUNNER_TEMP/expected.txt" "$container/Library/Application Support/Collection/$sha.txt" || return 1
 echo "FILES exact copy $sha"
}
trap 'check_copy || echo "No verified copy"' EXIT
python3 -B ci/record_citation.py xcodebuild test -scheme DuoReader -project DuoReader.xcodeproj -derivedDataPath build "${args[@]}" -parallel-testing-enabled NO -only-testing:DuoReaderUITests/Files273Tests/testProvider
trap - EXIT
check_copy
