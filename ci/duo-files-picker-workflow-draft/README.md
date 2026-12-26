# Dormant exact-parent native Duo reader picker readiness activation

This generates only a new dormant activation outside the checkout. Commit
the four reviewed ci/duo-files-picker-draft files and these generator
files with [skip ci] first. From a full checkout:

    parent=$(git rev-parse HEAD)
    out=$(mktemp -d)
    python3 -B ci/duo-files-picker-workflow-draft/build_wiring.py --parent "$parent" --out "$out"
    python3 -B ci/duo-files-picker-workflow-draft/test_wiring.py --parent "$parent" --wired "$out"

Only after successful tests and separately authorized scheduling, copy
exactly .github/workflows/duo-files-picker-d09.yml from that output and
commit with:

    Verify actual native Duo TXT reader picker readiness [duo-files-picker]

The template is the exact last corrected closed workflow at db3348f,
with no changes to the formal product, existing live workflow, toolchain,
native hinge/dimensions, original HEVC capture or strict encoded/decoded
sample ledger. It retains the public repository/branch, attempt one,
exact single parent and one new workflow-only change, serial free
xcode-27 group, current reviewed v3 age recipient, and exact D09-1
ciphertext-only receipt. Both required exact baseline ancestors are
pinned by computed activation first-parent distances. Shallow fetch is
bounded to 128 or 256; insufficient history or beyond-bound ancestry fails
before product/input gates. Existing candidate verification remains.

The isolated picker draft only changes the test reader readiness helper
after hardened closed.prepare. Its four reviewed source files, original
closed runner/decoder/encoded parser, donor/fixture, formal product trees,
and all support blobs are pinned. The five offline picker preparation
tests run before toolchain, including a separate exact generated
FilesRootTests.swift SHA256 (b3f2812768cfa3505967bb05243ff6577dfd31ccaa326255f36f8f8166940edb)
in a disposable source copy. The donor root and actual file selection
remain the native test's original route.

After native success, a second strict validation requires exactly the two
named originals, the new actual reader root-readiness and root/select/
return marks in order, unchanged device/shape/hinge/callback/catalog/PTS
and original encoded sample gate. Native failure skips this check and
remains fail. No reordering, retiming, clipping, duplicate suppression or
cross-run splicing of original recordings. Seal retains the existing D09
exact allowlist; only d09-duo-picker-RUN_ID/object.age is transferred with
the reviewed v3 recipient, never raw files/logs/XCResult. Independent
authenticated D09 receipt and original visual review remains required.

Offline wiring tests use local file-URL shallow fetch of an exact
synthetic activation and actual pretoolchain shell, reject wrong ancestry/
depth, source pins, parent/product/scope drift, and execute the generated
after-success check on synthetic metadata-only originals. These are
not an actual native Files test, hardware hinge/half/inner proof or
optical synchronization. The previous actual failed receipt is unchanged.
