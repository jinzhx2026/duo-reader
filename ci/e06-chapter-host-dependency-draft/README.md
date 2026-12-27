# E06 host-only ReaderLayout dependency repair · dormant

Actual combined39 compile-only run 52037031641 / job160896778341,
activation 922ce6d263fb3f6fbbc8596d92365a7570ec26f7 /
b9942e0fde48b382f1dd550fdc5bb9f7a66c34bc, exact workflow SHA
e58f017bd4b5514e85540a5713de4b0d2d31303628131002e7c0b77e5fb6ca7b.
Root's authenticated actual report: B02 and F05 new hosts passed;
strict 38 App / 1 XCTest actual compile passed; E06 new host compile
failed at ReadingWindow.swift lines 141/142/157/158 missing ReaderLayout
and TurnPickup. Existing ZIP source/module and source extraction passed.
Do not relabel the previous aggregate failure. This is a source dependency
repair only; no observed E06 fixture pass yet.

No product edit or other actual host/app rerun. The actual original E06
candidate is c0bf450514700006fe9cddfbcd65bfe47892ad376084c9fa8196b51a14e40d66
exact standalone37; old grouped39 map
1afdd74549c79f2edd94e0afd8d3b87869a4a3e7de77fc9bb9b1790c93a54544
with other B02/F05/A08 disjoint changes. Pinned actual combined runner/tree
and source map are verified without calling any of its build/test commands.
The E06 support paths (including added dependency) are byte-identical
in the standalone exact E06 and actual combined39. The old seven extracted
files and fixture remain exact; add only full **prepared** ReaderLayout.swift,
SHA66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06
(not formal source SHA bbbb19ece7feccdeda32f6e30ef46f73dc7691626114ea06693daf724d857e54).

Dependency review: full ReaderLayout contains ReaderHinge, ReaderLayout,
ReadingMode, PaperToolRegion, ComparisonPhase and TurnPickup, importing
only Foundation/CoreGraphics. The full ReadingWindow requires the two
missing types; its other custom names are internal. ReadingRecord uses
ReadingWindow; exact old ImportedBook and EPUBChapterProvenance, helper,
VolumeSnapshot/CollectionPassages.Source extraction and genuine host
fixture remain unchanged. Foundation, FoundationXML, CryptoKit, ImageIO,
system zlib and the same previously approved ZIPFoundation are the
existing dependencies. No new framework or stub. This is static source
closure review, not proof that there are no further compiler errors.

Host-only mode uses a fresh temporary extract and synthetic fixture
directory, never alters the checkout or produces app binaries. Rebuild
only exact existing ZIPFoundation host module from pinned upstream commit
02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0 and run exactly corrected E06
fixture. Host compile command is old exact argument set plus the one
prepared geometry source; fixture bytes, twelve generated EPUBs and
marker E06_CHAPTER_SNAPSHOT_PROVENANCE_HOST_OK are unchanged. Final new
marker E06_CHAPTER_HOST_DEPENDENCY_REPAIR_OK requires actual fixture
pass; do not count source-only, prior B02/F05 or strict app as that pass.

No actual Swift locally. Source-only check and offline actual exact
reconstructed source/negative/mocked host process boundary:
    python3 -I -B ci/e06-chapter-host-dependency-draft/run.py check --ref "$REF"
    python3 -I -B ci/e06-chapter-host-dependency-draft/test_run.py "$PWD" "$REF" -q

Future root-approved dormant host-only activation requires separate
review and one available free Mac lane:
    python3 -I -B ci/e06-chapter-host-dependency-draft/run.py host --ref "$REF"
No activation, push, model, private data, simulator, UI or native app.
