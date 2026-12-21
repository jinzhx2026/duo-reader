#!/bin/bash
set -euo pipefail
python3 -B ci/check_roadmap.py
id=com.jin.DuoIndexCheck
app="$RUNNER_TEMP/Probe.app"
mkdir -p "$app"
sdk=$(xcrun --sdk iphonesimulator --show-sdk-path)
test "$(xcrun --sdk iphonesimulator --show-sdk-version)" = 27.3
sources=(DuoReader/PassageIndex.swift ci/IndexProbe.swift)
if [[ "${REVIEW_ONLY:-false}" == true ]]; then sources=(ci/CitationReview.swift ci/ReviewProbe.swift); fi
xcrun swiftc -parse-as-library -sdk "$sdk" -target arm64-apple-ios27.3-simulator "${sources[@]}" -lsqlite3 -o "$app/Probe"
p="$app/Info.plist"
plutil -create xml1 "$p"
for pair in CFBundleIdentifier=$id CFBundleExecutable=Probe CFBundleName=Probe CFBundlePackageType=APPL CFBundleVersion=1 CFBundleShortVersionString=1.0 MinimumOSVersion=27.3; do
  plutil -insert "${pair%%=*}" -string "${pair#*=}" "$p"
done
plutil -insert UILaunchScreen -dictionary "$p"
plutil -insert UIApplicationSceneManifest -dictionary "$p"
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
base="$(sim get_app_container "$id" data)/Documents"
for phase in seed verify; do
  file="$base/$phase.txt"
  test ! -e "$file"
  sim launch "$id" "-$phase"
  for n in {1..60}; do
    if test -s "$file"; then break; fi
    sleep 1
  done
  cat "$file"; echo
  grep -q '^PASS pid=' "$file"
  sim terminate "$id"
done
grep -q 'verify=false' "$base/seed.txt"
grep -q 'verify=true' "$base/verify.txt"
test "$(cut -d' ' -f2 "$base/seed.txt")" != "$(cut -d' ' -f2 "$base/verify.txt")"
if [[ "${REVIEW_ONLY:-false}" == true ]]; then
  echo 'F04 PASS glossary candidates, evidence, default pending, repeat confirmation, restart, stale, missing, revoke'
  exit 0
fi
echo 'F03 PASS restart, 48+2, literal offsets, remove, restore, rollback, revision, dedup'
