# Dormant exact-parent Files deselect and double-cancel activation

Commit only the reviewed cancel-deselect-draft and this generator directory
in a [skip ci] commit. The formal app and shared D09 committed harness remain
unchanged. From a checkout with the exact intended parent commit:

    parent=$(git rev-parse HEAD)
    out=$(mktemp -d)
    python3 -B ci/cancel-deselect-workflow-draft/build_wiring.py --parent "$parent" --out "$out"
    python3 -B ci/cancel-deselect-workflow-draft/test_wiring.py --parent "$parent" --wired "$out"

After successful offline verification and authorized activation, copy only
the generated .github/workflows/duo-cancel-deselect-d09.yml and commit with:

    Verify actual Files select deselect and two cancellations [duo-cancel-deselect]

This new native workflow adds only its own YAML, locks exact parent,
single-parent diff, repository/branch, attempt 1, formal combined tree,
all reviewed support/donor/fixture/preimage bytes and the isolated patch
postimage checks. It uses the existing serial native group and xcode-27
runner, bounded depth 256 to include the fixed historical combined base
(the old depth 64 reproducibly misses it), and same approved v3 recipient.
The native package performs exactly two actual cancellations. Its second is
highlight → native Deselect All → actual Cancel, not a claim of direct
active-selection dismissal. It never taps Open or a ghost AX element.
The native runner must pass, then the exact encoded-sample gate must pass,
before the existing D09-1 sealer can report success. Only one ciphertext
artifact d09-cancel-deselect-RUN_ID can transfer; no plaintext video, logs
or XCResult are published. Verify the authenticated evidence independently.
Offline verification includes real local shallow fetch, exact generated
pre-toolchain gate, isolated patch application and post-patch regressions,
and negative tests for wrong scope, parent or bytes. No native or remote
action occurs in the generator.
