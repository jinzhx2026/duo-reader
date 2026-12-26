# Dormant fresh dual PDF AX activation

Actual historical run 51930478441 job 160558104952 was queued then cancelled
unassigned: no Steps, log or artifact. Do not rerun that historical run; the
original first-attempt guard must remain strict. The fresh event is a separate
one-time workflow after currently assigned native work terminates, not a
claim of native progress and not a retry of the same job.

From the full repository root, with the exact current approved parent:

    parent=$(git rev-parse HEAD)
    out=$(mktemp -d)
    python3 -B ci/pdf-ax-fresh-workflow-draft/build_fresh.py --parent "$parent" --out "$out"
    python3 -B ci/pdf-ax-fresh-workflow-draft/test_fresh.py --parent "$parent" --wired "$out"

Only the generated new workflow .github/workflows/duo-pdf-dual-return-ax-fresh-d09.yml
is part of the activation commit, with the exact message:

    Observe actual dual PDF return AX after unassigned activation [duo-pdf-dual-ax-fresh]

Keep all 70 historical pins and add only a 71st pin binding the old workflow.
Same runner, application/fixture/test inputs, original strict two-book sample
gate, UI assertions, observer and encrypted-only D09 receipt. Preserve common
concurrency, exact repo/branch/public/parent/first-attempt event guards, and
all toolchain, native and seal bytes. The unchanged artifact naming remains
unique by run ID. No adjustment of existing workflow or product. Generation
fails if prior workflow/support/product drift or bounded ancestry is invalid.
Offline checks use a real local shallow fetch, with 128/256 cap, test exact
parent/new-only tree scope, and exercise the prior-path/attempt/tamper/extra
commit negatives. This is a dormant local generator, not native evidence.
