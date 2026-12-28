# E02 independent Swift quote boundary rehearsal

This standalone fixture copies the frozen helper, not the App or the
continuous-reader XCTest. Exact fixture SHA256:
`82b5d01522d389582deece255a1ba7b2f7ff79a82513e8caad5386ac199beaa4`.
It ran 18/18 with the official signed Swift 6.4.3 Debian 13 distribution.

    work=$(mktemp -d)
    swiftc -parse-as-library ci/e02-quote-boundary-draft/QuoteBoundaryTests.swift -o "$work/boundary"
    "$work/boundary"

The iOS note editor, toolbar reopen, actual jump from page 2 to page 1
through the reader's own atlas, and readability of both original sentences
in an uncut recording remain separate acceptance items. No CI entry.
