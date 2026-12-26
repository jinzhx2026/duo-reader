# Dormant second-batch source and host-fixture compilation manifest

This is **not** the current first-batch workflow and does not activate a job.
Only after authentic strict first-batch compiler audit succeeds should the
future independent second-batch workflow be designed/pinned/reviewed.
Frozen input commit `78d4b4766d8e731a753e33da82a1f0bee5f955ae`, tree
`cda5557c70f25cfe022cf232a50a250876ed21c0`, formal baseline
`1cede001a6f0767e31b81f4980e47b206ff31c60`. No actual app, host Swift or
device compilation on authoring Linux. No workflow, activation, push or
product change.

## Exact source gate

`manifest.json` pins all 15 patch steps, 30 unique initial/final Swift
paths, every intermediate pre/post SHA-256, exact predecessor overlaps,
49 fixture/support hashes, and 19 deterministic synthetic EPUB byte
hashes. The first seven steps are exactly the previous six modules'
frozen manifest; the eight second-batch steps are ordered:

1. E06 helper; D05; D06; B08; C-audio; D10 archive first then recovery
   follow-up (7 patch steps total).
2. D07 V2 (after D05/D06/D10); A03 main; A03 imported D10 follow-up;
   A03 RTL follow-up; F03 lifecycle; F03 terms; E07; EPUB chapter
   provenance **V2 only**. No EPUB V1.
3. E06 presentation adapter is **host fixture only**, not an applied
   product patch, reader renderer integration, a progress event or a
   chapter boundary proof. Its duplicate helper must equal the actual
   final product ChapterSuggestions.swift byte-for-byte.

Pinned ordered overlaps only:
- D10 recovery after first D10: ArchiveFileCheck + CollectionStore.
- D07 V2: CollectionStore from D10 recovery, GroupEditor from D05,
  SourcePolicy from D06.
- A03 imported: PersonalShelf from first D10.
- A03 RTL: ReaderLayout + ReaderScreen from A03 main.
- F03 terms: CollectionPassages + PassageIndex from F03 lifecycle.
- No other overlap; exact pre/post on every step.

Run in the authoring checkout (read-only on product, scratch inside private
temporary directory) with arguments pointing to exact local Git repository:

    python3 -B check.py --repo /full/local/duo-reader --fixture-bytes
    python3 -B test_check.py /full/local/duo-reader -v

Checker reuses verified first-batch gate's Git, source-input, regular-file,
and formal-baseline primitives; it does not change the historical gate or
try to call its 16-path preparation/compile APIs on 30-path source. It
reconstructs from immutable formal blobs into a temporary directory,
checks each exact patch, mode, predecessor and postimage, and returns
initial map and final bytes for later disposable preparation. It checks
frozen ancestor and tree, formal product unchanged, current tracked
inputs hash equal to exact committed bytes, first manifest unchanged.
Default input is exact frozen ref. A reviewed future descendant ref can
be explicitly supplied; same fixture/source and ancestry pins remain
mandatory, not workflow authorization. It does not write any source back.
4/4 offline tests passed, including exact full reconstruction and all 19
fixture bytes; negative manifest tamper, undeclared/wrong predecessor
overlap and fixture scope tests. No Swift execution.

## Future Mac host fixture plan (new checks only)

All following commands are plans, not executed. Use exact arm64 Mac
Xcode 27.3 / 27C47 and macOS SDK via
`xcrun --sdk macosx --show-sdk-path`; verify exact iPhoneSimulator SDK
27.3 independently before app build. Work on fresh disposable checkout
with 30 final candidate sources materialized from checker, exact source
scope, unchanged noncandidate formal files, and no prior build products.
Existing first-batch results must be authenticated; do not merely infer
success from their source manifest. The first frozen helper checks and
corrected shared collection / account wrapper are not replaced here.

Let `T` be a private fresh temporary directory, `MACSDK` the verified
macOS SDK path, and define from disposable checkout:

    swift() { xcrun --sdk macosx swiftc -swift-version 5 -sdk "$MACSDK" "$@"; }

Manifest also pins the exact generated RegionRules.swift hash and each binary's success marker. Each fixture is separately compiled and run, with bounded timeouts, stdout
kept private and exact success marker checked. No native UI claims:

    # Exact textual extraction before the unique first @MainActor marker.
    # Strip the existing SwiftUI/CoreLocation/StoreKit/Network imports;
    # put a single Foundation import above the actual pure declarations.
    python3 -I -B - "$T/RegionRules.swift" <<'PY'
    from pathlib import Path
    import sys
    s=Path("DuoReader/SourcePolicy.swift").read_text()
    lines=s.splitlines(keepends=True)
    assert sum(x.startswith("@MainActor") for x in lines)==1
    i=next(i for i,x in enumerate(lines) if x.startswith("@MainActor"))
    Path(sys.argv[1]).write_text("import Foundation\n"+"".join(x for x in lines[:i] if not x.startswith("import ")))
    PY
    # Verify generated_extracts["RegionRules.swift"] SHA-256 before compiling.
    swift "$T/RegionRules.swift" ci/store-download-draft/DownloadLifecycleChecks.swift -o "$T/d07"
    "$T/d07"
    swift DuoReader/ReaderLayout.swift ci/reader-tools-draft/ToolRegionChecks.swift -o "$T/a03"
    "$T/a03"
    swift DuoReader/ReaderLayout.swift ci/reader-tools-rtl-followup/RTLComparisonChecks.swift -o "$T/rtl"
    "$T/rtl"

    # Separate executables: both define a synthetic TXT-only ImportedBook
    # adapter and an independent @main. Do not link product ImportedBook.
    # Both use actual final two-layer worker/index, CryptoKit/Darwin/SQLite3.
    swift DuoReader/CollectionPassages.swift DuoReader/PassageIndex.swift ci/index-lifecycle-draft/IndexLifecycleCheck.swift -lsqlite3 -o "$T/f03-life"
    "$T/f03-life"
    swift DuoReader/CollectionPassages.swift DuoReader/PassageIndex.swift ci/index-terms-integrity-draft/TermsIntegrityCheck.swift -lsqlite3 -o "$T/f03-terms"
    "$T/f03-terms"

    swift -parse-as-library DuoReader/LocalInsightRequest.swift ci/local-model-consent-draft/LocalInsightChecks.swift -o "$T/e07"
    "$T/e07"

    # E06 isolated presentation adapter: deliberately NOT app integration.
    swift DuoReader/ChapterSuggestions.swift ci/chapter-suggestions-ui-draft/ChapterSuggestionPresentation.swift ci/chapter-suggestions-ui-draft/Tests.swift -o "$T/e06-presentation"
    "$T/e06-presentation"

D07 checks the real pure permit but synthetic staged bytes, not a real
URLSession/closing sequence. A03 pure rectangle checks do not establish
SwiftUI RTL placement or hit frames. F03 fixtures use the actual final
actor/SQLite logic, not actual EPUB parser. E07 is pure Foundation;
no FoundationModels/model access or device support claim.

### EPUB parser dependency and exact synthetic fixtures

Use same pinned ZIPFoundation commit from the historical exact Mac host
parser harness, corresponding to project 0.9.19. Do not fetch book
material or use V1 provenance. Dependency pin and reference host scripts
are in manifest. Clone only public code, no credentials:

    git init -q "$T/zip"
    git -C "$T/zip" -c credential.helper= fetch -q --no-tags --depth=1 https://github.com/weichsel/ZIPFoundation.git 02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0
    test "$(git -C "$T/zip" rev-parse FETCH_HEAD)" = 02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0
    git -C "$T/zip" checkout -q --detach FETCH_HEAD
    mkdir "$T/lib"
    xcrun --sdk macosx swiftc -sdk "$MACSDK" -O -parse-as-library -module-name ZIPFoundation -emit-library -emit-module -emit-module-path "$T/lib/ZIPFoundation.swiftmodule" "$T/zip"/Sources/ZIPFoundation/*.swift -o "$T/lib/libZIPFoundation.dylib"

Compile two separate actual parser binaries. Historical host command uses
same library/rpath. No synthetic parser for EPUB V2:

    swift -I "$T/lib" -L "$T/lib" -lZIPFoundation -Xlinker -rpath -Xlinker "$T/lib" DuoReader/ImportedBook.swift DuoReader/EPUBChapterProvenance.swift ci/epub-chapter-provenance-v2-draft/Tests.swift -o "$T/epub-standard"
    swift -I "$T/lib" -L "$T/lib" -lZIPFoundation -Xlinker -rpath -Xlinker "$T/lib" DuoReader/ImportedBook.swift DuoReader/EPUBChapterProvenance.swift ci/epub-chapter-provenance-v2-draft/AddressChecks.swift -o "$T/epub-address"

Generate 12 standard + 7 address archives from the pinned scripts (all
fictional original sample text). The exact address script invokes bare
`python`; resolve that to the same verified interpreter via a private
temporary PATH shim, not a modification to the script. Checker already
validated deterministic 19 exact byte hashes on Linux. Future actual host
run must independently verify those maps before both binaries:

    python3 -B ci/epub-chapter-provenance-v2-draft/make_fixtures.py "$T/standard"
    mkdir "$T/python-bin"
    ln -s "$(python3 -c 'import sys;print(sys.executable)')" "$T/python-bin/python"
    PATH="$T/python-bin:$PATH" python3 -B ci/epub-chapter-provenance-v2-draft/make_address_fixtures.py "$T/address"
    # Verify exact regular file set and SHA-256 in generated_epub_fixtures.
    "$T/epub-standard" "$T/standard"
    "$T/epub-address" "$T/address"

### Retained first-batch evidence / integration dependencies

Do not rerun the existing first gate as a 30-path gate: it intentionally
requires 16 outputs. Existing first fixture command definitions are pinned
in manifest (`ci/modular-compile-gate-draft/compile.py`; corrected
shared collection host extraction in `ci/modular-compile-followup-draft/compile.py`).
In particular the old raw `ci/test_collection.sh` extraction fails to
define VolumeSnapshot; use verified corrected host-only collection
extraction (uninhabited enum solely to enable nil optional; never parser
substitution) with its source witnesses rebased/re-pinned to final A03/D07
postimages if rerunning shared collection after integration. Never reuse
the original corrected wrapper's first-batch exact postimage assertion
unchanged for second-batch files. D06 pure region rules can use the same
new extracted RegionRules plus existing pinned RegionPolicyChecks, and
shared reader suite can be rerun on final updated ReaderLayout with
original pinned test_reader.sh. All noncandidate production dependencies
are held at exact formal source by the formal baseline tree check.

Future app build must compile actual app/extension/XCTest against the
30 final product paths, inspect all corresponding Swift compiler file
lists, and independently verify products and final source hashes. The
existing six-module compile/account helpers cannot be called directly
because their source guard is for first batch only. No app launch/test
action, no simulator runtime setup implied by this plan. Native UI,
provider/network, real Apple Intelligence, fold, rendering and E06
adapter integration remain separate milestones. Any outer deadline,
receipt, workflow and activation require separate exact binding/review.
