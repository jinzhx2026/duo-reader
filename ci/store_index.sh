#!/bin/bash
set -euo pipefail
python3 -B ci/check_roadmap.py
# Instrument only this disposable CI checkout. The production parser and store
# remain in use. No probe source is part of the ordinary application target.
python3 -B - <<'PY'
from pathlib import Path
def inject(name, needle, replacement):
    path=Path("DuoReader",name+".swift")
    src=path.read_text()
    assert src.count(needle)==1,needle
    path.write_text(src.replace(needle,replacement))
inject("DuoReaderApp",'if ProcessInfo.processInfo.arguments.contains("-staticFacingPages") {',
       'if ProcessInfo.processInfo.arguments.contains("-storeProbe") { Text("F03").task { await collection.checkPassageLifecycle() } } else if ProcessInfo.processInfo.arguments.contains("-staticFacingPages") {')
inject("CollectionStore",'private let root: URL = {','''private let root: URL = {
        if ProcessInfo.processInfo.arguments.contains("-storeProbe") {
            return URL.applicationSupportDirectory.appendingPathComponent("IsolatedF03")
        }''')
with open("DuoReader/CollectionStore.swift","a") as f:
    f.write(Path("ci/StoreProbe.swift").read_text())
inject("CollectionPassages",'// CollectionStore cancels', '''let hold = root.appendingPathComponent("hold")
                    if fm.fileExists(atPath: hold.path) {
                        try Data().write(to: root.appendingPathComponent("paused"))
                        let until = Date().addingTimeInterval(15)
                        while fm.fileExists(atPath: hold.path) && Date() < until {
                            Thread.sleep(forTimeInterval: 0.02)
                        }
                    }
                    // CollectionStore cancels''')
inject("CollectionPassages",'try index.replace(book:', '''if Task.isCancelled {
                        try Data().write(to: root.appendingPathComponent("late-write"))
                    }
                    try index.replace(book:''')
PY
brew install xcodegen
xcodegen generate
xcodebuild build -quiet -project DuoReader.xcodeproj -scheme DuoReader \
  -destination "platform=iOS Simulator,id=$DUO_UDID" -configuration Debug \
  -derivedDataPath build IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- \
  DUO_HINGE_FLAG="$DUO_HINGE_FLAG"
id=com.jin.duoreader
app=build/Build/Products/Debug-iphonesimulator/DuoReader.app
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
  sim launch "$id" -storeProbe "-$phase"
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
echo 'F03 STORE PASS 44 paragraphs, delayed cancel, archive, identical reimport, restore, missing file, restart repair, sentinel keys, empty vs failed, live same-size replacement, stale rejection, retry mismatch and repair'
