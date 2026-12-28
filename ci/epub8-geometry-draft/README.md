# EPUB #8 first-readable geometry surrogate (inert)
The public Git object at commit 4c6f25188b3adbb7f60f6c35fe28dd0d72a87640, path ci/epub-d09/EPUBRootTests.swift, is the OLD #16 XCTest source. It is pinned for provenance only; the mock does not execute or adapt that test.

Reproduce with standard Python only:
```sh
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
curl -fLSs 'https://raw.githubusercontent.com/jinzhx2026/duo-reader/4c6f25188b3adbb7f60f6c35fe28dd0d72a87640/ci/epub-d09/EPUBRootTests.swift' -o "$work/historical.swift"
EPUB_XCTEST_SOURCE="$work/historical.swift" PYTHONDONTWRITEBYTECODE=1 python3 test_geometry.py -v
```

Positive intersection of any prior row's frame is conservatively rejected, independent of hittability; merely touching is not overlap. Invalid/empty frames fail closed. A missing AX row does not prove that no earlier ink is visible. The actual pre-close and no-scroll-reopened #8 test, exact original sentence visibility in same-run targeted clips, their monotonic playback times and independent review all remain pending. No app or CI integration.
