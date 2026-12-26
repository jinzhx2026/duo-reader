# Dormant Atlas-fold active original window admission correction

Exact old package freeze c436042af0d5649382435d63daa04d217c3b4b9c;
all 13 existing source/host pins match current formal product,
old 18 tests pass. Native case remains AtlasFoldTests/testAtlasFoldRoundTrip;
no changes to fixture actions, geometry, app, original raw decoder,
identity, cleanup or host. Existing draft package untouched.
No actual native/camera/physical claim, no active workflow.

Three full old checker counterexamples were reproduced using original
synthetic fixture, original full sample table and exact matching decoder
sequence, correct dimensions/span, but no frames guaranteed in an
active stable initial inner spread window (181→172 samples),
reexpanded inner spread prior to controls (181→172), or reopened Atlas
before close (181→169). All previously accepted the component verdict;
the fixture never represented actual footage. The old gate omitted
initial spread and extended the latter two intervals past the actual
transition, permitting unrelated states to satisfy the stable count.

Patch only pair_gate.py and its synthetic test_candidate.py.
Use two actual existing Swift tap-controls marks and unique actual
tap-atlas-close, require strict relative chronology, and require two
original samples guaranteed before actual first/second control tap
and reopened Atlas before actual close. Keep previous six windows,
original encoded sample check and all source assertions. Existing
XCTest emits these exact marks already; no UI changes or new synthetic
product hooks. New full-gate synthetic regressions cover each prior
counterexample and missing/disordered controls mark. Actual exact
disposable preparation and existing18+new4=22 offline checks passed.

Review outside live source; exact patch SHA and pre/post hashes guarded
by verify.py. To run on any eligible exact complete history ref:

    python3 -I -B ci/atlas-fold-window-draft/verify.py . "$EXACT_REF"

Only applies in disposable checkout and checks 2-path delta; existing
historical package and result retained. Future paired host remains
blocked on actual same-UUID dual LCD mapping, genuine XCResult cover
attachment start timestamp, actual continuous inner recording across
fold and reexpand, fresh strict cleanup, separate authentic receipt
and private optical review. No false full acceptance.
