# Exact-parent real TXT passage and source-note activation

Dormant generator only. Commit the reviewed TXT passage harness/README and
these generator files first in a **[skip ci]** commit, without changing the
formal product, then obtain its full SHA. From repository root:

    parent=$(git rev-parse HEAD)
    out=$(mktemp -d)
    python3 -B ci/txt-passage-workflow-draft/build_wiring.py --parent "$parent" --out "$out"
    python3 -B ci/txt-passage-workflow-draft/test_wiring.py --parent "$parent" --wired "$out"

Only after checks and authorized activation, copy the generated single
.github/workflows/duo-txt-passage-d09.yml to the repo and commit with:

    Verify real TXT literal search source and note [duo-txt-passage]

Exact event-before, single commit parent, new workflow-only diff, known
public repository/branch, attempt one, formal product tree and all reviewed
harness/support/fixture pins are mandatory. The runner uses Xcode 27.3 and
the same serial native group as existing D09. The exact test case is
DuoReaderUITests/FilesRootTests/testExportPickSearchAndRead, preserving
real Files 80-byte import, literal query, context, reader navigation and
real note-save/reopen/storage validation. Unique artifact
d09-txt-passage-RUN_ID is a single ciphertext encoded with reviewed v3
recipient and D09-1 allowlist. Never publish raw recordings, logs or XCResult.
No native execution is implied by these offline checks; independently
review the authenticated receipt and raw evidence in authorized scope.

## Bounded history and original frame completeness

The generator now computes the exact activation first-parent distances to
both reviewed product and integrated-candidate baseline commits. It emits
a shallow fetch depth of 128 or 256 (including HEAD), rejecting any activation
beyond that bound or without exact first-parent ancestry. The generated job
checks both exact HEAD~distance values and ancestor relations before its
normal checksum and product gates. This avoids the historical depth-64
pre-toolchain failure without bypassing the integrated-source check.

The existing native TXT passage test/runner is unchanged. After a native
runner PASS and before the unchanged ciphertext sealer, the generated workflow
must execute the pinned `ci/d09_original_gate.py --case
DuoReaderUITests/FilesRootTests/testExportPickSearchAndRead` with output in
the private run.log. Any strict original encoded/decoded sample mismatch
sets the receipt result to fail; a failed native runner never becomes pass.
The three gate/parser/test blobs are reviewed and checksum-pinned, and the
standalone gate tests run before toolchain/native setup. No media repair,
rewriting of historical results or alternate native route is permitted.

The offline wiring test uses a local file-URL shallow fetch of the exact
synthetic single-file activation at the emitted depth; rejects insufficient
depth (when exact ancestry is beyond 64), wrong distance, gate input drift,
wrong parent, extra activation path, and existing structural negatives.
