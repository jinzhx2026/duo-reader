# Dormant exact-parent actual Files Share / Open With workflow generator v3

Generate one requested actual smoke workflow using a complete local review
checkout. Run from repo root:

    python3 -I -B ci/share-workflow-draft/generate_share_workflow.py --repo . --parent <full reviewed SHA> --route share --original-sample-gate

Use `--route open` for the separate actual Files association route. Stdout is
workflow only; this tool does not write, push or dispatch it. The previous
canonical workflow path, exact commit message, branch, public repository
requirement, permissions {}, one common native concurrency group, original
smoke runner, pinned Xcode, seal.py, verified age recipient and ciphertext-only
upload remain unchanged. Verify the exact one-workflow immediate child with
the same flags plus `--verify-head <full child SHA>`. Omitting the sample flag
preserves the original smoke runner and original evidence gate; when flag was
used to generate, omitting it during child verification intentionally fails.

## Bounded Git ancestry reliability

The generator rejects incomplete/shallow local generation history and measures
all required reviewed ancestors. It reserves one exact activation child, the
ancestor endpoint and eight spare commits. Maximum parent-exclusive distance
118 uses depth128; 119–246 uses depth256; >246 rejects and requires reviewed
history planning. The workflow verifies actual ancestor objects, ancestry,
and bounded distance again after the exact SHA checkout, before any toolchain
request. It also insists on an exact direct parent and one expected regular
workflow file and checks all reviewed source trees and SHA256 support blobs.
There is no dynamic unbounded history fallback.

The current actual test parent 09a0c2ab24272979815741967b18c9240fb24da5 has
66 commits since the integrated base. Both exact child workflows executed
their generated INPUTS and CANDIDATE shell in fresh local file:// shallow
clones at depth128; all source pins, real regression suites and candidate
scope checks passed. Lowering only the offline clone depth to 64 reproduced
rejection before Candidate; no actual cloud/Mac requests, Swift/native runs,
or changes to the formal source were made.

## Optional additional original sample gate

Recommend `--original-sample-gate` for later actual smoke after review. It
requires the reviewed 2825115d77dff5020ab5af628e58aca4cc9b99cf gate ancestor
and pins the three exact gate/sample-table/test blobs. Unit tests execute
before toolchain. The gate runs only after the unmodified smoke runner
returns success and existing private regular nonempty run.log is present.
It takes the fixed route-specific actual XCTest case, reads both exact
original HEVC movies, validates complete native device, sample count/times,
encoded dimensions/PTS/stop/digest and report identity; any mismatch flips
the result to fail, then the unchanged sealer preserves the failure result.
The gate output appends only in private run.log, public output is a neutral
pass/fail stage marker, and no extra raw artifact, receipt member, media,
or key is copied. A native fail skips this additional gate and still uses
the unchanged failure seal. Gate is additive rather than an alternative
to native/route or independently authenticated and reviewed original clips.

The four-format matrix remains separate and still needs its own exact-case,
source-pinned reviewed workflow generator; never use this TXT-smoke generator
to dispatch the matrix. After any relevant input change, independently
review and re-pin; do not bypass fixed gates.

## Offline tests

From repository root (requires PyYAML and local complete repo):
    python3 -B ci/share-workflow-draft/test_generate_share_workflow.py "$(pwd -P)" -q

Ten tests include old activation scope/parent/mode/message and product drift,
actual 128-depth pretoolchain clones, depth64 rejection, complete-local-history
rejection, dynamic 256 selection and hard depth ceiling, exact optional gate
case/pin/order and failure/skip branching (offline stub only).
