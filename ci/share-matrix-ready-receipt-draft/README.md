# Non-TXT share matrix readiness and receipt coupling (source-only review)

Frozen parent: `b0d388160952fb7709cb4bf60300d8ce75cc0b27`. This is an inert source generation review. The existing matrix and its launch configuration are unmodified. No app, workflow, Mac, signed build, simulator, user file, actual log, or receipt is accessed or executed.

The previous `share-matrix-root-readiness-draft` generated three exact stricter XCTest sources. The existing matrix's `rewrite_test` and `marks/validate` still predated those sources: they could generate the old test and accept a trace lacking the new `save-root` observation. This review couples the exact verified source change to the extra receipt contract, rather than accepting a new mark in isolation.

* The recipe is pinned by Git blob and SHA-256; the generated EPUB, PDF and DOCX XCTest sources must equal the prior reviewed exact output blobs, and the original TXT source and mark sequence remain identical.
* The same old matrix validation must still hold. In addition, for each non-TXT Share/Open route, the mark sequence requires `export → save-root → save`. Exact unique stage rows matching the Swift `mark` print format are separately checked in that order. A diagnostic hierarchy string, duplicate, misplaced, missing, or malformed stage is not a substitute. Timestamp text here identifies the row shape only (not PTS/monotonicity or independently verified timing).
* The older storage, provider UTI, real Share / Open With, read assertions, XCTest, device, original video, and cleanup checks are not removed, altered, executed, or claimed by this review. No signed runner or activation instruction is included.

The rendered matrix SHA is `18aba6af8e459887734929992098315ae95b1993`; original matrix `643394600123f165fea207edffd337340985b742`. The three edits reverse byte-for-byte. The code verifies the package with the prior nine public input pins plus recipe identity. The candidate is returned as source text only; `render.py` does not execute the matrix or write it.

Six Python test methods passed in an isolated Linux environment: source exactness and inverse; actual pure source rendering of three formats; all eight route projections including untouched TXT; exact synthetic stage-line tests (six positives and 36 negative route/format cases); and three source/recipe refusal cases. These are source and synthetic contract checks, not an actual XCTest result, log/receipt replay, or native acceptance. The real xcodebuild output line shape still has to be checked under an independently authorized native test before this contract is used.

To repeat only the source and synthetic contract checks: `python3 -B test_render.py /absolute/path/to/frozen-public-inputs`.
