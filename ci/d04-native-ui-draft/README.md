# D04 actual UI acceptance + separate stale selected-rack consumer (dormant)

Exact reviewed parent f4d6c11be6be567ace445b85dcec30615169b897,
formal tree unchanged. Actual combined35 source check/prepare passed:
existing 4 F04 source checks, D04 actual model extraction, exact 35 paths.
No Mac Swift, simulator or native receipt was executed here.

Historical #359 isolated model 6→7→6 and custom first-book/floor clamp;
#360 actual nine-floor navigation/fold/return, #362 actual one upper rack
move/archive/collapse/recover were separate. Existing DrawerTests twinProof
route constructs exactly two synthetic local TXT originals and actual
catalog in disposable temp root with `-fiveRackTest -twinProof`; prior
real phone/Duo twins UI checks A/B location/swap, not archive removal.
The new fixture uses that exact established synthetic fixture, real hall
and normal multi-select/confirmed archive UI only. No injected defaults,
parser/import/direct mutation, physical hinge or real external file claim.

## Two independent source scopes

Combined35 includes D04 producer correction suppressing invalid removal
focus. New source review found a remaining concrete consumer gap: if B
was already selected when its last book is archived, `LibraryView.section`
stays B; revision handler refreshes records only. D04 prevents a new visit
but the invalid old section still filters all cards and marks disabled B
as arrived. Similarly when floor2 selected A collapses to ground, A direction
is reused by unrelated group. Narrow separate patch captures selected rack
identity (floor/direction/group) on personal-management opening, clears old
filter/steering only if revision changed, no new valid focus, and selected
rack no longer matches. Preserve valid A when B disappears, valid explicit
arrival/selection, current course, picker roundtrip, note/audio, bookstore,
3D and source/transaction semantics. No global change. Exact formal
LibraryView.swift 34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1
-> 1e1bf8f9d025257238b8bf4fc1aa8ca2083459dc7b5b9034b525d2ff0dc78826.
LibraryView is untouched by combined35; ordered product scope becomes 36.
No old source patch/gate changed; unrelated D10 workflow unchanged.

## Native case matrix (each one separate disposable fresh job)

- `DuoReaderUITests/D04RemovalFocusUITests/testPhoneRemoveLastBFromSurvivingA`
  producer-only combined35 + test fixture (36 total paths). Navigate actual
  Orbit1 2-A01, verify B 2-B01, archive B through real management and alert;
  A remains arrived/visible, B/C/D disabled and unselected. Directory B
  gone, A exact. Choose unfiltered floor2, archive last A, floor button gone,
  four base zones/front cards visible, no selected direction. This proves
  the existing producer candidate's previously untested case.
- `DuoReaderUITests/D04RemovalFocusUITests/testPhoneRemoveSelectedRackAndCollapse`
  combined35 + new consumer patch + test fixture (37 paths): initially B
  selected, archive B, no disabled selected B; directory surviving A; select
  A then archive its last book, ground unfiltered. Separate regression.
- `DuoReaderUITests/D04RemovalFocusUITests/testDuoCoverRemoveSelectedRackAndCollapse`
  same consumer source on actual Duo simulator hinge 0; exact hinge exists
  and remains 0. No fold/unfold claim or duplicate prior #360/362 proof.

Each case checks exact two catalog rows/count, selection/confirmation,
trash increment, survivor address, absent directory row and floor collapse;
actual stage timestamps and unmodified XCTest screenshot attachments are
private evidence adjunct only, not strict original recording proof. Future
runner must pin exact case/commit/device/toolchain, preserve original native
recording, independent encoded ledger and strict full decode, private
ciphertext-only receipt and exact cleanup. No future runner activated here.
Do not claim actual imports, recovery of synthetic mismatched digest names,
optical 3D success, physical hinge, or acceptance before native test.

## Exact dormant source preparation

In dedicated detached checkout, first existing exact combined35 prepare:
    python3 -I -B ci/combined35-compile-draft/run.py prepare --ref <ref>
Then separately apply exactly one case's pinned test/consumer layer:
    python3 -I -B ci/d04-native-ui-draft/prepare_native.py --repo <repo> --ref <ref> --case <full case above>
Only producer can omit consumer patch; selected-rack cases require consumer.
Returns exact existing35 and new path SHA map. Full old35 source replay,
exact formal inputs, new fixture pin and patch/postimage, no extra prepared
paths. Old gates remain immutable. Future wrapper needs pin own files and
strict new scope/app/receipt policy; no code here dispatches or builds.

    python3 -B ci/d04-native-ui-draft/test_prepared.py <complete_repo> -v
Actual five offline tests pass: producer 36, consumer 37 and reverse,
Duo separate case and repeated prep rejection, wrong case/drift rejection,
actual existing twin source and archive control bindings. No Swift compiler
locally; native case source not compiled or executed. No root checkout files
changed, no push, no workflow activation.
