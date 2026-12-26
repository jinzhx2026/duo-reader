# D05 ordinary-phone actual category draft UI (dormant)

The frozen ci/group-draft-d05 candidate already has actual host Swift and
formal app compile evidence. Historical #375–377 already exercised rename,
move, book assignment and motif identity on phone and Duo. Do not rerun those
as new feature proof.

The problematic stale-edit conflict itself is not reachable via the normal
single-scene phone UI: GroupEditor presents GroupForm in a modal sheet; delete,
reorder, alternate editor and new-group buttons are behind the sheet. Existing
classification mutations happen synchronously on the MainActor; normal
incoming book processing and organize modify volume assignment, not group
name/keywords. The shared WindowGroup is not evidence of an actual supported
multiwindow race on the chosen phone; no other real path was established.
Do not fake the conflict by writing a store/defaults file, adding a debug button,
turning the modal into an overlay, invoking the reducer from XCTest, or
injecting a second scene. Existing Swift policy tests cover stale original
removed/changed, ambiguous ID, create collision and reorder. No new UI claim
for those model-only counterexamples.

This distinct native case uses the already demonstrated disposable
-fiveRackTest -twinProof route (Orbit1 and Orbit2 synthetic TXT originals,
existing group IDs orbit-d05 and orbit-d14; no external imports). Only real
normal user actions: management→classification→new form. Check blank and
whitespace disabled, actual 25-char error, 24-char value ready but Return and
Cancel must not save. Open a fresh create, enter same boundary name and
duplicate uppercase/lowercase keywords; real Save creates exactly one visible
new edit row with a new UUID, normalized "orbit · draft"; same form reopens
with normalized "orbit，draft". Open original A, try the new title lowercase:
actual case-insensitive duplicate disabled and warning; enter a valid distinct
edit but cancel rather than save. Reopen original A to verify unchanged.
Management re-entry in the same process retains saved UUID/name/keywords, both
original group names and both book assignments 2-A01/2-B01. No repeat of
rename/reorder or motif comparison, no cold persistence claim: historical
test fixture uses a fresh temporary root every process, so relaunch would
not be a valid persisted classification check. No physical/dual/fold claims.

Stage screenshots and timestamps are private adjuncts, not original-video
proof. Future isolated exact native runner must select actual iPhone 17,
27.3/24C64/arm64, one case only, require original full capture and original
encoded/decode strict gate, exact original fixture and native source manifest,
cleanup and ciphertext-only receipt. No native workflow or trigger here.

Source preparation: exact frozen D05 2-path candidate only and one separate
new XCTest source (3 changed paths). Exact formal tree 1cede001 held,
immutable historical GroupEditor patch and fixture/entry sources pinned. Use
a dedicated detached checkout of the committed draft and exact full parent:

    python3 -I -B ci/d05-native-ui-draft/prepare_native.py --repo . --ref <FULL_SHA> --case DuoReaderUITests/D05CategoryDraftUITests/testPhoneCategoryDraftValidationAndConfirmation
    python3 -B ci/d05-native-ui-draft/test_prepare.py <complete_repo> <FULL_SHA> -v

Offline source tests include actual exact apply/postimages, historical five
synthetic source regression tests, and wrong case/ref/dirty/committed source/
fixture drift negatives. No actual Mac Swift/Xcode, XCUITest, or UI executed.
