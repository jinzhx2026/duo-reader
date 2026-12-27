# E06 R1 isolated passive SwiftUI layout observation candidate

This implements only the first diagnostic stage from frozen renderer
contract 89241cc6 / 17cac722. Exact source review parent 060547bb /
fa677658. It does not modify formal paths, introduce recommendation UI,
observe source ranges, or establish glyph ink/panel pixels/reading/end
event. No renderer substitution. Actual Apple compile/native unexecuted.

Exact existing E06 independent37 map c0bf450514700006fe9cddfbcd65bfe47892ad376084c9fa8196b51a14e40d66
is reconstructed by existing frozen runner. Only two disposable source
postimages: PersonalShelf pre 07e4a1a1… → 8b7fecc291fb196abf1364386b1f70da3371984a8e78690417cf17a1c85b525c;
new E06R1LayoutProbe.swift 979a937b4792efe5222bb9529210e6d895ca80168231799fac30dd8fbe04b172.
Three exact inverse-checked VolumeText hooks: derive fixture-enabled bit,
use unchanged Text initializer with a paragraph tag only when enabled,
retain exact original scroll phase assignments and attach passive
observation of the same actual scroll/geometry and actual Text.LayoutKey.
No existing font/style/layout/controls/annotations/dwell/keep/position
changed. New helper simulator-only, intended only for disposable 27.3
diagnostic compile. No production target application or default change.

Activation restricted to exact already generated valid.epub SHA
f0ddad0c0292767329da59d3e3939d3c7475906465e5ec69a6e75c0aed72568e,
actual seven normalized paragraphs and one explicit
-e06LayoutObserve=<canonical lower UUID> argument, one report per app
process. Future actual run must verify original file/catalog/digest
before invoking reader (stored digest alone is not external freshness).
No other books/text/log content. No source character offsets from
SwiftUI opaque layout indices. Actual tagged line/run typographic boxes
relative to resolved Text.LayoutKey anchor, observer global frame,
existing ScrollView global frame, truncation, slice counts, duplicate/
missing/mixed tags, phase old/new actual contentOffset, and current
visible tools/settings/background/closing/appearance/requested anchor
facts. Occlusion flags are observations, not effective visibility or
physical presentation; no source/quote access is emitted.

The transparent overlay has no drawing or hit/accessibility targets;
input is same actual SwiftUI layout; no state writes in body. Immutable
sample is recorded only on actual changed observation, scroll phase
callback preserves original action order. Journal bounded 96 events,
line/run/slice limits, finite geometry, no per-frame disk I/O; only one
exclusive bounded JSON write on actual view disappearance. Cap, missing,
partial, stale or malformed diagnostic is never a reading claim.
No explicit flushing in close/app termination/other UI actions. If the
view does not genuinely disappear or process dies, report may be absent;
fail closed. Exact geometry and all source facts require native review,
and test-only annotation/overlay may change layout timing; do not claim
passive parity until measured. Typographic boxes are not ink bounds.

## Next smallest actual case, not implemented/activated here

1. Prepare exact disposable E06 source and helper; verify complete
   App/Share/XCTest Swift filelists, generated plists and real Apple SDK.
   Compare same source reading path with no probe flag vs fresh launch
   with only probe nonce; no scripted viewport/reader flags.
2. Actual normal Files import of exact existing synthetic valid.epub
   (or separately labeled previously-approved seeded fixture if Files
   provider unavailable), verify actual seven rows, original unchanged,
   same exact catalog/paragraph record. Do not claim Files when seeded.
3. Open from normal shelf, real initial position; scroll slowly through
   tall paragraph 3 (350 characters) so clipped and full actual layout
   configurations are represented, then rest on later row. Actual
   open/close ordinary paper tools/settings, background/foreground and
   return, ordinary close to shelf. No alternate text renderer or
   injected source range.
4. Preserve uninterrupted untouched native capture through actual
   operation and strict sample/raw receipt/owned cleanup. Independently
   compare original two runs for text line breaks/font/spacing, position,
   AX row IDs and tool hit targets; instrumentation is not accepted if
   visual/anchor parity changes. No inference from typographic bounds.
5. Read exact private tmp report after normal close before cleanup;
   bind same run nonce, actual app PID, commit/build/source and actual
   original film/clock/operation stage. Replay below only shape; require
   independent real receipt authorization and actual source match.
   Review actual layout samples with line/run boxes and scroll phases,
   missing or capped report remains inconclusive. This proves R1
   observation only, NOT E06 source coverage, read dwell or chapter end.

Offline source check (actual reconstructed Git sources):
    python3 -I -B ci/e06-r1-passive-layout-draft/test_source.py "$PWD" -q
    python3 -I -B ci/e06-r1-passive-layout-draft/test_observation.py -q
External staging (no repo edits):
    python3 -I -B ci/e06-r1-passive-layout-draft/prepare.py --repo "$PWD" --ref "$REF" --out /fresh/external/diagnostic
The staging contains only the two postimages and exact diagnostic
manifest, not an installed app or full build. Future reviewed isolated
build must apply these to the exact E06 independent37 prepared source,
not formal source or unrelated combined E01/E06. No new actual run,
workflow, receiver/secret access, or push here.
