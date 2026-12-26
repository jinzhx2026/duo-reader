# Dormant combined36 selected-rack D04 consumer source-only successor

This is a separate future integration candidate after actual corrected
A03/native review, not the existing combined35 compile workflow and not
D04's separate diagnostic native fixture. No workflow, Swift host
compile, native run, product merge or branch change here.

Exact frozen consumer input b9fdfefbada886a72b9609ea4cbcf94c7f96a150,
tree fb0ba20973bff680edd241cd1f3aa383ab8b10e2. Reuse exact existing
combined35 checker (86581f09...) and manifest (5cb0ba4c...) and its
actual second30/third34/future35 transitive scope. All 35 previous
initial/final paths and hashes copied into the successor manifest,
independently checked against actual previous reconstruction. No
overlap, no new host fixtures, no diagnostic XCTest path.

Apply only the already-reviewed exact D04 consumer patch
ci/d04-native-ui-draft/d04-selected-rack-after-combined35.patch
SHA aa4c5304084e5bc4644e4475b86ec7953d98a713ddc1ccb2b537e31946d7ad78.
LibraryView.swift (previously untouched formal product):
34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1
-> 1e1bf8f9d025257238b8bf4fc1aa8ca2083459dc7b5b9034b525d2ff0dc78826.
All previous 35 final product paths byte-identical. Final 36-path map
canonical SHA256 72cabae89b953a923a65e2849b21592571e7a33000ea5901a139a84560092c54.
Consumer remembers exact floor/direction/group before personal-management,
clears stale selected rack via actual stopRotation (clears section and
steering) only after catalog revision and absence of new valid focus.
Producer and all existing archive/D07/D04/A03/A07 semantics unchanged.
No new product logic beyond that previously reviewed patch.

Save as ci/combined36-d04-consumer-draft. Existing combined35
source/compile workflow and diagnostic test preparation remain immutable;
future integrated native/compile work needs a separately reviewed 36-path
gate, not a relaxation of the existing 35-path gate. Do not rerun old
ten/five host fixtures just for this source overlay.

    python3 -B ci/combined36-d04-consumer-draft/test_check.py /complete/repo -v

In exact detached disposable source, check/prepare/verify:
    python3 -I -B ci/combined36-d04-consumer-draft/check.py check --ref <full-ref>
    python3 -I -B ci/combined36-d04-consumer-draft/check.py prepare --ref <full-ref>
    python3 -I -B ci/combined36-d04-consumer-draft/check.py verify --ref <full-ref>

The checker reconstructs source only, with one independent temp patch,
exact pre/post mode/hash, full reverse and reapply; never modifies working
tree for check. Prepare uses exact reviewed predecessor's source-only
helper, only in a clean detached ref. Verify rejects extra tracked or
untracked sources, including D04 diagnostic test, and tampered products.
No new Swift host fixture necessary for this source-only stage; native
selected-rack consumer behavior remains unverified.

Three offline tests PASS (29.716s): actual frozen b9 and descendant
ddc343e7588b15163ce095b8be16c9a2234762ca complete previous reconstruction,
exact 36 output hashes, source callback identity, exact reverse restores
old 35 accepted by old gate, reapply accepted by new gate/old gate
rejects 36, repeat prepare rejected, diagnostic/dirty/patch/manifest
tamper rejected. No Swift or UI execution.
