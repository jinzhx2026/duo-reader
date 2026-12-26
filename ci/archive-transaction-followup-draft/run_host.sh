#!/bin/bash
set -euo pipefail
umask 077
here="$(cd "$(dirname "$0")" && pwd -P)"
[[ "$#" == 2 ]]
candidate="$(cd "$1" && pwd -P)"
formal="$(cd "$2" && pwd -P)"
[[ "$candidate" != "$formal" && "$(git -C "$candidate" rev-parse HEAD)" == a57f7ebd8e2a68eb06ad920723eb201a8fb225a3 ]]
pin() { [[ "$(shasum -a 256 "$1" | cut -d' ' -f1)" == "$2" ]]; }
pin "$candidate/DuoReader/ArchiveRecoveryPlan.swift" e7eb4bba593b66d440fd4dd7ea153756126852410b93e208d46eb638270cc43f
pin "$candidate/DuoReader/ArchiveFileCheck.swift" da16708792f6deaa9a0f917ca13d86b0f911ea8850e9bb34274e5c304f75fbbd
pin "$candidate/DuoReader/CollectionStore.swift" da289e27d296b49c819cf2e617f30593a5001e723c9e00aa56db036751548ad4
pin "$candidate/DuoReader/PersonalShelf.swift" c81efd649bb8ae072b12d3f416740c247e23067eee3e7e5ebf5d6e42d9f79f29
pin "$candidate/DuoReaderUITests/DrawerTests.swift" 5b09597bbaacfa6331a6ce3a4d77a9e7acfa372ce986aeaf0508c3cdbdd21935
pin "$candidate/DuoReader/SourcePolicy.swift" 35461b1e43edec67c4a142beb3b5ca9dd3b040f58ba6e32ea8ca7cc9094dcd3f
pin "$formal/ci/archive-integrity-draft/main.swift" 1691de7422bfb9e7dc462bd2ad4734f5ca4289ff5153f3e0fb19e5ce6dff5f25
pin "$formal/ci/archive-transaction-draft/host_extra.swift" 1aa7f23deaf0196c53c5c0aeadf1187fbdba9e41b72b6521dab866154445b2bd
pin "$formal/ci/epub-d09/build_fixture.py" dcdae80bf1058bdafcefed1f9888f700b6af956276eea5d04ec2cf30d9c39567
pin "$formal/ci/docx-sdk273/Harbor.b64" e97fbf04918b4420a8cdf3ccd932e82f0eea7097b977dbdb9d47ae4809efb6fc
[[ "$(xcodebuild -version)" == $'Xcode 27.3\nBuild version 27C47' ]]
tmp="$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/archive-recovery-followup.XXXXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
python3 -B - "$formal" "$tmp" <<'PY'
import sys,base64,hashlib,runpy
from pathlib import Path
repo,root=map(Path,sys.argv[1:])
txt="落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".encode()
epub=runpy.run_path(str(repo/"ci/epub-d09/build_fixture.py"))["build"]()
docx=base64.b64decode((repo/"ci/docx-sdk273/Harbor.b64").read_bytes())
assert hashlib.sha256(txt).hexdigest()=="6d97c23a7da31503ece1749e3d25700cfb6f2b945820502de4eda78330412e17"
assert hashlib.sha256(epub).hexdigest()=="c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a"
assert hashlib.sha256(docx).hexdigest()=="8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2"
for name,raw in (("Harbor.txt",txt),("PocketOrbit.epub",epub),("Harbor.docx",docx)):
    with (root/name).open("xb") as f:f.write(raw)
PY
sdk="$(xcrun --sdk macosx --show-sdk-path)"
# Retain all previous helper/transaction matrix tests against the new actual helper.
sed 's/try ArchiveFileCheck.verify(/_ = try ArchiveFileCheck.verify(/g' "$formal/ci/archive-integrity-draft/main.swift" > "$tmp/main.swift"
cat "$formal/ci/archive-transaction-draft/host_extra.swift" >> "$tmp/main.swift"
xcrun --sdk macosx swiftc -swift-version 5 -sdk "$sdk" "$candidate/DuoReader/ArchiveFileCheck.swift" "$tmp/main.swift" -o "$tmp/check-helper"
"$tmp/check-helper" "$tmp/originals" "$tmp/Harbor.txt" "$tmp/PocketOrbit.epub" "$tmp/Harbor.docx"
# Compile actual model excerpt as used by existing CI; never edit SourcePolicy.
sed '/^@MainActor/,$d' "$candidate/DuoReader/CollectionStore.swift" > "$tmp/Index.swift"
sed -n '/^enum CatalogLanguage:/,/^}/p' "$candidate/DuoReader/SourcePolicy.swift" > "$tmp/CatalogLanguage.swift"
xcrun --sdk macosx swiftc -swift-version 5 -sdk "$sdk" "$tmp/Index.swift" "$tmp/CatalogLanguage.swift" \
  "$candidate/DuoReader/ArchiveFileCheck.swift" "$candidate/DuoReader/ArchiveRecoveryPlan.swift" "$here/ArchivePlanChecks.swift" -o "$tmp/check-plan"
"$tmp/check-plan" "$tmp/transaction" "$tmp/Harbor.txt" "$tmp/PocketOrbit.epub"
