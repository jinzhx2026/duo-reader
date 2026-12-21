#!/bin/bash
set -euo pipefail
id=com.jin.duoreader
sim() { xcrun simctl "$1" "$DUO_UDID" "${@:2}"; }
base="$(sim get_app_container "$id" data)/Documents"
db="$base/../Library/Application Support/IsolatedF03/PassageCache/index.sqlite"
test ! -e "$base/seed.txt"
sim launch "$id" -storeProbe -seed
for n in {1..120}; do
  if test -s "$base/seed.txt"; then break; fi
  sleep 1
done
cat "$base/seed.txt"; echo
grep -q '^PASS .*prepared=169' "$base/seed.txt"
sim terminate "$id"
test ! -e "$db"
collect_hall() {
  base="$(sim get_app_container "$id" data)/Documents"
  grep '^F03GRID ' "$RUNNER_TEMP/hall.log" >citation-proof/grid.txt || true
  for file in cold.tsv warm.tsv cold.worker warm.worker; do
    if test -s "$base/$file"; then
      cp "$base/$file" citation-proof/
      echo "F03 $file"
      cat "$base/$file"; echo
    fi
  done
  python3 - <<'PY'
from pathlib import Path
import json
pids = {p.read_text().split()[0] for p in Path("citation-proof").glob("*.tsv") if p.stat().st_size}
for path in (Path.home() / "Library/Logs/DiagnosticReports").glob("DuoReader*.ips"):
    try:
        report = json.loads(path.read_text().split("\n", 1)[1])
        if str(report.get("pid")) in pids:
            reason = report.get("termination", {})
            print("F03 EXIT", report["pid"], report.get("captureTime"), reason.get("namespace"), reason.get("code"))
    except (ValueError, IndexError):
        pass
PY
}
trap collect_hall EXIT
xcodebuild test -project DuoReader.xcodeproj -scheme DuoReader \
  -destination "platform=iOS Simulator,id=$DUO_UDID" -configuration Debug \
  -derivedDataPath build -parallel-testing-enabled NO \
  -only-testing:DuoReaderUITests/LargeHallTests/testLargeHall \
  IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- \
  DUO_HINGE_FLAG="$DUO_HINGE_FLAG" | tee "$RUNNER_TEMP/hall.log"
grep '^F03GRID ' "$RUNNER_TEMP/hall.log" >citation-proof/grid.txt
base="$(sim get_app_container "$id" data)/Documents"
db="$base/../Library/Application Support/IsolatedF03/PassageCache/index.sqlite"
test "$(sqlite3 -readonly "$db" 'SELECT COUNT(DISTINCT book),COUNT(*) FROM passages;')" = '169|21632'
