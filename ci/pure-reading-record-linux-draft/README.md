# Distinct pure Foundation reading-record fixture lane — dormant source preparation

Frozen public formal 09e6ea4072ea79492c0bd45dd11b9e6de14fecc9. Prior independent **public** owner workflow 0236fec0055b26f50ada55a395c1cdf33b0a2020 in jinzhx2026/duo-cloud-ci, blob4f4152da65d5719b032d9396f4ca908fc2c5a20f, run 52444059113 completed successfully and owner report says Swift6.4.3 Linux Foundation PDF lexical 30/30. That is PDF-only historical evidence, not the current reading-record tests. This package creates no workflow, no dispatch, no provider/secret/artifact access, no signing or actual compiler target. It is not a workaround for unresolved signed simulator authorization.

## Actual source set
Exactly five Foundation-only Swift sources and one JSON fixture. ReadingWindow.swift df846447 and ReaderLayout.swift4672ad29 (conditional CoreGraphics, already actual Linux compiled in the separate PDF lane); ReadingRecord.swift current exact typed post de600115 (two pure private note edit/delete methods; no UI); StrictReadingRecordJSON.swift current exact helper fd27fa19 (base823f079→PDF sidecar229c15a2→strict graph/private-read fd27fa19, the **test does not call PDF**); original unchanged StrictReadingRecordJSONFixtures.swift60299300 and fixtures.json6f90b85f. 56 prior exact malformed/legacy/Unicode/schema fixtures (9 admit, 47 reject) plus original actual synthesized Codable modern record round-trip = 57. No weakening, no model, no repeated PDF 30. Strict helper's private-only compatibility path is present in exact final source but this test exercises strict primary admission, not additional private-only projection behavior. Not app persistence/UserDefaults/SwiftUI/UIKit/PDFKit, source provenance, renderer or physical device testing.

Actual V8 independent exact 12 Git source/recipe pins and forward/inverse input reconstruction verified; owner workflow bytes separately pinned. Run the Python source-preparer in an authorized disposable checkout (public bytes only, owner workflow exact file provided separately, no network in preparer):
```sh
python3 prepare.py <frozen-checkout> <public-owner-workflow.yml> <fresh-external-output-dir>
python3 test_prepare.py <frozen-checkout> <public-owner-workflow.yml>
```
Actual temp staging + six refusal tests prepared, not executed here. The preparer only emits the 6 explicit files, fresh external directory, exact hashes and rejects changed input/owner or existing output. No actual app files, workflows or hidden fixture stubs.

## Future actual compile — only separately approved scoped pure Foundation lane
Owner reference image pinned docker.io/library/swift@sha256:dea1cda968f50709f8a40d68efc84248c2402a12ec03bf2b0ca76cbafc939a39, x86_64 linux, Swift6.4.3. Do not fetch/run or dispatch based solely on this document. If separately authorized, stage exact public sources first, verify exact compiler/toolchain in pre-existing qualified pure environment, never mount user files or credentials; use same read-only/no-network/nonroot container isolation as the actual reference. Example inert command with output directory set to verified stage:
```sh
image='docker.io/library/swift@sha256:dea1cda968f50709f8a40d68efc84248c2402a12ec03bf2b0ca76cbafc939a39'
timeout 175s docker run --rm -i --pull=never --network=none --read-only --cap-drop=ALL \\
  --security-opt=no-new-privileges --user "$(id -u):$(id -g)" \\
  --tmpfs /tmp:rw,exec,nosuid,nodev,mode=1777,size=512m \\
  --mount "type=bind,src=$verified_stage,dst=/fixtures,readonly" --workdir /fixtures \\
  -e HOME=/tmp -e CLANG_MODULE_CACHE_PATH=/tmp/module-cache "$image" /bin/bash -se <<'SWIFT'
set -euo pipefail
test "$(uname -m)" = x86_64
swiftc --version > /tmp/toolchain
grep -Eq 'Swift version 6\\.4\\.3([[:space:]]|$)' /tmp/toolchain
grep -Eq '^Target: x86_64-.*linux' /tmp/toolchain
timeout 120s swiftc -swift-version 5 -parse-as-library ReadingWindow.swift ReaderLayout.swift ReadingRecord.swift StrictReadingRecordJSON.swift StrictReadingRecordJSONFixtures.swift -o /tmp/strict-record-fixtures
timeout 25s /tmp/strict-record-fixtures fixtures.json > /tmp/fixture.log
test "$(cat /tmp/fixture.log)" = '56 exact JSON fixtures + 1 current Codable round-trip passed'
printf 'PURE_READING_RECORD_JSON count=57 scope=FOUNDATION_ONLY result=PASS\n'
SWIFT
```
No execution performed. Only actual exit success, exact compiler identity/source pins and exact marker may count as real Foundation 57. Never relabel PDF 30 or model checks as Swift record acceptance. Mac/native, real persisted store, source-specific note/visit/cold reopen, iOS/physical Duo separately required.
