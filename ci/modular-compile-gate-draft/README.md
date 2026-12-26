# Dormant six-module compile-only gate

Frozen input commit 32783c9084f9c797e7d42e445ce0e027c87b1001, tree
b958971ea04a985e7023d2df8a3bcf5de4310d95. Formal product remains exact
1cede001. Six modules: E06, D05, D06, B08, C-audio, D10-archive.
Seven ordered patches, 16 final product paths (five additions). Only
archive follow-up may overlap its own prior ArchiveFileCheck and
CollectionStore exact postimages. All cross-module overlap rejected.
No EPUB/DOCX resume or duplicate archive helper patch.

Persist these dormant files in ci/modular-compile-gate-draft. Generate
exactly one new workflow from actual latest parent with complete history,
after gate files are committed, using a fresh output directory:

    parent=$(git rev-parse HEAD)
    out=$(mktemp -d)
    python3 -B ci/modular-compile-gate-draft/build_wiring.py --parent "$parent" --out "$out"
    python3 -B ci/modular-compile-gate-draft/test_wiring.py --parent "$parent" --wired "$out"

Output .github/workflows/duo-six-module-compile-only.yml only.
Exact fresh trigger message:
    Compile six frozen independent modules and Swift fixtures only [duo-six-module-compile]
First attempt, exact parent, public branch, one new path only, common
serial native group. No actual workflow enabled here. Current frozen
history requires bounded256. Gate checks exact frozen commit source,
patch and fixture hashes, ordered pre/postimages/mode, clean detached
checkout, immutable formal product and exact changed scope. Separate
private source reconstruction ensures an overlap fails before modifying
disposable checkout.

The single Mac job runs actual pure Swift E06, Group, Region, Haptic,
Audio and Archive helper/plan fixtures and shared reader/collection
tests. Region-patched CatalogLanguage excerpt must be byte-identical to
baseline for Archive. Historical runner scripts left unchanged. Then
exact Xcode27.3/27C47 SDK, pinned XcodeGen and Metal setup; ONE known
xcodebuild build-for-testing command compiles actual app, embedded
BookShare and XCTest bundle for arm64 generic iOS simulator. Verify
actual binary products, compiler input lists and exact post-build source
scope. No simulator creation/boot/install, app launch, XCTest execution,
IPA, native recording or receipt claim.

Compiler diagnostics: historical compile helper discarded stdout/stderr;
this wrapper preserves its exact command line but redirects actual
diagnostics into private bounded log, module begin/ok labels only public.
Established public age recipient and pinned v1.3.1 archive checksum;
only age-encrypted compiler diagnostics are transferred for one day.
If log exceeds 32MiB retain bounded first/last 16MiB with omission marker;
no raw log artifact or public compiler output. Upload ciphertext even
if compile fails, then preserve nonzero outcome. Bootstrap/age failure
has only public stage marker. Not a full native receipt.

Offline: independently fetched frozen actual commit, all seven patch
applications and 16 final product hashes verified under umask077.
Three actual temporary Git source tests pass including ordered archive,
cross-module overlap and postimage adversarial cases. Actual locally
shallow256 fixture workflow INPUTS/check/prepare/verify passed; 64 and
mixed-path commit rejected. YAML/Bash syntax and encrypted-only artifact
policy checked. No Swift compiler on Linux, no actual Mac compile run.
