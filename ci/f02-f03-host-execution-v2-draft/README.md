# F02/F03 host V2: exact observed Xcode SDK alias only (dormant)

Predecessor exact execution+receipt freeze59cfb8fc7682b575150d6cb177b0bcd0f4bc3e4f/tree5dd2131a42f3f35f03d0bda04e4817d06539504f, unchanged. Actual authenticated V1 run52069764124/job161001657344, activation37c25886fc9aeb29bb3998f0914a94bc927b97b7, schema F02-F03-EXACT-HOST-REGRESSION-1: blocked at toolchain. Actual xcode rc0: Xcode 27.3 / Build version 27C47; actual sdk-path rc0: /Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk. Old SDK prefix rejected this exact path. No Swift compile/run or actual developer realpath observed; no candidate pass, no relabel.

V2 leaves fixed DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer and exact Xcode build gate unchanged. New bounded developer-realpath command resolves this exact selection with Python Path.resolve(strict=True), requires directory; records actual output privately. Only two exact resolved roots admitted: canonical Developer path above or observed Release_Candidate Developer path. SDK must equal that reported root plus exact /Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk; separate SDK version output must equal 27.3. No wildcard suffix/version/app alias or mismatched roots. The actual root alias relationship and subsequent SDK version still require a real authorized host. If path is not resolved as expected, V2 fails closed with private prefix diagnostic.

New independent schema F02-F03-EXACT-HOST-REGRESSION-2; extra ordered developer-realpath command after xcode and before SDK path; receipt independently replays exact path/root/version. V1 private report cannot be treated as V2. Actual CLI tracks V2 own invoke.py and receipt.py activation bytes; same existing authenticated compile-style ZIP/cipher, blocked red with phaseLedger only, fallback status blocked phaseLedger=[] blocker=UnexpectedInvocationExit. Sender/receipt CLI and 1MiB private report cap unchanged.

No change outside these gate checks, new schema and V2 receiver code binding: original exact sources, two candidate patch orders/reversals, three actual binary source lists/flags, source hashes, Swift5, Apple arm64 compiler, arm64 lipo, separate legacy wrong-context marker and F02/F03 new markers, private stream limits and total1500s unchanged. No benchmark, prior Swift test, app/device/simulator or paid path. Source-only, no actual host, no encryption or activation.

Local source and synthetic metadata:
    umask 077
    python3 -B test_execution.py /complete/local/repo -q

Preserves prior five source checks, exact V1 freeze and unchanged source/runner regions, actual local synthetic symlink-resolution helper, positive canonical and observed RC receipt fixtures, negative wrong version/components/other alias/root mismatch/format, V1 schema and missing realpath rejection. Synthetic canonical/RC examples are not actual host observations.

Future authorized outer host:
    python3 -I -B ci/f02-f03-host-execution-v2-draft/invoke.py --repo "$PWD" --scratch "$PRIVATE" --out "$PRIVATE/report.json" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA"

Private authenticated receiver:
    python3 -I -B ci/f02-f03-host-execution-v2-draft/receipt.py ZIP --zip-sha OFFICIAL_ZIP_SHA --cipher-sha SENDER_SHA --run RUN --commit EXACT_ACTIVATION --repo CHECKOUT --identity PRIVATE_IDENTITY --age TRUSTED_AGE --status complete-or-blocked

Use literal complete or blocked matching actual V2 public status. No private keys or raw user data.
