# D04 exact extracted Swift purge helper/body host fixture (dormant)

Official source freeze f9111e032d1734ff9175d69ae90ecb6b086a7171 /
058705dda895f79dec58fc388b2428ca6f88b626. Existing source/patch manifests
and exact previous reconstruction are pinned, not previous native tests.
Actual36 postimage 9a1a747bd1221735fb979834fd43e5b08413cf274d51c97cf18adf8d99d89b2e
and D10 combined postimage 9caf56af6ea4dac07f654e0e74419ce34a11d8630ca36562ba8ef17fd71ebaba
contain byte-identical helper and purge region, SHA256
d24849fcfe65fe859a1f9536d5959c952e70cf711d8b3ead2a20e82046c88d89.
Template f97dfb3eb3d26f6bc7ae29c36f336c1a8c4a8283dd74a65e1b9a052bdd4758ec;
generated Swift ae38e2d52f017c70cff3d432e58c4557f5a463d33ffd614b938954d638e94eda.
Exact insertion, no rewrite of actual helper or purge body.

This deliberately does NOT instantiate CollectionStore or use app
Documents, manifests, preferences or UserDefaults. A synthetic harness
provides only the identifier/file/jacket fields required by the exact
purge body, an in-memory catalog change probe and lexical
typealias UserDefaults = SyntheticDefaults logging selected key calls.
Real Foundation/Darwin leaf deletion executes only in a new owned UUID
temporary directory. The catalog/key probe verifies actual extracted
control flow and publication-call ordering, not actual app storage,
durability, crash consistency or hostile parent-path races.

Cases: original directory refuses recursive deletion with child sentinel
and simulated accepted rollback; selected A jacket directory remains
best-effort while A original is removed and B unaffected; normal valid
leaves; missing original/jacket ENOENT; dangling links removed; links
to B leave B's original/jacket unchanged; initial simulated manifest
publication failure retains both A leaves with no key changes; actual
non-root directory permission failure must roll back, never count as
success (root host fails rather than silently skipping). Each case
checks B raw bytes, B keys and live membership. No real user material.
Existing D04 UI/physical/producer/consumer or earlier host tests not rerun.

Source only (no Swift):
    umask 077
    python3 -B test_contract.py /complete/local/repo -q
    python3 -B prepare.py --repo /complete/local/repo --out /private/fresh-stage
Stage is one exact generated PurgeHarness.swift, never product checkout.

Future authorized exact arm64 Apple host Xcode27.3/27C47, selected macOS
SDK checked by the independent runner. Compile only generated source
with Foundation/Darwin actual macOS SDK, then execute only upon compile
exit0, exact binary provenance, non-root fresh host:
    xcrun --sdk macosx swiftc -swift-version 5 -Onone -parse-as-library -sdk "$MACSDK" PurgeHarness.swift -o purge-leaf-host
    ./purge-leaf-host
Require exit0 and exactly one expected stdout marker:
D04_EXTRACTED_PURGE_REAL_LEAF_SYNTHETIC_ROLLBACK_OK

No actual Apple Swift compilation/execution, app, native/device, provider,
push or real preference/user-data operation by this source author.
