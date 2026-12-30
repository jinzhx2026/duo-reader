# E02 actual root, ReaderScreen and ContinuousReader adapter boundary — dormant review
Audited product branch `codex/shelf-atlas-273` source at `cda7d6cc557615ce8c955d62de192a2e7bb42fb4`. All paths below remain stock; no App/Xcode/production migration activation. Actual Linux typed proposals, isolated file receipt, no-replace and fixture envelope are independent evidence, not a formal root/storage acceptance.

| Source path | Exact Git blob |
|---|---|
| `DuoReader/DuoReaderApp.swift` | `016e75ab3f5888f3d121016eb8859f39d3468cd2` |
| `DuoReader/ShelfView.swift` | `e6eb00a5ad3e8abbb90fa9c5a191d0fcf3ec5284` |
| `DuoReader/ReaderScreen.swift` | `407216f2160bffe7c68f966f095d2d1c977b1992` |
| `DuoReader/ContinuousReader.swift` | `aa16a281c5832595776c5cbf9b1568ab05bed790` |
| `DuoReader/SpreadReader.swift` | `744cebd38fe9bdef75637e9a1d498727c0052a25` |
| `DuoReader/LibraryView.swift` | `73ee907b5a7f391022f3b0da3a3c312057e6f882` |
| `DuoReader/ReadingRecord.swift` | `fd912b6e91bb853492c786a1d42407eb2593cd69` |
| `DuoReader/ReadingWindow.swift` | `df8464470469fd4fa812c326450d657ce5c6f25c` |
| `DuoReader/LibraryTexts.swift` | `a23da62f5e8fdc6b1e89899b8347fa7d6cf6dcd4` |
| `DuoReader/StarAtlas.swift` | `80bc6bc0434229547419dde5eba4ec48cd277a3d` |
| `DuoReader/ReadingNote.swift` | `fda1448452e203b3c16af12a23a6a03a5f157586` |
| `DuoReader/ReadingLamp.swift` | `015de513341eae3f961145cc8839bcb8fd7eee27` |
| `ci/e02-continuous-pair-lexical-draft/recipe.json` | `70560656440538980c2bd6724fc13777ff5eaf6b` |
| `ci/e02-bundled-file-process-receipt-draft/MIGRATION_BOUNDARY.review.md` | `a49dac981ce4c2bd150a0401f23ee80e0df4c648` |
| `ci/e02-bundled-envelope-fixture-draft/SOURCE_PINS.review.json` | `163b21b44f3bc495b5cb6c54a41412ac63dd88f3` |
| `ci/e02-bundled-root-fixture-authority-draft/SOURCE_PINS.review.json` | `7b1ae1fbec52090c7a05419db5dc895b89cbdc60` |

## Proposed root API shape (not executable or enabled)
- One app-process `@MainActor` reference authority alongside CollectionStore in DuoReaderApp L5 and injected into every WindowGroup, not a ReaderScreen instance or per-window state. One exclusive editable lease per canonical exact bundled key; immutable source identity from actual four sampleBooks key/title/author/full page/subject bytes, not Book.id or source inferred from destination.
- Root-only lease issuance after admitted storage snapshot; bind window+scene+route generation, exact key/edition, unique opaque reference identity and active rendering epoch. UI can hold capability, never construct/renew it from an old callback. Advance/retire before switching routes, losing active window, atlas editor dismiss, covering/closing, owner change or view disappearance. Explicit conflict/read-only state for same-key second window. Treat delayed callback as untrusted even when old view remains mounted or hit testing is disabled.
- Snapshot is read-only: record projection and exact key/source/revision/admission state, no arbitrary raw or mutable Binding. Root internally reads strict latest raw and owns storage identity+version. `apply(activeLease, actionTicket, typedIntent)` synchronously verifies current owner/epoch and action-specific target/expected field or captured source proof, rejects stale/replayed/wrong renderer; never replaces whole record from a cached projection. A global record revision mismatch alone cannot drop a valid independent commutative operation; use action-specific old field/target and fresh raw, exact lease, while requiring storage read/write CAS-style acknowledgement within the cooperating single actor (not external CAS).
- One-use ticket captured **when an actual UI action is issued** (gesture landing, editor opening/designation, quote selection, delayed pin jump), not reacquired by callback. Render callbacks scoped to the current mounted interactive renderer and actual committed geometry. Tickets cannot authorize an unrelated action; same page text from another source is not success.
- Root result is typed: acknowledged new snapshot, explicit admitted no-op (no write), rejected/unsupported with no write, or uncertainty after write attempt (terminal hold + explicit recovery). UI accepts the acknowledged snapshot only, refreshes graph/bookmark projection, reports rejection; never updates local projection optimistically then silently treats animation/haptic as write success.
- Close verifies the most recent accepted command or no-op, retires owner before closing animation, shelf refreshes acknowledged snapshot; no whole-record close save. Preserve in-flight command/uncertainty state rather than pretend close succeeded.
- Formal route selection must be all-or-nothing: exact canonical bundled key uses admitted root only; imported paths and explicitly isolated simulator suites keep their documented legacy route. Do not first disable `ReadingRecord.save` while real writers still call it (would silently drop data); do not enable partial field dispatch and allow fallback cached save. After every formal caller moves, enforce canonical-key legacy access exclusion at boundary. Preview or lab must never trigger migration. Failure/absence/ambiguity is explicit HOLD, never empty default.

## Actual call-site conversion inventory

| Actual source | Replace with |
|---|---|
| DuoReaderApp L5–14; ShelfView L81–84,95–105,123–131,141–149 | Shared process owner before opening, read-only preview and same acknowledged snapshot handoff, active mounted reader lease, retire before close cover/seat. LibraryView remains mounted; hit-testing/AX is not ownership. |
| ShelfView L215–242 OpenBookView and ReaderScreen L87–107 initialization | Root snapshot for canonical formal route; no direct merged defaults load, implicit record rewrite, destination/mode/font overwrite at initialization. Explicit navigation/default policy only after admission and active owner. |
| ReaderScreen L144/158 and SpreadReader L110–123 | Fixed page command from active renderer binding; delayed landing ticket captured before sleep, stale owner/epoch/expected page rejected. PreviewOnly L73–80 removes interaction but not lifecycle fence. Haptic must follow acknowledged command or be explicitly gesture-only. |
| ReaderScreen L214–216 | Actual committed visible fixed window, current anchor+spread+count; existing visit helper supports strict lexical append and explicit missing-visited admission. No preview or speculative window visits. |
| ReaderScreen L265/269, L403/407 | In-reader companion/fullscreen Atlas note edits and citation navigation: same Reader owner, actual source reservation and active renderer ticket. Citation jump requires exact address/source, never index alone. |
| ReaderScreen L328,360,427–429,441,611 | Lamp turn, quote tap, editor anchor, TOC confirm, original page jump; explicit fixed/flow semantics. In continuous mode, direct page assignment can leave stale flowPosition; must choose defined pair-preserving route vs intentional mode transition rather than legacy fallback. |
| ReaderScreen L337–346,548–549 | Mode switch and default flowPoints initialization atomic typed fields, distinguish nil versus false. Global desk preferences do not directly persist per-book field unless explicit accepted intent. No implicit init mutation on read. |
| ReaderScreen L377–381 and ContinuousReader L12 | Remove whole mutable ReadingRecord binding on canonical route, pass snapshot and typed command/ack callbacks. Keep local demo behavior isolated. |
| ContinuousReader L53–61,68–69,126,144,285 | Existing locate fallback to original page start is visual-only when source mark stale/missing, not persisted success. Preserve nil mode vs false. Clamp/point defaults are UI choices, not permission to rewrite absent raw field. |
| ContinuousReader L187–192,207–218,316–320 | Turn, quote-selected offset, deferred pin jump use actual source UTF16 Character-aligned mark, old exact source pair, current render generation. Quote editor opens only on acknowledged intent. Combined page+flow mark one raw proposal. |
| ContinuousReader L223–227 | Actual printed leaf ranges and `ContinuousText.visitPrinted` semantics (not fixed spread helper). Accept only committed active geometry/source, lexical visited union preserving unrelated bytes. |
| ContinuousReader L366–371,405; ReaderScreen L585–592 | Passage pin insertion/deletion exact mark/source/generation; bookmark jump combines page+flow mark+mode atomically, not partial update. |
| ReaderScreen L463–466, LibraryView L546–550 | Existing/new/deletion note operations based on exact current raw, source quote and optional subject, one-use reservation; no whole cached save. Library and Reader same exclusive authority. |
| ReaderScreen L398–401 and L474 | First onChange graph projection only, no save. Close acknowledgement+retire only. |
| LibraryView L570/581 | Shelf and Atlas projection reads same authority. L586 imported route unchanged. |

## Proven primitive versus explicit unsupported boundary
- Strict lexical page token (existing required), fixed visit append including explicit absent optional first visit, fixed note personal edit/delete/new insertion and source/reservation proposals, already run as isolated exact Swift. Use selected strict codec rather than new serializer. Note ticket source/owner still not connected to root.
- Continuous pair exact selected afterimage `23d13035eb1e566b99b67f7338ef4ca3a0c211da` from recipe `70560656...`: existing active continuous with **existing exact old flowPosition**, accepted offset from exact canonical source, page/flow atomic preserving other bytes, no init, no mode change or missing old field. Do not use this to claim new reader resume or mode switching.
- Remaining production writer blockers: mode/flowPoints absent/nil/false transitions and atomic initialization; printed leaf visited range proof and lexical append; passage bookmark insert/delete exact mark semantics; combined mode+pair jump; defined original jump/lamp/citation behavior during continuous mode; missing whole-record policy. All are necessary before full activation.
- Safe independent compile next (optional) is a pure source-backed command dispatcher for implemented operations returning only proposals/unsupported, exact selected strict codec and actual note reservation API, no store or capability assertion. A standalone Linux pass cannot validate SwiftUI closure wiring, renderer ownership or App compilation, so a partial dispatcher is not itself a release milestone.
- Actual production migration prerequisite: iOS supported atomic no-replace, immutable backup plus exact baseline+source identity, typed envelope validation, directory identity and acknowledged readback, persistent post-publish uncertainty/reconciliation, no dual-write/legacy fallback. Existing Linux helper uses fixed synthetic no-replace names, Linux sha256sum and fixture schema; not an iOS implementation. Follow pinned migration boundary; cold orphan stays HOLD. All artifacts missing after arbitrary external deletion remains unresolved. Downgrade may show stale legacy even before writes; not supported.

## Required next native gate
1. Build actual root/Reader/Library adapter with all fields; no stock canonical bypass; two windows and stale hidden/backing/delayed landing, stale note editor, wrong route or edition all rejected with bytes retained.
2. Native formal entry, fixed page/visit, draw notes, shelf Atlas note edit while stale Reader callback attempts write, exact note and pin retained; close/reopen same original sentence and exact persisted bytes.
3. Continuous mode enter/exit, 20→22/24 points, active original page jump/lamp/quote/TOC, pin/deletion/jump, fold transitions, printed visit and exact source-pair cold reopen; no silent fallback. Native posture/targeted original-speed recordings separately verified.
4. Real isolated iOS file admission/first publish/no-replace failure/cold reopen, immutable legacy backup and legacy bytes unmodified; interruption and unknown/corrupt/missing/divergence cases fail closed. No source/host assertion substitutes for real native original recording.
