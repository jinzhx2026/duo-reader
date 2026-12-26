# Actual Files Share/Open per-format follow-on (dormant, native unverified)

Keep the original two TXT route smoke tests and their exact source untouched.
This adapter belongs at `ci/share-format-matrix/` alongside the reviewed Share
route v2 draft. It emits a bounded, disposable variant from the exact pinned
smoke runner and instruments only the generated smoke test / disposable app
or extension. It never modifies the shared formal product or invokes an import
handler, app picker, direct URL command, fixture seed or alternate share route.

## Matrix

| Format | Exact independent system-exported fixture | Catalog title / author | Content proof |
|---|---|---|---|
| TXT | OrbitHarbor.txt, existing fixture SHA | OrbitHarbor / 作者未标注 | two exact original paragraphs, Listen available |
| EPUB | PocketOrbit.epub, deterministic fixture SHA | 潮汐回声 / 合成校验 | 0,7,8,15 paragraphs, manifest-vs-spine ordering, skip nonlinear nav, Listen available |
| PDF | HarborMixed.pdf, existing fixture SHA | HarborMixed / 作者未标注 | starts original page 1/3, actual original reflow text, page 2 scan-only and no fake OCR; no audio claim |
| DOCX | Harbor.docx, existing fixture SHA | Harbor / 作者未标注 | reflow-only notice, all 11 exact heading/table/text/footnote/figure-placeholder paragraphs, Listen available |

One run = exactly one route + one format, fresh donor, clean iPhone 17 iOS 27.3,
Xcode 27.3/27C47; never group cases on an already-imported reader. The exact
same fixture SHA is recomputed independently from the current reviewed fixture
generator/source and matched against the prelaunch staged bytes and final
archive. Native Share requires actual Files context-menu Share -> exact actual
application extension -> success receipt -> Done. Before cold reader launch
the host must read exactly one regular app-group staged file, matching
extension, exact bytes and privately observed actual selected provider UTI.
Extension observation occurs only after successful real stage; a duplicate
writes an invalid sentinel; never overrides product route results. OS Open
requires actual Files Open With/In -> exact target app -> genuine cold
foreground -> actual onOpenURL callback. The passive URL contentType observer
runs after unchanged receive, with resource access balanced; exact filename,
first observed event, known type or explicit fail. No route fallback if the
system has no such menu, target, or exact UTI registration. Report that exact
route/format unavailable, not success and not another route's pass.

Both routes require exact single archive matching original fixture and digest,
catalog title, author, filename, nil local source, nonmanual status, empty
removed records, empty Incoming, drained app group, no opposite route marker,
and type evidence; Share additionally requires same exact UTI before and after.
TXT accepts only the reviewed four plain-text identifiers; EPUB/PDF/DOCX the
respective canonical identifiers. Generic, ambiguous, extension-mismatched,
duplicate-event and missing type never qualify. An OS temporary URL with an
unexpected filename or no contentType cannot be marked accepted even if a
reader shows content. This is deliberately strict diagnostic gating.

## Execution and evidence

After initial native TXT Share / Open smoke evidence is verified, a fresh
disposable reviewed checkout containing this draft may run:
```sh
bash ci/share-format-matrix/run_matrix.sh share epub
# or one route share|open and format txt|epub|pdf|docx
```
This inherits actual device, generated plist/group signature, exact host type
matrix, original HEVC clip chain and decoder, strict single XCTest result,
and cleanup path from the reviewed smoke. Two original unmodified clips are
required; no local import callback. Format-specific case names distinguish
route and format. The additional MATRIX_PRE and MATRIX_TYPE neutral exact UTI
are in sealed run.log; final checks.json contains only strict booleans. The
intermediate matrix-pre.json is not a separate upload. Existing D09 seal.py
allowlist is unchanged. Use only the already-reviewed recipient/encryptor
and one ciphertext artifact; no raw logs, UI dumps, media, source bytes,
container paths or private identity material. Do not activate these cases
using the older TXT-only workflow generator, whose scope omits this draft.
Create a new exact-parent workflow variant with format-specific case and all
matrix files and dependencies pinned, common native concurrency, and inspect it
before dispatch. Root coordinates native queue. No workflow is shipped here.

The test body extracts from the established local Files EPUB/DOCX reading
checks; PDF checks original/reflow and scan-only without adding unnecessary
font/resume changes. This is route format smoke, not full reader feature
acceptance or full replay/dedup/negative type acceptance. Unsupported link,
extensionless, multi-file, cancelled and mismatched provider type scenarios
need a separate actual OS Share donor/provider case, not this positive matrix.

## Verified offline only

Anchor tested: exact commit 2ee6be3d74314e014eb34c8bcf0f3e44181f318b with
unchanged formal product paths. Two routes × four formats each independently
passed exact static patch/prepare on fresh Git archive. Four generated
runner scripts and wrapper Bash syntax passed. Seven adversarial storage
and fixture contract unit tests passed (including generic/cross-route marker,
actual type disagreement, wrong author/title/source/manual, duplicate
archive and exact boolean/schema). Swift compiler/UIKit/NSPredicate were
not available on Linux; no native Mac run or product acceptance claimed.
