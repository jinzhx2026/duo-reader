# E06 exact grapheme boundary adapter follow-up (dormant)

Exact source parent 95ec3533440d8fd68b6b02a990a85b24d90d3f36, tree
31eedae92e081f4810cea8002dd4440104a97000. The actual earlier Mac pure Swift
fixture compiled and failed at ci/chapter-suggestions-ui-draft/Tests.swift
line 102: invalid UTF-16 range (1,2) in original `🙂。` was not rejected.
This candidate changes **only** coverage() in a *separate copied* presentation
adapter; earlier frozen helper and previous fixture are unchanged. No UI/app
integration or CI/native launch.

For each individual displayed NSRange, check nonnegative bounded location,
strictly positive length and length <= count-location before adding endpoints.
Collect lower and upper endpoints and walk original String Character indices,
counting exact UTF-16 widths from adjacent indices in the original UTF16View.
Accept only if every required endpoint is an actual grapheme boundary;
including overlapping ranges cannot rescue split characters. No Foundation
Range(NSRange,in:) assumption, canonical normalization, replacement bytes,
rounding or inferred coverage. Safe arithmetic even NSNotFound/Int.max/Int.min;
exact existing UTF-8 Source.matches, ticket, dwell, chapter-end/ignore/dismiss
and provenance gates remain byte-for-byte unchanged outside coverage().

`BoundaryTests.swift` is a separately compiled `@main` pure fixture against
this adapter and exact frozen helper. It checks original emoji surrogate
error, all interior UTF-16 positions of decomposed combining sequence,
emoji ZWJ, regional flag and modifier, individually invalid overlapping ranges,
negative/zero/overflow, valid full graphemes and full ranges, partial sentence
coverage, actual forward-end behavior, invalid display clears offer,
stale ticket fail closed, canonically equal but different UTF8 source resets
coverage. No renderer or actual chapter metadata provenance claim.

Run from clone with exact parent and swiftc available:

    python3 -B ci/chapter-suggestions-utf16-boundaries-draft/test_candidate.py <complete_local_repo> -v

This pins unchanged original adapter, helper and old Tests.swift, compares
only coverage delta, exercises known UTF16 vectors, then compiles/runs two
separate pure Swift binaries (original Mac-failing Tests.swift and new
BoundaryTests.swift) using candidate adapter + frozen unchanged helper.
Current authoring Linux host does not expose swiftc: 3 exact source/vector
tests passed, fourth actual Swift compile/execution skipped. The earlier
actual Mac red cannot be promoted to green until both binaries run on Mac.
Pure fixture pass would not close E06 real renderer/chapter/dwell/UI coverage.
No source integration, push, native dispatch, or model work by author.
