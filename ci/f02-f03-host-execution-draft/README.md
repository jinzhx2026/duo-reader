# F02/F03 exact new Apple-host regressions and private receipt (dormant)

Fixture freeze4d5bac7f6c75ddf61701675e82fcaa239083fc8f/tree796853680072cd3f6e0c52d3cfd2c5c3a736424c; fixes freeze953fba5e9af4a768ce534b425882782e0fc56a31/treec6c9c48d16f0ab8a8ab8d49e3510599ad6a2b0ac. Separate new execution and receiver; outer binder independent. No product edit, benchmark rerun, actual host activation or app/simulator workflow.

Source stage exact formal two files, actual36 lifecycle/FTS postimages, cold-count source freeze and both new exact patches. Both order and reverse verified in a fresh disjoint tree. Legacy cold-count worker37688dbd42b91c09c7a8f405fcb760badcbdb0bb7471ace3219bc28f2f2f3e68/index8ecb9882b44ecec8c7380e7820c614e1a8e4c5ff2323f44433c1c957a1f9813d; combined workerb0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174/index1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a. Full exact refs, product and fixture pins in invoke.py.

Actual execution arm64 Darwin, fixed DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer, exact Xcode27.3/27C47, actual selected macOS SDK path/version, Apple arm64 Swift version. Three separately compiled distinct arm64 binaries:
1. Exact legacy cold-count worker plus F02 fixture, -O -D F02_SNAPSHOT_MAIN, run --legacy-counterexample, require F02_EXACT_LEGACY_WORKER_WRONG_CONTEXT_OBSERVED. This is an old wrong-context comparator, never product acceptance.
2. Exact combined worker plus same F02 fixture and flags, require F02_ACTUAL_WORKER_VERIFIED_SNAPSHOT_SWAP_OK.
3. Exact combined worker plus F03 fixture, -Onone no define, require F02_F03_ADMITTED_CAP_RANK1_SAME_BYTES_OK.

All same pinned synthetic adapter, Swift5, selected Mac SDK, -parse-as-library and -lsqlite3. No previous Swift fixture, benchmark, app or simulator executed. Exact staged source bytes before/after each compile/run; actual binary hash before/after run; successful compile and lipo exit; exactly one expected UTF8 stdout marker line; three distinct hashes. Bounded 30s toolchain each/source180s/compile300s each/arch30s/run120s each and cooperative total1500s. Existing owned-child collector bounds each pipe1MiB, no guarantee against runner loss or unrelated process stall. No performance or complete real parser/device claim.

Private canonical schema F02-F03-EXACT-HOST-REGRESSION-1, run and activation commit identity. Complete includes source, binary, marker and scope/proof facts plus all ordered actual command exits and bounded private stdout/stderr tail logs. Blocked includes only prefix ledger and blocker, never complete result. One outer fallback canonical status blocked, phaseLedger=[], blocker=UnexpectedInvocationExit. Errors and raw/tail logs private under existing compile-style age encryption, sole artifact diagnostics.age; cap1MiB plaintext, 16KiB stream tails with actual full/tail hashes and byte counts; timeout without actual exit/partial stream never invented. Receiver requires tracked activation module bytes in actual CLI, official ZIP/cipher digests and sole member, actual age authentication, exact run/commit/status/canonical envelope, independent actual phases/commands/markers/hashes. Blocked remains job red. Complete is synthetic Apple-host acceptance only, never upgrades legacy comparator to product pass.

Source-only local (no Swift/age):
    umask 077
    python3 -B test_execution.py /complete/local/repo -q

Tests exact fresh stage both orders/reverse, exact compile input list, synthetic complete and negative receipts, blocked non-Apple with zero commands, ZIP membership/hash. No old tests or benchmark replay.

Future authorized host:
    python3 -I -B ci/f02-f03-host-execution-draft/invoke.py --repo "$PWD" --scratch "$PRIVATE" --out "$PRIVATE/report.json" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA"

Private authenticated receiver:
    python3 -I -B ci/f02-f03-host-execution-draft/receipt.py ZIP --zip-sha OFFICIAL_ZIP_SHA --cipher-sha SENDER_SHA --run RUN --commit EXACT_ACTIVATION --repo CHECKOUT --identity PRIVATE_IDENTITY --age TRUSTED_AGE --status complete-or-blocked

Use literal complete or blocked matching actual public marker. No private keys or raw user material in source package.
