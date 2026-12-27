# Independent B10 / C-preview / D10 / F03 optimization group37

Dormant source/compile-only runner (no workflow). Exact official six-candidate
source 226cae75d6d1144993e5d08d6ae1812d5e6ab1ea /
8d56ac14549d661157cc9c097b18ba10463f800d. Exact prior actually compiled36:
78e94919ff2500b96f36e271248faf99b0763621 /
6d0a2ebc1246d6cae466db487b587b5fe17bb7c0, actual run52008882181;
map29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f.
This group is independent from Group39-A/B, Group37-C, A09, E07, A02,
A06 and the future42 composition. Do not stack onto that future42 map or
replace the A06+C separately reviewed LampSettings composite.

Five mutually exclusive changed existing product files. ClosingJacket
was not one of the prior36 audited paths, but is an existing formal App
source. The others replace only four prior audited paths. Exactly 37
audited paths (36 App plus the same existing one XCTest); no new or deleted
product file, Config/Share/project/other XCTest changes. 32 prior audited
postimages remain byte-identical. Individual scope and maps:
- B10 ClosingJacket: 975a41fbf5f438353d6ed6e20a4dbb8cbe4f7be47ecd8a5379f583de924e9d65
- C preview LampSettings: df0994c4854f4ba45a82f8882e829028963ef4ecd52f1403c684aa7141527af0
- D10 CollectionStore: 2b3ef7dcd736dcb8352a2851ae0d963c19b6394aac27d94bc3cb2cd9ffba912d
- F03 CollectionPassages + PassageIndex: 5b21bee20d3b16a81aa6239474d785f17f02a4c70b1700a327593810a118a2b7

Exact grouped37 map
29573c15e7ce401b3d59f9df40496d04bd32ec91d8fef9681d29a6de5d776769.
All four original package trees and all fourteen files, including
independent tests, patch bytes, README and sole fixture are pinned to the
official source freeze, not a copy or substitute. Original actual36 loader,
workflow identity, scope and exact generated plist/SwiftFileList verifier
remain unmodified. Each patch is applied separately in scratch over exact
common actual36/formal B10 postimage, reversed then reapplied, checked
against its own isolated map, then only its exact disjoint source bytes
are assembled. No speculative cross-patch or formal product write.

## One new actual host only

F03 imports Foundation, CryptoKit, Darwin in actual CollectionPassages;
Foundation and SQLite3 in actual PassageIndex. The original ColdCountCheck
fixture supplies the only other referenced product type, a synthetic
ImportedBook.open(_:).paragraphs parser adapter as in prior actual F03
fixtures. It imports Foundation, CryptoKit, SQLite3. Compile exactly those
two whole prepared production source files plus the original fixture,
Swift5/macOS SDK, -parse-as-library, -lsqlite3. Do not compile real ImportedBook
into this host (duplicate type), do not claim actual parser/UI/real-user-data
coverage. No full ReadingWindow, ReaderLayout, SwiftUI or ZIPFoundation
support is referenced. A separate actual App/Share/XCTest compile includes
the real parser and all product files. Host preparation binds the exact
two prepared postimages and exact fixture SHA56a3515d9c7fa1e729d720a6ba358efaea85d9a1ed70dc237dcab22ed3cdbf03.
F03 host compile failure must not execute the fixture. Actual marker
F03_COLD_COUNT_SOURCE_REPARSE_OK once. B10, C and D10 only have source
projections in these new candidates; do not fabricate additional host
outcomes, or re-run any of the previous fifteen actually passed fixtures.
D10's unchanged ArchiveRecoveryPlan existing predicate is reused, not
another actual host execution; independent guard-contract source check
kept. C's ReadingLamp and StudioPlayer exact postimages unchanged; F03
actual ImportedBook support unchanged and original source revalidation,
literal search and prior FTS repair unchanged.

A later authorized actual compile invokes only the sole new F03 fixture
and strict app compile independently, requiring both success, exact 36
App/1 XCTest compiler input record counts, and the two known generated
plist SHA256s twice. Public final compile marker
COMBINED37_B10_C_D10_F03_NEW1_AND_STRICT_APP_OK.
No native app installation, UI, audio, original film, actual index parser,
hardware or 169-book performance claim. F03 cold count migration and
performance still need later native measurement; D10 invalid history
startup actual tests, B10 four quiet cases, C real route loss and interruption
audio remain separate.

## Dormant source checks

In actual clean detached source clone, exact ref with frozen four packages:

    python3 -I -B ci/combined37-b10-c-d10-f03-compile-draft/run.py check --ref "$REF"
    python3 -I -B ci/combined37-b10-c-d10-f03-compile-draft/run.py prepare --ref "$REF"

Prepare uses existing exact disposable detached scope gate. Never apply
to formal working branch. Separate new local test:

    umask 077
    python3 -B ci/combined37-b10-c-d10-f03-compile-draft/test_run.py . "$REF" -v

Original independent tests preserved and unchanged, callable on clean
candidate clone:
- B10 test_source.py, C test_source.py, D10 test_check.py (source only).
- F03 test_cold_count.py includes one optional actual Swift test on Apple.
  To use as source-only regression on Apple, select explicit five
  Tests.test_atomic_rollback, Tests.test_exact_source_contract,
  Tests.test_legacy_and_orphan, Tests.test_old_false_positive_after_cold_tail,
  Tests.test_wrong_count_revision_and_gaps (do not invoke test_actual_swift
  additionally; actual fixture belongs to this group's sole host).
The new grouped source tests do not rerun any previous actual host.
No native compilation has been attempted here.

A future root-authorized Mac-only invocation after reviewed outer:
    python3 -I -B ci/combined37-b10-c-d10-f03-compile-draft/run.py compile --ref "$REF"

No activation, workflow draft, actual Mac allocation, product merge or push
in this handoff. A09 and E07 stay separate.

Final isolated tests on exact official226cae75: 5/5 PASS13.585s.
Actual detached source check and prepare + complete exact 37 prepared
disk scope, actual prior36 map/reconstruction, all independent forward /
reverse / reapply patch bytes, tampered frozen patch rejected, mocked
strict compiler report count/duplicate/plist drift rejection, mocked
exact two-source+fixture host command and failure skip, mocked strict
App continues independently even on failed host (no fabricated pass).
These are offline source tests/mocks, not Apple Swift/App/native execution.
