# D01/E01/E04/E05 independent combined39 source gate (dormant)

The actual earlier compiler gate was run 52008882181, commit
78e94919ff2500b96f36e271248faf99b0763621 (actual source map
29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f).
This different, independent candidate combines the reviewed D01/E01
source runners at 4684cd2a7122c6645ff08d50972e7b9168a79f4e and E04/E05
source runners at 50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33, with exact
source/tree/pin/ancestry checks. Six disjoint product paths only:

* D01 LibraryView, same-width-budget visible fallback.
* E01 PersonalShelf, exact imported row double-tap admission.
* E04 ReadingNote and Constellation, shared quiet-motion policy.
* E05 StarAtlas and KnowledgeMap, truthful local scope.

Each independently reconstructed candidate has its own complete map,
postimages, source support and exact delta checks, including reversal.
The union adds three already-tracked paths to the old audit map.
The result is 39 audited Swift paths (38 application, one existing
XCTest), canonical map SHA-256
8d5e82f8e8d502c9fc6a303e1135139400726e8dce8e87e08975e608794e48e2.
Do not interchange this with the independent E06/B02/F05/A08 39-path
candidate map. No added UI diagnostics, no formal product changes.

Four actual new pure host groups are D01, E01, E04, E05 only. Old15 host
fixtures are historical evidence, not rerun. E04 standalone extraction
requires exact38 and is intentionally not invoked after merged39 prep;
the grouped runner independently checks both E04 prepared postimages,
extracts the exact StudyMotionPolicy bytes and source-pinned fixture
to scratch, and calls the standalone extract verifier before the
identical Swift compiler and execution commands. D01/E01/E05 preserve
their reviewed host invocation and exact fixture/production hashes.
All four hosts are attempted independently, then the strict app gate
is attempted even after a host failure. Only all four successful
host markers plus exact 38+1 compiler input records, generated Reader
and Share plist bytes before and after, and strict app completion can
produce the final success marker.

Source/check/prepare tests are offline. Mock toolchain/compiler boundaries
exercise the strict filelist and negative outcomes; no genuine Swift,
UI, application install, native Mac run, or public receipt is claimed.

From a freshly detached exact-source checkout with this package committed
at ci/combined39-d01-e01-e04-e05-compile-draft:

    python3 -I -B ci/combined39-d01-e01-e04-e05-compile-draft/run.py check --ref <exact-ref>
    python3 -I -B ci/combined39-d01-e01-e04-e05-compile-draft/run.py prepare --ref <exact-ref>

Offline test from the package handoff or repository path:

    umask 077
    python3 -I -B ci/combined39-d01-e01-e04-e05-compile-draft/test_run.py "$PWD" -q

Only a separately reviewed dormant native outer and root authorization
may later call compile on an actual eligible Mac. This package contains
no workflow activation or push.
