# Return controls candidate (disposable native checkout only)

HEVC run 51890596795 reproduced an invalid accessibility activation point on
the visibly restored personal-shelf button after the owned reader closed.
The actual EPUB import and 16-paragraph traversal completed, persisted
anchor was nonzero, but reopen was not attempted. Native XCTest failed;
device shutdown also timed out. No assertion substitutes a coordinate tap.
Both original HEVC recordings decoded with strictly increasing PTS,
but this aborted case does not establish a complete acceptance.

The current view switches identity only on the personal-shelf Button
when controlsReady flips, while both preview and live console occupy the
same structural branch. Candidate `controls.patch` isolates that switch at
the console level: live console only if controlsReady; visual preview
separately inaccessible and non-interactive. It retains original preview
visibility, layout/controls and return clock, removing the inner Button
identity swap. The AX explanation is a hypothesis, not a proven root cause.

`ci/epub-d09/run.sh --return-controls` applies the exact pinned EPUB restore
candidate and this independent LibraryView patch in a fresh checkout;
existing exact test and actual user selection, normal taps, observed
nonzero anchor and strict original HEVC decode checks remain. Do not
integrate either patch until the single native test and originals meet the
acceptance contract. Follow with the real TXT/DOCX/cancel/PDF tests.
