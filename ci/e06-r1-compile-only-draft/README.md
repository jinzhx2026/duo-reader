# E06 R1 actual simulator diagnostic compile-only (dormant)

Exact frozen passive source c23723e39b98dc0a8dfab1aefa88d09f37440857 /
aab3f518b1e240928161191af5d9e69475c5ba85. Reconstruct actual E06 independent37
map c0bf450514700006fe9cddfbcd65bfe47892ad376084c9fa8196b51a14e40d66,
exact old37 pre/postimages, and only the two frozen R1 diagnostic
postimages (PersonalShelf and new E06R1LayoutProbe). Formal product
unchanged; full isolated 133-source map
390a7c77c185d853f6b299b000fbebe9ba867e8384de8b12efea3500be5b18af,
38 changed paths from formal. Full App84/BookShare2/XCTest16 actual
same-target arm64 raw SwiftFileLists and allowed generated target Swift
records; exact path-list hashes, generated two raw plists/PBX and bundle
identity/plan/binary hash/actual architecture. No R1 UI fixture launch,
native test, actual layout/renderer/reading/source-range evidence.

Reuses proven strict generic simulator SDK compiler protocol from prior
F02/F03 V2: exact selected Xcode27.3/27C47 canonical/observed RC realpath,
exact matching iPhoneSimulator27.3.sdk and version, actual Apple arm64
Swift, V5 exact observed Metal missing classifier (one official 540s
install and 45s reprobe only if exact known missing; unknown blocks),
actual Metal compile/link, pinned XcodeGen2.46, exactly one generic
build-for-testing, no device boot/install/test-without-building/simctl,
no runtime install (compile-only does not need a simulator device).
Same bounded cooperative 2400s, stream1MiB/private16KiB tails and
4MiB report. No old fixture suites, E06 previous pure tests, unrelated
F02/F03 product, renderer execution or native action.

Distinct E06-R1-DIAGNOSTIC-COMPILE-1 private canonical result and
independent recipient-authenticated ZIP/sole diagnostics.age/hash/age
replay. Complete only after exact toolchain/source/Metal/XcodeGen/build/
full filelist/generated/binary audits; actualLayoutObservation=false and
actualNativeTest=false required. Blocked prefix only, no false complete.
Old receipt schemas cannot pass. No claim R1 API compiles before actual
new Apple build; Text.LayoutKey and scroll context API are source-based
candidates, exact compile errors will remain private and attributable.

Offline (actual source reconstruction + synthetic compiler/receipt):
    umask 077
    python3 -B ci/e06-r1-compile-only-draft/test_execution.py "$PWD" -q
Optional ephemeral local age synthetic tests use verified E06_TEST_AGE
and E06_TEST_AGE_KEYGEN, never actual receipt/key. In synthetic repeated
protocol negatives replay uses the already independently reconstructed
exact map to avoid re-running expensive source reconstruction for every
mutation; actual sender/receiver do not cache or mock it.

Future sole authorized compile sender:
    python3 -I -B ci/e06-r1-compile-only-draft/invoke.py --repo "$PWD" --scratch "$PRIVATE" --out "$PRIVATE/report.json" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA"

Receiver (actual official digests/identity only when independently authorized):
    python3 -I -B ci/e06-r1-compile-only-draft/receipt.py ZIP --zip-sha SHA --cipher-sha SHA --run RUN --commit SHA --repo CHECKOUT --identity PRIVATE --age TRUSTED --status complete-or-blocked

No workflow activation/push, no actual Apple build or native execution here.
