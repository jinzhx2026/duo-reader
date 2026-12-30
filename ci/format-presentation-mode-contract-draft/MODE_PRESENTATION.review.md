# Held reader format presentation mode / control contract

Source-only review: formal reader baselines at 05c80bc3f924d85072f639aa682a95c85a38c13b, newly held ODT donor at 440989cfe3a9a5bc73d871d5b144e7f3aae65c35. Do not activate anything here. Actual file support and rendered result are separate from original bytes being retained, parser availability, stored preference and attempted switching.

## Common wording and state

Use one visible status **当前显示：** derived from actual admitted renderer output, not requested mode, stored preference, selected button disabled state or file suffix. Keep per-book explicit preference separately, never infer it from display. A failure/cancel/unsupported result must preserve the current verified display and persisted preference/anchor when safe; an invalid/replaced owner must instead block stale content. A temporary unavailable preview must say why, and not masquerade as a successful switch. Only show an action when its matching real local owner/renderer is admitted; otherwise a static reason, not a fake enabled button. Distinguish "已选" from "不可用". "原件已保留" is allowed only after independently verified retained bytes by exact owner/digest and is not a promise of original layout display. No claim of OCR, formatting fidelity, active objects or links merely because fallback offers plain text.

| Format/state | Actual display and proposed actions | Unavailable/rejected explanation |
|---|---|---|
| PDF (stock native source) | **原版页面** = actual PDFKit page; **自适应文字** = actual text-layer reflow. Keep legacy pdf-fixed/pdf-reflow, pdf-page, pdf-size, font and page navigation identifiers. Show current actual render separately from preference. | 本页没有可靠文字层，仅显示原版页面（未进行 OCR）；if self.preference remains adaptive, add 已保留自适应偏好. 图表请看原版页面. |
| DOCX (stock adaptive only) | **自适应文字**; keep docx-reflow-only static notice. Do not expose a fake original-preview action. Preserve document original bytes when verified, not imply displayed original. | 原件已保留，应用内暂不支持原版排版预览；图形保留于原件。旧版 .doc 不支持. |
| Markdown (held) | **源码文本（原始标记）** = actual literal .source output; **自适应排版** = actual admitted .adaptive rows, not faithful original-layout. Keep md-source/md-adaptive and md-raw-content/md-adaptive-content identifiers. | 此内容暂不能自适应排版，保留当前已核验显示；if saved adaptive preference fell back on load, state 本次显示源码文本，自适应偏好未更改. If original source unavailable, do not display stale content or assert literal. |
| RTF (held) | **源码文本（RTF 标记）** only when literal ASCII subset validated; **自适应文字** only on explicit successful whole supported subset. Not RTF original formatted layout. | 此文档结构或编码暂不支持自适应，保留已核验源码文本；if source itself rejects, 原件保留（only if verified），暂无法预览. |
| ODT (held) | **原件保留 / 暂无预览** for .originalHeld (no visible original, no literal XML/ZIP display); **自适应文字** only actual strict supported detached rows. Original-layout renderer/Files/catalog not admitted. | 原版排版预览暂不可用；本次自适应无法处理此文档结构；未改变原件. No pretend preview control. |

No extra persistent preference for RTF/ODT just because parsers accept. Existing EPUB/TXT and legacy binary .doc remain separate; this table does not broaden any picker/importer.

## Source evidence and precise narrow changes

- PDFVolume a9cd5506 L100–114 `anchor.reflow` is a requested/saved preference; `flowing = anchor.reflow && !lines.isEmpty` controls actual original vs reflow. L160–163 `pdf-fixed` disabled on !anchor.reflow, `pdf-reflow` disabled when empty or flowing, so a scanned page with preference true is currently original while the explicit original control can still clear preference. Never mark selection from enabled/disabled. L188–193 already gives no reliable text layer/no OCR and chart limitation; add explicit current-mode status from `flowing` only and distinct pending preference notice, retain exact existing closures/state mutation/sidecar policy. No change to PDFKit bytes, OCR, count, owner, anchors or persistence. Existing held PDF target-region recipe is separate, requires exact composition if ever applied.
- PersonalShelf ad378ab L721–724 already DOCX noninteractive adaptive-only notice, no font/mode action L740–765. Preserve static notice and existing AX ID until actual original renderer approved. ImportedBook only conservative decoded rows; Word original file may include tables/images/footnotes not in current reading view. Existing QuickLook lease and source-reverify/generation drafts are not installed/native proof; actual current item eligibility and exact viewer/owner/cleanup/modal scope must precede new control.
- MarkdownVolume template bf8d7562 L45–68 current labels "原文源码"/"自适应排版", actual `Text(verbatim: literal)` and adaptive rows separate. Suggested relabel first to "源码文本（原始标记）", failure message refer to current display or source explicitly, not "原版排版". Both mode buttons currently intrinsic width/height under .bordered; eventual label content min44×44+Rectangle, preserve AX IDs/actions. Later durable mode candidate initial returns source fallback without preference write; choose emits preference effect only after successful current-owner request. Use content enum for current display, actual successful current request for preference; disable/hint reason only if proven by current owner, no speculative parser result.
- LocalRTFPreview 2012745e L11–24 validates literal first; unsupported literal throws (no text), adaptive fallback uses actual literal only after valid source. Unsupported control/encoding not interpreted as formatted original. No real RTF renderer or App mode controls.
- LocalODTPreview b7cdab53 L14–17 .originalHeld always for default or rejected adaptive, .adaptive only strict supported rows. Original package is binary, never show its ZIP/XML as "源码文本" or "原版排版". This enum does not establish catalog original ownership; actual caller must verify retained archive bytes. Parser-only held donor, native ODT/QuickLook and Files not approved.

## Real acceptance, later independent per format

Targets use existing selectors where present, actual accessible text/value/hint distinguishes current mode from failure and preserved preference, unique visible enabled action min44×44 inside actual safe region, old content not covered by controls or mode notice. No overlapping fake dock, no synthetic touch/fake posture; inspect ordinary phone and actual closed/inner Duo separately. No false click against disabled/unavailable reason, no duplicate selector; check source bytes/digest and reading anchor unchanged except intended user action, actual renderer/visible original chart or sentence, two distinct owned records where relevant. PDF scan preference restored and explicit original clear separate; DOCX static notice no action, actual QuickLook only later; MD/RTF literal raw markers visually readable vs adaptive rows; rejected mode keeps prior admitted view, ODT original-held state never marks original visible. Native targeted original-speed uncut recording and exact current app/case required; source review does not prove touch, text, UI, original retention or any new support.

Exact source pins (15):
- `DuoReader/PDFVolume.swift` `a9cd5506afd1a33c977e4ba1b5cf22297ccbe2d1`
- `DuoReader/CollectionStore.swift` `523db497f38d35e92b6376ee8553f51204928efb`
- `DuoReader/PersonalShelf.swift` `ad378abbd5e015fba5a144a9e52a29a7a9bcb516`
- `DuoReader/ImportedBook.swift` `e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d`
- `ci/docx-files-format-notice-draft/FORMAT_NOTICE.review.diff` `b01d92af3313098fdc2c47a250a6e8d3efc9ad44`
- `ci/docx-private-preview-lease-draft/README.md` `9eb899e1ecd89ad1d1e182099e35424a2d4a428d`
- `ci/docx-preview-source-reverify-draft/ADAPTIVE_PRESENTATION_GENERATION.review.md` `390ffae038b6f4c657070ddde6a82c57e9034f53`
- `ci/markdown-app-integration-draft/MarkdownVolume.swift.in` `bf8d7562ebbf6b3ae42cb2481ee33dcec62ba6a1`
- `ci/markdown-files-reader-handoff-draft/MARKDOWN_READER_MODE.review.diff` `5b65a5ed7426e7c9f0abc32eb5b58504033a697a`
- `ci/markdown-reader-mode-durable-draft/MarkdownReaderModeDecision.swift` `ba39d2012c670cd1f44ce5e959e7c64f34abdc24`
- `ci/local-rtf-preview-draft/LocalRTFPreview.swift` `2012745ea4aebe61fa3acf10f05ca8462a9572ba`
- `ci/local-rtf-preview-draft/README.md` `174a6de2220f677725e52ba35a53c83ad1e5440d`
- `ci/local-odt-preview-draft/LocalODTPreview.swift` `b7cdab536fb5feb4d2ed125d11af7989527d5708`
- `ci/local-odt-preview-draft/README.md` `38f62e1bedd012f6fa0a711cdaf419fd906c99c2`
- `ci/pdf-control-target-region-draft/recipe.json` `d1d5f5dbb5993cd5342073eb989c572482f111c6`
