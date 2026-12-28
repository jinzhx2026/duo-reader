# Dormant exact printed quote display range E02

Owner actual Linux Foundation 52250116448/job161579187653 at 223df421:
stock SpreadReader's AttributedString query matched canonical alias without
identical bytes; exact decomposed and whole ZWJ controls matched actual bytes,
partial ZWJ did not match. This is an observed Linux call result, not an iOS
display/gesture failure. Formal d0d3889 stock SpreadReader blob 744cebd38fe9bdef75637e9a1d498727c0052a25
SHA 2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0.
Existing E02 KnowledgeMap literal quote candidate does not change these two
printed highlight calls.

Only one product path, DuoReader/SpreadReader.swift. Add internal pure helper
and change only note/citation range lookup; exact post SHA
040c88a8c97bbdf5eb87cad33cad13416533867355cf8ea6c2bc91de02e4acb7.
Preserve existing note/record/quote/citation/source addresses, colors, underline,
topic-link matching, actual navigation and layout. No data deletion. Multiple
valid literal occurrences (including overlaps) cannot identify one exact
occurrence with current page+quote record; leave unhighlighted, not falsely
choose first. If a prior canonical alias is followed by one exact occurrence,
highlight only that literal occurrence. Empty and partial grapheme rejected.
No case or normalization equivalence. CharacterView boundary offsets map to
actual AttributedString indices and chosen actual substring is byte rechecked;
if materialization changes bytes, fail closed. KMP linear over page bytes and
needle bytes, one boundary map and prefix table; no quadratic suffix slicing.
Long-prefix synthetic case checks behavior, not measured Darwin performance.

Offline source replay (once exact source package present on complete current
approved checkout):
    python3 -B ci/e02-printed-range-literal-draft/test_source.py "$PWD" -q

Standalone Swift fixture (pure Foundation, no SwiftUI/App/XCTest):
    work=$(mktemp -d)
    cp ci/e02-printed-range-literal-draft/PrintedQuoteRange.swift.txt "$work/PrintedQuoteRange.swift"
    swiftc -parse-as-library "$work/PrintedQuoteRange.swift" ci/e02-printed-range-literal-draft/PrintedQuoteRangeTests.swift -o "$work/probe"
    "$work/probe"

Expected marker E02_PRINTED_QUOTE_LITERAL_RANGE_OK 21. Cases exact canonical
aliases and later true literal, composed/decomposed, partial and whole ZWJ and
CRLF, case, empty, duplicates/overlap, long prefix, styled index and attributes.
No actual Swift candidate compile was available in the read-only cloud; exact
stock source in-memory patch derivation/reversal was verified, not an actual
native or App build. Future actual Linux and Darwin Foundation results and
reader-glyph original review remain separate. No formal merge, cloud workflow,
sign, simulator, upload or push.
