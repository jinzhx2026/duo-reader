# EPUB reopen regression candidate (disposable checkout only)

Actual run 51884295570 reproduced nonzero-state/first-page mismatch:
the user-selected EPUB, exact bytes, catalog and all four spine markers
0/7/8/15 succeeded, saved paragraph stayed in 8...15 yet the reopened UI
visibly returned to paragraph 1. XCTest failed looking for paragraph 15
without a scroll. This is a real reader restoration regression, not a
failure to allocate Mac, and not fixed by a longer XCTest wait.

The reviewed combined baseline is exact. `position.patch` modifies only
`DuoReader/PersonalShelf.swift`; exact input, patch and output are locked
in the EPUB test preparer. Existing `scrollPosition` stays in place; a
separate bounded restoration task waits for actual measured viewport/rows
and uses ScrollViewReader's explicit scroll to the existing requested
paragraph if the target is not actually visible. It stops as soon as the
same paragraph is observed, cancels on manual scroll, close or task
cancellation, and applies no animation. It does not change parser, UI
controls, original import or citation checks. Manual scroll still clears
the originally requested target. Lamp turn uses same explicit restoration
after a target change. The 8-second bounded layout wait is candidate
behavior, not a guaranteed latency claim.

Run `ci/epub-d09/run.sh --resume` on a disposable exact integrated checkout.
It first verifies the old product and precise revision bytes, then applies
the candidate and adds passive synthetic markers for the saved close
anchor and the observed restored anchor. Both must match the actual
persisted nonzero anchor; original test requires paragraph 15 visible
after reopen **without scrolling**, unchanged. Cloud decoder also rejects
non-increasing PTS for this resume case. All private receipt policies remain.
Do not apply the patch to product until actual candidate results, including
original recording, are verified; afterwards regenerate the integrated
source postimage gate deliberately and retest TXT/DOCX shared text reader.
