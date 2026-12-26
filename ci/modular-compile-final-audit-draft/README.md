# Dormant exact generated-plist / final source audit

Real run 51965052189 passed all six module Swift fixtures and shared reader.
Real run 51966622768 passed corrected collection compile and original model
assertions plus local catalog URL shape (no network validation).
Real run 51969047516 passed host toolchain and APP-COMPILE (xcodebuild exit
zero) and reached final source gate after binary/compiler-input checks;
final product change scope failed. Exact offending paths were not captured.
This candidate repeats one real app compile for final audit, not fixtures
or UI. It never calls a test action, app install, IPA or native receipt.
No production source changes.

Original strict prebuild candidate gate unchanged. Immediately after exact
pinned XcodeGen 2.46.0 generation, and after sole xcodebuild build-for-testing
plus existing binary/compiler-list checks, confirm tracked product changes
and all 16 candidate hashes/modes exactly. Only two expected additional
untracked product paths, each ordinary single-link XML file, exact nested
values/types from original pinned project.yml plus the standard XcodeGen
2.46.0 defaults, referenced in generated project. Their raw hashes must
remain stable pre/post compile. No file deletion, no broad Config exclusion.
No unexpected path or semantic change accepted. Encrypted-only diagnostic
reports relative missing/unexpected paths, bounded plist differences and
generated plist hashes; public output only stage labels.

Exact public generator behavior independently reviewed:
https://raw.githubusercontent.com/yonaskolb/XcodeGen/2.46.0/Sources/XcodeGenKit/InfoPlistGenerator.swift
https://raw.githubusercontent.com/yonaskolb/XcodeGen/2.46.0/Sources/XcodeGenKit/FileWriter.swift
Original downloaded archive SHA remains pinned in existing compile helper.

Save as ci/modular-compile-final-audit-draft, commit dormant files, then
generate against actual current parent with complete history:
    python3 -B ci/modular-compile-final-audit-draft/build_wiring.py --parent "$parent" --out "$out"
    python3 -B ci/modular-compile-final-audit-draft/test_wiring.py --parent "$parent" --wired "$out"

Output only .github/workflows/duo-six-module-final-audit.yml.
Exact trigger:
    Compile six frozen modules with strict generated plist audit [duo-six-module-final-audit]
New final marker: FOLLOWUP_FINAL_SCOPE_AND_APP_COMPILE_ONLY OK.
Offline tests do not establish actual XcodeGen plist bytes or a native compile.
