# Dormant uninstrumented EPUB return-stage/precompiled-decoder activation

No workflow is enabled by this directory. The generator reads a complete
local history and the already committed dormant stage-aware candidate
466f14c8b6797588f83234f1830b2b4a3c2efa52, exact commit tree
04cc1f5ca2364ea63a14598c8cc43fe86820c34c and subtree
3e574ef434ae2d8ddd3a0a6c194fdc7dba918cd3. Do not edit shared EPUB runner,
test, AX observer, product or prior workflows. Generate only from an
actual latest parent, after current native work resolves, into a new
private directory outside the checkout:

    parent=$(git rev-parse HEAD)
    out=$(mktemp -d)
    python3 -B ci/epub-return-preflight-workflow-draft/build_wiring.py --parent "$parent" --out "$out"
    python3 -B ci/epub-return-preflight-workflow-draft/test_wiring.py --parent "$parent" --wired "$out"

If not yet persisted, execute these two files directly by local path.
Output is exclusive and one file only:
.github/workflows/duo-epub-return-preflight-d09.yml
Exact trigger commit message:

    Verify actual EPUB return stage with exact precompiled HEVC decoder [duo-epub-return-preflight]

Only the new workflow, no handoff or other path, belongs in the trigger.
It requires first attempt, public designated repository/branch, exact
parent and marker; same serial native concurrency, same v3 recipient
and single encrypted artifact. All 53 historical fresh workflow inputs
remain unchanged, plus exact prior fresh workflow, three candidate and
four helper files (61 hashes). Both product and new candidate/helper
tree identities are independently locked. Five ancestor objects and
exact distances are checked before toolchain, with bounded 128/256 depth.

Pre-toolchain suites preserve historical 78 tests and add the 6 helper
and 4 candidate tests, including actual disposable EPUB prepare and
exact restored-candidate/HEVC/source postimages with no AX observer.
Only the new native wrapper is executed; it applies the isolated
previous position patch, stage-aware copied XCTest, unchanged actual
normal hit/tap, exact precompiled decoder then original EPUB validation
and one generic strict original encoded sample gate. No duplicate
outer strict gate. After wrapper success, require exactly one stage,
decoder order/source/binary binding verification and generic success
marker in the bounded protected run.log. The wrapper's original
compile/execute digest and exact real reopen stages are checked before
return, and the unchanged seal includes that encrypted log; any failed
marker/gate makes native result fail. No old receipt rewriting or raw
evidence transfer. The earlier observed PTS duplicate remains real;
this candidate does not repair or relax the original ledger.

Offline tested on independently fetched actual 466f14c8...: 61 pins,
88 passed unit tests, exact one-file activation and full source/tree
gates, actual shallow128 and integrated product verification passed.
Depth64/1 rejected, bound edges 126/127/254/255 checked. Wrong attempt,
old marker/path, wrong event model, actual mixed-history path, changed
candidate/helper/shared runner/old workflow and missing/duplicated
synthetic success markers rejected. Exact historical host toolchain and
encrypted seal suffix unchanged. No actual Mac compile/UI or CI dispatch.
