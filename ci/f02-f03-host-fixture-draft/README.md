# F02 + F03 independent actual Swift host fixture (dormant)

No actual Apple compiler, host, device or benchmark executed by author.
Only two new test-only Swift files. No product source, old fixture,
workflow, provider state or benchmark change.

Exact product inputs from official 953fba5e9af4a768ce534b425882782e0fc56a31,
tree c6c9c48d16f0ab8a8ab8d49e3510599ad6a2b0ac:
- Base formal 1cede001a6f0767e31b81f4980e47b206ff31c60, two source files.
- Apply exact lifecycle patch SHA256 25c99913dc8b7f0b3ec9ea2a1e19346da97e5e844431e17ba2d9f88ce2831138, terms-integrity patch 3686844a9e22e88659c2b2b496b35430ac2e3575b3ea35b1ce1e4d30aba1a1e1 from actual36 78e94919ff2500b96f36e271248faf99b0763621/tree6d0a2ebc1246d6cae466db487b587b5fe17bb7c0.
- Actual36 worker 6df6cc1f17643bb267c7ae6a97af240bb0fcfcb95b8abed325df3e850e99e3c0, index 96bb584a44f0559ed1a71ba9458a7aee437e261c13b4eb59c48d45ee717b452e.
- F03 cold-count source freeze 226cae75d6d1144993e5d08d6ae1812d5e6ab1ea/tree8d56ac14549d661157cc9c097b18ba10463f800d; patch 4eda8ff6d7a704abb31b477ca33cc7607bb87dc287b0d4c039cc313f37eb07c2; intermediate worker 37688dbd42b91c09c7a8f405fcb760badcbdb0bb7471ace3219bc28f2f2f3e68, index 8ecb9882b44ecec8c7380e7820c614e1a8e4c5ff2323f44433c1c957a1f9813d.
- F02 same-byte-after-f03.patch 601d7abb9a322cdd29c0428116813364a689b6369d3987aed5c258ad76f603f2 and F03 admitted-hit-cap.patch 9634f0bdab26f379b98ac2041f9c424fde90665c12da259b0ebaf02ca88f035a. Official exact composition already verified in both orders and reversed. Combined worker b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174, index 1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a.
- SyntheticImportedBook.swift 9efd1df768e1e3ef359f5f0240abad212726a66f003a1682d77fa0e1d39618bb, derived from exact prior ColdCountCheck.swift 770-byte parser prefix SHA9dafc2cfb47379d1656bac2658db4869231568629433f6c21ce33e84248a3972. Adds Data-only TXT parser, separate legacy/snapshot success and attempt counters, two synchronous optional throwing observers before/after decoding for independent F02 companion fixture; no actual format parser or path read on snapshot route. F03 fixture does not install hooks.
- AdmittedHitCapCheck.swift deb28a2bd88fd8e7086bb4f569a202f6f9eb5f5297028c2b27d62347a7e955b3.

Future authorized exact macOS host (Xcode27.3/27C47, Swift5) compile only
the two exact combined prepared product sources plus these two test files,
in a separate private stage (never the product checkout):
    xcrun --sdk macosx swiftc -swift-version 5 -parse-as-library CollectionPassages.swift PassageIndex.swift SyntheticImportedBook.swift AdmittedHitCapCheck.swift -lsqlite3 -o AdmittedHitCapCheck
Then run only this binary, require exit0 and exactly one expected marker
F02_F03_ADMITTED_CAP_RANK1_SAME_BYTES_OK. Compile and execution must be
separate success gates; no fallback/mocked result. Companion F02 controlled
swap is distinct and may use the same adapter in its own binary. No app,
iOS runtime, user catalogue, real imported format, timing or device claim.

Fixture exercises 3 digest-sorted synthetic TXT originals each with 103
literal matches. Actual worker verified b,c only; a is restored via actual
PassageIndex complete replace but remains unverified. Raw unfiltered cap
selects a100; worker both short Chinese and long trigram returns b100 and
unavailable1, only-c c100/unavailable0; explicit cap2 and empty allowlist,
literal order and UTF16 selection after preceding emoji, exact 48…52
original context. Exact input Data reaches parser and legacy path reads
count0; all original files unchanged and derived row witnesses retained.

Rank1 control: excluded-only a raw query still produces 100 matches before
and after independently corrupting only FTS terms of b position2. New
filtered zero must report termsMismatch rather than being hidden by a's
raw positives. Explicit actual retry repairs terms, then healthy zero
with correct availability and full admitted hit cap. Author ran exact
SQLite schema/query corruption/rebuild projection on SQLite3.55.0:
excluded raw103 unchanged, rank1 extended SQLITE_CORRUPT_VTAB267, rebuild
consistent. This is not actual Swift execution.
