#!/bin/bash
set -euo pipefail
umask 077
here="$(cd "$(dirname "$0")" && pwd)"
# Run only in isolated checkout with archive-transaction.patch already applied.
[[ "$(git rev-parse HEAD)" = a57f7ebd8e2a68eb06ad920723eb201a8fb225a3 ]]
[[ "$(shasum -a 256 DuoReader/ArchiveFileCheck.swift | cut -d' ' -f1)" = 3ef0efb83912ff0f6d561bca55cf38ae7f675434bf4806a59066579961c132e7 ]]
[[ "$(xcodebuild -version)" = $'Xcode 27.3\nBuild version 27C47' ]]
tmp="$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/archive-transaction-host.XXXXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
python3 -B - "$tmp" <<'PY'
import sys,base64,hashlib
from pathlib import Path
sys.path.insert(0,"ci/epub-d09")
from build_fixture import build
root=Path(sys.argv[1])
txt="落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".encode()
docx=base64.b64decode(Path("ci/docx-sdk273/Harbor.b64").read_bytes())
assert hashlib.sha256(txt).hexdigest()=="6d97c23a7da31503ece1749e3d25700cfb6f2b945820502de4eda78330412e17"
assert hashlib.sha256(docx).hexdigest()=="8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2"
for name,raw in (("Harbor.txt",txt),("PocketOrbit.epub",build()),("Harbor.docx",docx)):
    with (root/name).open("xb") as f:f.write(raw)
PY
sed 's/try ArchiveFileCheck.verify(/_ = try ArchiveFileCheck.verify(/g' ci/archive-integrity-draft/main.swift > "$tmp/main.swift"
cat "$here/host_extra.swift" >> "$tmp/main.swift"
xcrun --sdk macosx swiftc -sdk "$(xcrun --sdk macosx --show-sdk-path)" DuoReader/ArchiveFileCheck.swift "$tmp/main.swift" -o "$tmp/check"
"$tmp/check" "$tmp/originals" "$tmp/Harbor.txt" "$tmp/PocketOrbit.epub" "$tmp/Harbor.docx"
