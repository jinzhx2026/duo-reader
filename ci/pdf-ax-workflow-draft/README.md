# Exact-parent PDF dual return AX diagnostic activation
Do not run native or push until the intended commit sequence is authorized.
This generator is dormant. Commit the reviewed observer, test, README and
run.sh plus these dormant generator/test/README files first with [skip ci].
Then obtain the exact full commit SHA of that parent. From repository root:

    parent=$(git rev-parse HEAD)
    out=$(mktemp -d)
    python3 -B ci/pdf-ax-workflow-draft/build_wiring.py --parent "$parent" --out "$out"
    python3 -B ci/pdf-ax-workflow-draft/test_wiring.py --parent "$parent" --wired "$out"

Only after offline checks, copy the single generated workflow
.github/workflows/duo-pdf-dual-return-ax-d09.yml to repo and make a commit
with exactly this message:

    Observe actual dual PDF return accessibility without bypass [duo-pdf-dual-ax]

Exact event-before, one new workflow-only diff, single commit parent,
repository/branch, attempt=1, existing concurrency group, formal product
tree hashes, known combined baseline and all support/fixture hashes gate
the run. No change to the formal app or reviewed observer/runner after
parent. Unique artifact d09-pdf-dual-ax-RUN_ID uses the same existing
ciphertext-only D09-1 format and reviewed v3 recipient. Never disclose raw
logs, recordings or XCResult. Verify original ciphertext and review actual
diagnostic evidence independently. A diagnostic pass is not automatically
an uninstrumented native correction.
