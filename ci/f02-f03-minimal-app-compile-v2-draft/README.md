# F02/F03 minimal App/Share/XCT compile-only V2 Metal observation

Actual authenticated run52075026391, activation
380c9279ce78fbba899494cd7942c79bf095ea46/tree63fab4977a5052c52a71ff3d5a38d48f56416a45
blocked after exact source/toolchain, before any app compile.
metal-probe rc1, stdout empty, stderr exactly 124 bytes including newline:

    error: error: cannot execute tool 'metal' due to missing Metal Toolchain; use: xcodebuild -downloadComponent MetalToolchain

Old exact V4 classifier returned unknown, therefore no install/compile.
Prior actual V1 receipt stays blocked. No inferred product compile failure.
This distinct source recovery reuses the already reviewed exact V5 adapter
which recognizes this actual repeated error prefix only in its exact
empty-stdout form; used successfully by actual A03 toolchain setup before
its unrelated boot failure. All existing single-prefix old V4 accepted
patterns unchanged. Unknown prefix, nonempty stdout, missing newline,
additional text, wrong exit or postprobe failure continue to block.
One official conditional MetalToolchain download only, exact existing
540s install and 45s probe/postprobe, subsequent existing probe compile
and link once. No new retry/timeout, SDK, XcodeGen, app build, source
or test change; no simulator/UI action or old host fixture repeat.

Exact prior runner package f76f7c89994735febd62e50c5e13002ef4989e37 /
treec488fdf5c6a222c56327e50877abdd441b8b114c. Existing scope and source
candidate remain exact two paths, same map2ea7d322..., compile-only
73App/2Share/16XCTest full actual filelists and generated/binary audits.
V2 invocation differs from old only distinct schema
F02-F03-MINIMAL-APP-COMPILE-2; receipt exact tracked folder identity
changes accordingly; sender and independent receiver share same exact
V5 classifier. No complete result unless all original exact phases
and Metal readiness/compile/link pass. Prior V1 receipts are rejected
under V2 schema and remain red. Existing bounded private ciphertext-only
transfer/receiver authentication retained for future separate outer.

Offline:
    umask 077
    env -u PYTHONPATH python3 -B ci/f02-f03-minimal-app-compile-v2-draft/test_execution.py "$PWD" -q
Actual source reconstruction and synthetic complete/blocked ledger,
full list/metadata negatives plus exact observed repeated prefix and
unknown variants/install/postprobe/duplicate/no old schema regression.
No Xcode, Swift, Metal, simulator, real receipt/key access, push or native.
