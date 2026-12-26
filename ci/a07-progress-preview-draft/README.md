# Dormant A07 directory progress preview cancellation (ordered after final34)

Exact public base 5b10b7f0379fd83638dfc2634f7be90ba3a787a6. Actual
third-batch check and prepare reconstructed its frozen final34 paths and
proved source hashes; no cloud compile or native execution here.

The original `ReaderScreen` says changed display invalidates unconfirmed
selection, but only observes `layout.spread`. A 402x874 to 874x402 real
ordinary phone window stays single, and a 1000x912 inner window with
vertical→horizontal division remains spread while `stacked` changes.
Both therefore miss that observer and leave a pending slider selection
eligible for Done. Existing switch-scrub test toggles open↔closed, not
same-spread transitions. This is a deterministic source/state gap, not
an assertion that the new native case has already failed or passed.

The narrow candidate observes `ProgressPreviewDisplay` (orientation,
spread, stacked), captures it on actual directory entry, cancels when
it changes, and requires exact current/opened context and valid target
in the Done action before writing the committed page. A dismiss or
explicit cancellation clears pending state; slider still writes pending
page only. Existing spread-change comparison/atlas reset remains exactly
unchanged except equivalent centralized pending-state clearing. Same-axis
ordinary hinge angle/active seam/size changes do not discard the preview.
No new navigation or imported/PDF reader changes; same-orientation resize,
180-degree rotations and physical display identity cannot be inferred by
this topology and are not claimed solved. Existing directory direct
row entry is intentional immediate commit and unchanged.

Exact ordered path overlap is ReaderScreen.swift from second batch A03;
third batch leaves it unchanged. ReaderLayout and all 33 other final34
paths are byte-identical. New pure ProgressPreviewDisplay.swift yields
35 final paths. Existing 30/34 gates remain immutable; future ordered
source/compile gate must explicitly pin 35.

- ReaderScreen.swift c2862ccf2417c1011a910e001abb9a146b69184cbca50119c70524da2ebf8832
  -> 1b17f6ad410d28d03eb9f6eba44baffabd517b3416500bae206312754170ce6b
- ProgressPreviewDisplay.swift absent -> f64a4c31281886d0b8eec8c97f3110bafb7cde2c6ec649d8c3378b7a3e57a5ac

    python3 -I -B ci/a07-progress-preview-draft/test_ordered.py <complete_repo>

Actual offline passed: previous final34 check+prepare, exact scope,
ordered patch and postimages, actual observer/guard/source path, unchanged
33 prior paths, full reverse reconstructs all 34 and reapply yields 35.
Four existing F04 source regressions also ran as part of source preparation.
The new pure Swift host fixture uses actual ReaderLayout, ReadingWindow,
ReadingRecord and ProgressPreviewDisplay, including both same-spread
transitions, same axis/active seam stability, nil/out-of-bounds rejection,
confirmed progress and seen history. Not executed on Linux (no compiler).

`ProgressRotationTests.swift` is a separate dormant native fixture based
on existing actual ProgressVideoTests controls, standard phone orientation
and real library volume-2 entry: fresh disposable iPhone, page1, scrub
12 and cancel, actual landscape transition with preview open, actual
portrait transition with preview open, verify original anchor and atlas
seen count, confirm 12, verify history and terminate/reopen same book.
No simulator lab/fixture or defaults injection. Requires a new checked
native runner/strict receipt, no old run relabel. Genuine application UI,
orientation under sheet, actual atlas count and persistence still untested.
No product path, workflow, remote branch, or old candidate modified.
