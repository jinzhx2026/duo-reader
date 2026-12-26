# Dormant A03 RTL geometry native host adapter (not activated)

Exact public review parent `816e5a55be785d58fbbc37e69ed9b46c3b039bc6`.
Place these four files at `ci/a03-geometry-host-draft/` for review only.
Product formal baseline `1cede001a6f0767e31b81f4980e47b206ff31c60` tree guard
and clean product path guard; exact committed A03 base, RTL follow-up and
`a03-geometry-native-draft` fixture/test pins checked before preparation.
Generated test exact SHA256
`7348890820a1c117a8c2a39a6497f941e0c4b4a2b0d2482b1129c452c082ddde`.
No existing product candidate, test assertion or native workflow changed.

## Actual capture scope
One exact test case per future native allocation, `phone` or `fold`:

    bash ci/a03-geometry-host-draft/run.sh phone
    # OR fold, in a separate reviewed native run

Use exact Xcode 27.3/27C47, SDK/runtime iOS27.3, iPhone17/iPhone18,3 with one
integrated LCD. Actual XCTest sets landscape orientation, requires the
unscaled synthetic 400/700×360 fixture to fit host and verifies real AX
frames/hittability/anchor. No fallback to scaled viewport, coordinate tap,
Duo hinge command or synthetic sensor claim. Existing reviewed recorder
requires portrait hardware LCD mapping 1206×2622 before and after; actual
landscape capture may or may not preserve encoded dimensions. If encoded
or decoded dimensions differ or rotation changes mapping, fail closed,
review actual native evidence before any dimension contract revision.
No guessed landscape encoding, frame rotation, re-encode or substitute.

The exact committed XCTest receives only existing-style start/end signal
and ACK around each arm, after actual fixture measurement and before actual
first tool action, ending after final actual anchor check. Test case marker
and exact arm timestamps must match original recorder events. Reuse existing
phone selector, exact one `-only-testing` xctest plan and recorder logic,
reviewed HEVC and NV12 decoder changes with honest names `01-ltr`, `02-rtl`.
XCTest suite emits all real AX/state assertions unchanged. No Files import,
source seed, offline screen generation, sensor or physical hinge evidence.
Actual fresh create UUID registered once, boot freshness verified, exact V2
shutdown/delete/initial complete inventory absence required before strict
original sample ledger. No retry/relabel if cleanup fails. Original sample
verifier reused unchanged via A03-only case/name constants in isolated process:
strict one passed XCTest, runtime/device/display identity, original clip
handshake, native decoded rows bound to all encoded HEVC samples, no missing/
duplicate samples, exact dimensions, SHA and pre-seal only. Actual source
contract plus original footage review still required; metadata alone not UI.

## Deliberately separate receipt wiring
Existing D09-1 sealer/receiver only permits `01-export.mp4`, `02-import.mp4`
and D09 Files case identities. Do NOT relabel this into D09 or change shared
allowlist. Proposed distinct A03 exact members: `01-ltr.mp4`, `02-rtl.mp4`,
`run.log`, `toolchain.txt`, `phone.json`, `displays.txt`, `clips.jsonl`,
`checks.json`, `summary.json`, `pts.txt`, manifest. Future reviewed wrapper
must use existing public v3 recipient and streaming regular single-link
bounded exact inventory with distinct `A03-GEO-1` manifest, exact workflow
parent/activation SHA, run/case/experiment/generated test digest, native
outcome and original gate binding; receiver must independently authenticate
ciphertext, verify full manifest and run same A03 original verification on
extracted private bytes, then review direct original videos. Current adapter
only performs pre-seal original gate and rejects any old manifest; no
transport, no receipt-kind registration, no workflow activation. Do not run
until reviewed receiver/packer integration and one native slot are available.
Failure remains encrypted private diagnostic when future wrapper is added;
never raw public logs, clips, xcresult or key. Existing free shared native
concurrency and host username/toolchain setup are required outside this draft.

Offline `python3 -B test_capture.py <complete-local-repo> -v`: five tests
passed including fresh exact clone+real ordered preparation, exact generated
source and recorder change scope, arm/case/timing negatives, actual unchanged
original sample verifier with synthetic metadata (not media or native pass),
cleanup/case/dimension/omitted PTS/old manifest/arm mismatch negatives, Bash
syntax. No Swift/Xcode/native device run, no push/activation.
