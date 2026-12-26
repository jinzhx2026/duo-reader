# A06 owned-text reading appearance and settings scope (dormant)

Exact public base b8d13731ef26871b412385d8c021d0c816edcc21, tree
96e9a21549a097dcb06ef906120926cb61505df4. Independent checkout only. Actual
owned TXT/EPUB/DOCX `VolumeText` is reached from ShelfView after real import.
Home's general desk persists `desk.points`, `desk.stock`, `desk.dim` and built-in
ReaderScreen consumes all three. Owned text instead always renders white paper,
fixed-title fonts, has no reader settings entry. Therefore home setting changes
silently do not apply on the owned reader path. This is a concrete source-path
functional gap, distinct from historical A06 reverse-home phone hit-test gap
(still not diagnosed by these source changes). PDF native page renderer remains
separate and is untouched; no claim its appearance supports font reflow.

## Scoped candidate

`owned-appearance.patch` modifies exactly PersonalShelf.swift (VolumeText
only), LampSettings.swift (ReaderServiceDesk only), adds pure
OwnedReadingAppearance.swift. Consume existing shared paper/brightness/body
point keys in owned text; preserve Dynamic Type by scaling its body/heading
metrics, retain heading distinction and actual visible-em dwell threshold.
Clamp persisted points/dimming to existing controls' permitted values. Add
accessible reader-only settings entry; actual appearance value is exposed
from the same renderer's binding (not a visual color or layout proof). Use
ReaderServiceDesk(.page, .ownedText) which shows only paper/font/brightness,
no layout switches or global flow reset that don't apply to owned continuous
paragraph reader. Existing home/full reading and hearing-only routes remain
unchanged. No changes to PDF, source bytes, parser, notes, index, audio or
privacy policy. Opening settings captures the current paragraph target, blocks
dwell and transient progress save while modal/anchor handshake pending, returns
to that target and hides tools on dismiss; no explicit new read/citation
record from settings. Actual nonzero scroll restoration/visual geometry
must be checked later; no assumption that SwiftUI anchor binding guarantees it.

## Actual user-entry regression fixture (dormant)

`prepare_fixture.py --repo <complete_repo>` emits deterministic complete
`OwnedReadingAppearanceTests.swift` from pinned real donor/FilesRootTests
source and the previously actual-tested semantic save/reader root helpers
(no generic Browse ancestor assumption, preserve actual source selection).
`home-before.swift.txt` adds actual home gear -> all three tabs -> reading
font 24/warm paper -> close. Same fresh test case performs actual donor export,
real Files exact TXT selection/callback and original two paragraphs. After
owned-tools opens, `owned-after.swift.txt` checks actual renderer binding,
reader-only desk, absence of unrelated tabs/layout controls, updates 22/mint,
returns to original paragraph, rechecks binding and listening entry, actual
close back to library then reverse home gear/read tab verifies same persisted
values, with real isHittable readiness (no bypass). Unique native case
OwnedReadingAppearanceTests/testRealFilesTXTSharedAppearanceScope; independent
runner/receipt gate would need separate reviewed activation; retained D09
clip handshake, not existing case or old native pass. Private visual original
inspection and nonzero anchor variant still needed. No native/SwiftUI compile
or actual device/UI result yet, and no proof of historical phone reverse issue.

## Integration conflicts and verification

D10 ordered-import followup touches the same VolumeText start/tool/BookPaper
context. Other TXT note/resume, DOCX and citation callbacks may also touch
PersonalShelf. This is **not** a D10 or A03 geometry patch; no PaperTools,
ReaderLayout, ReaderScreen, import path or D10/A03 draft files changed. The
extra owned-tool command requires later combined geometry/row review and an
explicit rebase with any applied sibling patch, not blindly stacking hunks.
LampSettings prior voice/speaker implementation byte-identical. A06 changes
only reader desk scoping and shared visual preferences, not C02/C03 audio.

    python3 -B ci/a06-owned-appearance-draft/test_candidate.py <complete_local_repo> -v

Four exact offline tests passed: source gap, exact patch/scope and unaffected
other source, scope/default reset, anchor/dwell suppression and deterministic
full real UI fixture generation. Fifth pure Swift policy fixture skipped on
Linux because no Swift compiler; test checks point scaling at Dynamic Type,
clamping and fixed-layout scope. Actual UI fixture **not run**; user-entry
verification requires later reviewed native test. No push/activation/native
work or live user library. No claim A06 closed.
