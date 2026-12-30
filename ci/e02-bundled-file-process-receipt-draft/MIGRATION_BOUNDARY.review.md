# E02 bundled record migration boundary — review only

Pinned stock source audit: product branch `codex/shelf-atlas-273`, commit `c7937d29550fe4a56703a86b5046b38131aa0522`. No App activation, source edits, or real data migration. Existing synthetic sequential Linux file receipt passed (separate writer PID 67 → reader PID 70, two update fsync/rename/dirsync); the prior isolated UserDefaults graceful-reopen established reader key missing. Neither result establishes iOS behavior, power-loss durability, cross-process CAS, or production ownership.

## Stock call-site pins

| Path | Git blob |
|---|---|
| `DuoReader/CollectionStore.swift` | `523db497f38d35e92b6376ee8553f51204928efb` |
| `DuoReader/ContinuousReader.swift` | `aa16a281c5832595776c5cbf9b1568ab05bed790` |
| `DuoReader/DuoReaderApp.swift` | `016e75ab3f5888f3d121016eb8859f39d3468cd2` |
| `DuoReader/LibraryView.swift` | `73ee907b5a7f391022f3b0da3a3c312057e6f882` |
| `DuoReader/PersonalShelf.swift` | `ad378abbd5e015fba5a144a9e52a29a7a9bcb516` |
| `DuoReader/ReaderScreen.swift` | `407216f2160bffe7c68f966f095d2d1c977b1992` |
| `DuoReader/ReadingRecord.swift` | `fd912b6e91bb853492c786a1d42407eb2593cd69` |
| `DuoReader/ShelfView.swift` | `e6eb00a5ad3e8abbb90fa9c5a191d0fcf3ec5284` |
| `DuoReader/AtlasBookDirectory.swift` | `4906e8bfb752bb0f1ce353acd1e4f55650ccf701` |
| `DuoReader/AtlasTopicCheck.swift` | `d28fd3736b80ea085a87109429fa5ec79fbcc217` |
| `DuoReader/CitationReview.swift` | `0ef0b53816dbef37132516bf0026410427b60ac6` |
| `DuoReader/ImportedBook.swift` | `e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d` |
| `DuoReader/PDFVolume.swift` | `a9cd5506afd1a33c977e4ba1b5cf22297ccbe2d1` |
| `DuoReader/PassageSearchView.swift` | `2e9f80a5354621488313e0a4a752d48925250f76` |

- `DuoReaderApp.swift:5–14`: one process-shared root authority alongside CollectionStore, injected into every WindowGroup. Per exact canonical sample key, exclusive lease, scene/window generation, transition epoch and revision; no callbacks after retire. UI event-loop confinement and stale issuance rejection, not a cross-process lock. Test routes must be separate.
- `ShelfView.swift:81–84,98–105,123–131,141–149`: retire Atlas edit owner/acquire Reader lease before opening; preview read-only and share same admitted snapshot; actual reader handoff; close command acknowledgement before retire, retire before cover/seat, no deferred stale save. `215–242` preview must not bypass authority. Hiding a view or disabling hit-testing does not fence callbacks; LibraryView remains mounted.
- `ReaderScreen.swift:87–107,398–401,403–409,466,474`: replace direct load with admitted snapshot; no initial onChange whole-record write, no cached whole save on close. Navigation, note editing/deletion/creation, visit, bookmark, mode/flow changes must become typed operations against latest raw under exact lease. `ContinuousReader.swift:12,190,211` mutates a binding; convert this path too or leave file writer dormant. Desk flowDefault/flowPoints are global preferences, not a migration payload or implicit record mutation.
- `LibraryView.swift:546–550,570,581`: bundled Atlas whole-record save and shelf/Atlas reads use same authority and latest raw; authoritative operations require exact source proof, reservation and current lease, no raw NewIntent bearer. `586` imported remains unchanged. `ReadingRecord.swift:148–162` legacy load clamps/filters or returns default; must never be migration admission or formal bundled fallback. Keep legacy typed methods for imported records and isolated test suite only, after explicit canonical key routing guard.
- Bundled keys are precisely the four stock sampleBooks identities (`DuoReaderApp.swift:69–72`); no prefix-only matching or imported keys. `CollectionStore.swift:644–646,675–681`, `PersonalShelf.swift:666–667,810,820,834–835`, PDFVolume, AtlasBookDirectory, CitationReview, AtlasTopicCheck and simulator PassageSearchView paths are imported only in audited inputs; leave unchanged. `-reader`, `-flowTest` dedicated suite and preview/lab are disjoint; no standard-domain migration in these routes.

## Single-authority migration protocol (proposed, not implementation)

Per bundled key, app-owned private persistent directory, pinned identity and nofollow/ownership/bounds checks. Each key has one current envelope file (itself the one-time migration manifest) containing version, exact key/edition identity, immutable backup provenance digest, revision and exact original raw bytes as current record on migration. No separate mutable manifest and no authoritative dual-write. Use explicit app persistent domain exact object/type, not merged defaults resolver. Strict record admission and edition/anchor verification; no load/clamp/filter/re-encode. Require exact persistent canonical source-byte identity (exact bundled key + versioned canonical edition content; never ephemeral Book.id), valid in-range known fields, no unknown/duplicate/explicit-null unsupported path. Missing key, wrong type or malformed/ambiguous legacy data is HOLD; do not initialize absent whole record under this scope.

1. Under one process-root lease with all stock writers fenced, read and strictly admit exact legacy raw; require trusted directory state and absence of artifacts for first admission.
2. Create immutable legacy backup (application never edits/deletes) with exclusive no-replace creation, bounded data, file sync and directory sync, exact readback; reread same persistent-domain legacy raw and require equality immediately before publication. No destructive cleanup or rollback.
3. Stage current envelope with exact raw, key, edition, version, fixed initial revision and backup digest; sync/readback. Publish atomically with a **verified no-replace primitive**, never an overwrite rename for first publish. Candidate same-directory linkat/exclusive Darwin primitive requires actual iOS SDK/API/FS validation, including existing-target fixture; if no supported primitive, disable. Directory sync and read back exact published bytes and identity before success; uncertainty after attempted publication latches and blocks further writes. Persistent postpublication uncertainty/reconciliation across process death remains unimplemented and is a prerequisite. Readback success is only acknowledged operation, not power-loss guarantee.
4. After published, every bundled read and typed commit uses envelope only. Legacy key and backup are never overwritten or removed. Validate exact key, persistent edition source identity, current revision, baseline legacy bytes, exact backup association and immutable backup digest at every cold reopen; if legacy differs from backup, HOLD (possible older app divergence), no automatic merge or return to stale legacy. Same-process revision/lease check + actual byte/identity preflight + write/readback; no external CAS claim. Existing file receipt's rename overwrite is permitted only for later update by this single in-process authority, not initial migration.
5. Absent envelope + present backup on a new process is always HOLD: cannot distinguish interrupted prepublish from deletion after updates. Only uninterrupted original transaction, holding lease and proving publish has never been attempted, may finish its prepared first publish. Any missing/corrupt/unknown envelope or backup, changed legacy, identity/mode/ownership failure, stale revision, unexpected artifact, or uncertain publish is explicit read-only/recovery HOLD; neither default blank nor legacy fallback. If both artifacts are externally deleted, initial absence cannot be distinguished without independently trusted installation history; don't claim automatic safety against arbitrary external deletion. A recovery/reinstall policy and native storage lifecycle proof must be decided before enabling.
6. Downgrade is not a supported writer path: old code may immediately SHOW stale legacy even before writing and cannot be fenced by new code. No automatic downgrade compatibility. Detect divergence on reopen; do not promise prevent it. User-visible recovery and rollback must preserve all current and original bytes, never auto overwrite one with the other. No blanket claim that backup is tamperproof.

## Required actual gate matrix (not run by this review)

| Scenario | Required result |
|---|---|
| Strict existing valid raw including notes, legacy optional nil vs empty, escaped keys/order | First envelope exact raw, verified immutable backup, unchanged exact legacy key; no mode/page rewrite by migration |
| Legacy absent, non-Data, malformed, unknown/null/duplicate, foreign edition/key | HOLD; no first-write/default or destructive action |
| Existing target on first publish; wrong symlink/type/owner or bounds | No overwrite; fail closed; verify native no-replace primitive on same FS |
| Interruption after backup, before publication; after publication before acknowledgement; backup orphan on cold restart | HOLD or independently verified current only under explicit recovery; no stale fallback or automatic resume |
| Missing/corrupt envelope, missing/corrupt backup, invalid version, old-client legacy divergence | HOLD; no mutation or downgrade merge |
| Two windows/Atlas-to-Reader rapid transition and stale closure; flow mode/bookmark/note concurrent latest update | Exclusive generation/lease and typed operations, unrelated raw bytes preserved; rejected stale callback cannot overwrite note or visit |
| Same-process successful close and clean separate native process cold reopen | Exact current bytes, same page/source sentence/bookmark/note content; immutable backup and unchanged legacy verified independently |
| Formal simulator normal entry + opening/closing/Atlas actions in relevant Duo postures | Targeted original-speed uncut video and actual native lifecycle, no synthetic scope substitution |

Before enabling, all typed writer operations and actual ownership/read routing must pass, including continuous reader and missing-record policy; this review intentionally does not activate a partial page/visit writer.
