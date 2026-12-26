# E01/E02 continuous-reader original paragraph annotation transaction

Exact reviewed base b8d13731ef26871b412385d8c021d0c816edcc21; formal
ReadingRecord and ContinuousReader bytes pinned. Small independent patch
(two product files only), no E06/second-batch changes.

Concrete defect: the actual SpreadReader double-tap callback returns a
Core Text UTF-16 insertion index, clamped to the rendered line's last
unit. That may split an emoji/combining character. Existing callback
silently ignores the failed resume, then edits a paragraph and changes
original page; old flowPosition may no longer correspond to selected
page, causing original-page start fallback on reflow. Double-tap at a
synthetic separator similarly commits position before note rejection.

Resolve the exact original source page before mutation, reject synthetic
separators or blank paragraphs, walk actual Swift Character indices to
map even a partial UTF-16 hit to the containing Character's first unit,
extract the unchanged original paragraph, commit the exact flow anchor
only when resume succeeds. Invoke the existing actual note editor only
after success. No changed gestures, note storage schema, selection
coverage, model/cloud, or other entry paths. The existing E02 limitation
of one note per original page/paragraph persists; no claim of multiple
notes, arbitrary cross-line text selection, or actual font/physical UI test.

Offline exact patch/source check:
    python3 -B ci/continuous-note-range-draft/test_candidate.py .
Actual Swift regression (after applying exact patch to a disposable tree):
    swiftc DuoReader/ReaderLayout.swift DuoReader/ReadingWindow.swift DuoReader/ReadingRecord.swift ci/continuous-note-range-draft/AnnotationTargetTests.swift -o /tmp/continuous-note-range
    /tmp/continuous-note-range
This calls the same transaction as the production double-tap callback,
covering emoji, accents, ZWJ, repeated paragraphs at different original
offsets, durable load/reopen, synthetic separators/blank rows and long
paragraph. Linux source/patch test passed; no Swift compiler available on
this computer, so Swift fixture and actual native double tap/reflow remain
unverified. Existing TXT modal native evidence is untouched.
