# Dormant exact printed page render source identity proposal

Official 9925c97a7a7d2ca27b22e2fee28a4c1756d10a90 stock SpreadReader
blob 744cebd38fe9bdef75637e9a1d498727c0052a25, SHA
2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0.
Owner 0cfd112b page-scope standalone fixture actual Apple Foundation
52254814386/job161594310617 passed. Reuse its exact PrintedQuoteRange.all
helper, not a competing Unicode matcher. No actual glyph claim.
Owner e6d5f3fb offset-adapter candidate separately patches same stock path;
its narrower body-block uniqueness/offset remap evidence remains valid.
It does not admit full source page/heading uniqueness or same source
UTF8 offset, nor recheck bytes after restyle. Select one reviewed
composition; do not stack either product patch or run duplicate tests.

One isolated product patch only DuoReader/SpreadReader.swift, post SHA
de6471f4c7f86cf2a2fae9c910ad3bfb003ecf1e66e42679de444999ea28b0d7.
Keep stock fixedPage heading/body expressions and compact/regular block
split byte-for-byte. Independently map actual blocks to exact source UTF8
ranges: regular double-LF pieces, compact single-LF lines inside original
pieces (heading-empty full-source branch separately), preserving empties,
checking every separator and every rendered body byte. No invented joins,
trim or normalization. Require exactly one whole-Character literal in
full unmodified page including heading, exactly one actual body match
and equal absolute original UTF8 start; wrong block order, trim/byte
drift, heading-only, heading/body duplicate, overlap or cross-block-only
fail closed to no decoration. Keep note/citation data, book/page
navigation and callback unchanged; no persisted anchor invented.
Pass only block ordinal flags to printedText; recompute actual styleable
range after existing study-term attributes and before each note/citation
color write, with exact styled-body bytes and range. Preserve colors,
underline, precedence, study-term search, geometry, storage and gestures.

Extra probe: stock compact/regular split, heading duplication/heading-only,
empty heading and pieces, regular multi-line quote now split in compact,
same original repeated block, forged order, trim/canonical body mismatch,
source grapheme/overlap and already-styled actual body recheck.
Existing owner page-scope/offset tests unchanged.

    python3 -B ci/e02-printed-page-decoration-draft/test_source.py "$PWD" -q
    work=$(mktemp -d)
    printf 'import Foundation\n' > "$work/PrintedPageDecoration.swift"
    cat ci/e02-printed-page-decoration-draft/PrintedPageDecoration.swift.txt >> "$work/PrintedPageDecoration.swift"
    swiftc -parse-as-library "$work/PrintedPageDecoration.swift" ci/e02-printed-page-decoration-draft/PrintedPageDecorationChecks.swift -o "$work/probe"
    "$work/probe"

Expected pure marker E02_PRINTED_PAGE_DECORATION_SOURCE_SCOPE_OK.
Exact source in-memory transform/reverse and actual git apply --check
against unchanged stock blob passed; full source checker/Swift candidate
not run in read-only cloud (current local clone predates owner base).
No formal integration, App/sign/simulator, workflow/upload/push/activation.
Later actual glyph/normal note and source-return optical original review
mandatory; standalone Apple host does not prove actual UI.
