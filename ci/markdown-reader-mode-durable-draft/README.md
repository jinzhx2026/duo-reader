# Dormant Markdown reader mode decisions

[Apple run 52295446641](https://github.com/jinzhx2026/duo-reader/actions/runs/52295446641)
at d6656e4e8fbed57c55898635b107b8282e64f2e2 succeeded: source and toolchain
verified, Swift compile and synthetic fixtures passed. It ran the exact helper
and fixture here, with unchanged public MarkdownPreview.swift at
eefa510a377c19fa2495d66bb46d04f649c43205, path
ci/markdown-local-preview-draft/MarkdownPreview.swift (SHA-256
e6a23928eae7da1772e00381217f61f98760534fe173d3d3c5e3aeed4ac6fd20).
On already verified arm64 Xcode 27.3 / 27C47, extract that exact parser into
disposable scratch, then run:
    xcrun --sdk macosx swiftc -swift-version 5 MarkdownPreview.swift MarkdownReaderModeDecision.swift main.swift -o md-reader-mode
    ./md-reader-mode
The check covers default original, opt-in for A while B stays original,
actual adaptive line-bounds fallback with no preference effect, cancelled
or stale identity, and original BOM/CRLF bytes. No App, Files, UserDefaults
persistence, archive operation or video.

## Independent review order in scratch only

1. Start from the standalone no-follow volume, then use the reader-only
   patch in ci/markdown-files-reader-handoff-draft at
   20bddffb0c16ac467b024e99afc4627a7adc2e8c. The Files-carrier patch there
   is independent and must not be enabled as part of this review.
2. From a disposable directory containing MarkdownVolume.swift, apply
   MODE_HELPER_REVIEW.diff only against preimage SHA-256
   b59a0e682423c828f808c4dbbe7bccd4e4fe673de8af1b6036baf8649f9431a8.
   Postimage 9717c0b6d2805d85f2915cde9b80471fcaa7b3b4313d1c97af55784fc05245e5.
   The exact caller diff was rederived and checked forward and reverse.
   The caller consumes this pure helper but was not part of the Apple run.
3. No publication or picker changes. Legacy genuine TXT Files on exact
   D04/D07/D10 closure comes first, with no-clobber archive verification,
   one checked manifest and release only of verified stage. Real Markdown
   Files, native mode persistence and independent original recording remain
   pending.

## Parallel request-isolation draft

The independently published `ci/markdown-reader-request-isolation-draft` at `7935af1903098eb828975b4529f9b995d87c65f0` and this caller patch share the same preimage and overlap on the SwiftUI load task. Both stack orders reject; keep them separate. The Apple PASS here proves pure decisions, not A→B→A completion ordering or real user preference persistence. A newly reviewed combined patch must preserve same-book request IDs, success and error routing and cancellation, then verify actual underlying App behavior.
