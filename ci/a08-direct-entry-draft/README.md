# A08 direct current-anchor note entry (ordered combined36 successor)

ROADMAP A08 requires shared note/Atlas panel with distinct direct entry and
initial focus, and direct note extract editing. Actual old `compare-notes`
button only calls `enter(.notes)`; a second `paired-note` click is necessary
before the existing editor. Existing Folio/ReadingModeVideo fixture expects
that historic two-step path; do not relabel or overwrite those tests.

This candidate addresses only the dedicated fixed comparison toolbar note
entry. The exact one-path `ReaderScreen.swift` patch calls existing `.notes`
entry then opens the existing exact current-page editor, with no autosave,
new record write, source quote reconstruction, layout, or graph change. Guard
valid anchor and no active draft; clear transient quote selection so current
anchor's existing annotation/original editor rules are the only source. The
existing cancel/save closure returns to the same shared note pane; explicit
Atlas entry still uses `.atlas` and fresh `.sky`, and internal tab switching
still only changes the shared pane, not an automatic editor. Existing
page-note chooser, continuous/imported paths, E02 Canvas quote handling,
ReadingNote/StarAtlas/note storage, prior source and receipts unchanged.
This is deliberately not a redesign of duplicate internal note controls or
knowledge relationship logic, and does not claim complete A08 acceptance.

Exact prior actual compiled combined36 purge/filelist candidate run52008882181,
activation `78e94919ff2500b96f36e271248faf99b0763621`, tree
`6d0a2ebc1246d6cae466db487b587b5fe17bb7c0` (historic strict compile only);
reconstruct using `ci/combined36-purge-filelist-draft/run.py prepare` before
this new patch; formal repo 1cede001 stays unchanged. Same 36 product paths,
complete previous map `29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f`,
ReaderScreen pre `0a15a1036836b55a3dc5cb0a2e9c6a5e1bd3817b12302615e7de412ae2174b91`,
post `edb3a5fad3830855c2f16d9b8d5de132fba20ad0ea471f30ffdf8a81c0b38aa3`,
complete successor map `5e8a28e2ea276d957037b4e2c61ef69d8244ad1ebec73884172f46c8cf9613e2`.
New native fixture source only in addition (not a 37th formal changed
product path); exact old 35 other postimages and historical tests retained.

Install these five files under `ci/a08-direct-entry-draft/` on a future
source-only commit; verify in exact clean detached disposable candidate:

    python3 -I -B ci/a08-direct-entry-draft/test_source.py . "$PARENT" -q
    python3 -I -B ci/combined36-purge-filelist-draft/run.py prepare --ref "$ACTIVATION"
    python3 -I -B ci/a08-direct-entry-draft/prepare.py prepare --ref "$ACTIVATION"
    python3 -I -B ci/a08-direct-entry-draft/prepare.py verify --ref "$ACTIVATION"

Source-only local gate checks real prior reconstruction, exact 36 postimages,
only new test path, actual patch apply/reverse, unchanged editor/tab/source
logic, missing/tampered source and extra product failure. Verify gate is for
pre-build source only; a future host must independently check exact known
generated plists, native SwiftFileList, actual binary/test, original recordings
and cleanup, not treat source-only verification as actual compile.

Distinct successor actual XCTest selector
`DuoReaderUITests/A08DirectEntryUITests/testDirectNoteEditorAndAtlasInitialFocusReturn`.
Uses existing curated `雾港来信` fixed comparison viewport fixture (`-folioLab`,
`source=fixture`) and actual native UI gestures, not physical hinge sensor.
One tap on direct notes must show current page-two editor and literal quote;
type discarded draft, cancel back to notes; direct second entry empty, save
actual text and return to same notes pane/anchor. Close to restored two pages,
direct Atlas sky/related topics (no editor); internal notes tab doesn't auto
open editor, explicit existing paired-note opens exact saved value, cancel;
internal sky and close restore anchor2. No private state write or injected
selection, no native actual results claimed; `-studySample` uses existing
historic fixture's page-one annotation only, not the target new note.

Native source compilation and actual tested UI/reflow/return remain pending.
No native workflow, remote push, paid host, original media or historical
fixture changes. No optical or physical-device capability claim.
