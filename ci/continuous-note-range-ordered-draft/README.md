# Dormant E01/E02 ordered integration after exact second batch

Exact final second-batch activation b8d13731ef26871b412385d8c021d0c816edcc21,
parent 15baf990692ab4e358e7c0dfc9afe9b01a758cce. Independently regenerated
the exact committed 84-pin workflow SHA256 776ce62a61c247c639e0ec84f24756f2df7a293fb0e50fbf122e509de44d77c4,
ran its actual source check and prepare, verified all exact 30 final paths.
No actual Swift/app/native/workflow or receipt run.

The original E02 standalone candidate can apply by context, but its
ContinuousReader preimage is formal not A03; its old postimage is invalid
after the second-batch layering. Do not reuse that candidate's source
pins or overwrite the A03 postimage. The separate rebased patch is
identical logic, exact ordered hashes:

- ContinuousReader.swift 7f2ab10e93712866d06366bd3636d7e049c7f29c6a9ad0354bf66a2920c46cea
  -> fdf83ca9a7fa3798f1be21c0f956649194a32b65ab70b85d66d0830d627f6aa6
- ReadingRecord.swift 40c79d5555da9e434909d1d8bac2b9c154ac77b8a302c0487e07d2e133402061
  -> fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6

One ordered overlap with A03 ContinuousReader; all 29 other second-batch
sources remain byte-identical. ReadingRecord is an additional formal path,
so 31 unique final product paths. A03 toolbar/layout/RTL/metrics and all
source text outside the original onOffset callback are byte-identical;
note callback change is the intended E02 correction. Existing 30-path
strict gate must remain immutable and is not a 31-path gate.

Offline:
    python3 -I -B ci/continuous-note-range-ordered-draft/test_ordered.py /full/complete/repo
Actual test passed against exact b8d source, including exact generator,
actual final source-check and preparation, overlap/pre/post/31-path
enumeration, and A03 callback-external byte equality. Reuse unchanged
original E02 AnnotationTargetTests.swift from ci/continuous-note-range-draft
against prepared 31-path source; no Swift compiler on Linux. Native E02
and A03 geometry behavior not established by source equality.
