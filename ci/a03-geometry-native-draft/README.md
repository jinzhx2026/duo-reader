# Dormant A03 actual SwiftUI RTL-safe geometry acceptance fixture

No product A03 change. Exact formal `1cede001a6f0767e31b81f4980e47b206ff31c60`,
apply current A03 `reader-tools.patch`, then `rtl-comparison.patch`, then this
simulator-only `fixture.patch` in disposable generated checkout. HingeBookWindow
pre `8770c001807f378f4c3aa0506c2f7a612a46d8e9a63dde2e637dbda2ea7d301b`,
post `144173afa1a423c57e414d5edaaed24d69d2e4ccbfba0076eb5222b2d8fc6a3c`.
Copy `A03GeometryTests.swift` into DuoReaderUITests in that checkout only.
No existing UI test, product patch, workflow or recorder modified.

Use an actual suitable landscape native simulator host with sufficient
unscaled frame; host-too-small fails. The fixture calls the real existing
`HingeBookWindow.content(sample,insets)` reader route, no fake toolbar,
no coordinate hit, no scaling, explicit synthetic layout direction inside
actual reader. Marker centers measure exact viewport origin and width;
fixture values do not claim actual safe-area/hinge sensor evidence.

Two exact selectors, independently schedulable, not activated:
- `DuoReaderUITests/A03GeometryTests/testAsymmetricPhoneLTRAndRTL`
- `DuoReaderUITests/A03GeometryTests/testAsymmetricFoldLTRAndRTLNotes`

Each has an LTR reference, RTL actual fixed reader margin→tools→settings→close
and unchanged original page state, RTL actual directory→continuous mode,
flow restore→real pins sheet→focus and unchanged actual page/original/offset/
total/spread. Fold also actual notes comparison→same left physical pane→close.
Every real unique button AX frame ≥43.9, per-frame safe containment and actual
hittability (except explicit disabled flow-previous at first anchor), no
hit target overlap, command union centered in independent expected physical
range. No screenshot-only acceptance, fake slider, or coordinate gesture.
Physical expected X ranges relative to actual measured fixture: W400 LTR
[0,270], RTL [130,400]; W700 active crease x400–420 LTR full [0,400], RTL
full [100,400], notes LTR [0,388], RTL [100,388]. Require actual viewport
origin independent from candidate's calculated region. Both screen and
source anchors remain native gates, not proven offline.

Prior existing `FolioTests`, `PhoneLayoutTests`, and `ReadingModeVideoTests`
cover real/ordinary symmetric viewport, current page and ordinary rotation;
none covers asymmetric logical safe insets + RTL physical fold, so this
is a distinct acceptance contract rather than re-running those tests.
Existing `-folioLab` passes no safe insets and scales the viewport, therefore
cannot prove real 44pt targets for this particular case.

Imported path deliberately not seeded here: next separate actual Files TXT
receipt can opt in to `-a03GeometryFixture` and `-a03RTL` on actual reader
launch after ordered D10 import-toolbar candidate (and keep genuine donor,
system selection, archive and original ledger evidence unchanged). Attach
same unscaled AX helper to the actual owned reader: unique `owned-tools`
margin, actual `owned-close`, `listen-now`, `收起` commands when applicable;
assert actual original paragraph(s), same host persisted ReadingRecord
anchor/revision before and after tool reveal/dismiss, no duplicate archive.
Do not use historical `-collectionFixture` synthetic source as real Files
acceptance, do not repeat accepted TXT merely for this visual case, and do
not infer exclusive scroll from two short simultaneously visible paragraphs.

Offline three source-bound tests passed (`DUO_READER_REPO=<repo> python -B
test_draft.py -v`), including actual ordered patch application and exact
pre/post, unscaled actual route/AX source checks, countermodel of reflected
RTL physical margin. No Swift compiler in current executor; actual iOS
compilation, fixture marker AX behavior, frame/hit targets, and genuine
native acceptance remain unverified. No dispatch, push, native run or
active workflow changes.
