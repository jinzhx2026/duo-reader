# Dormant imported ReadingRecord mutation boundary — 0e15e499ed8f68b2a7905c5bb4c4970665b5d682

Status: source-only draft. No active app source edited, no product Swift compilation, no native/UI claims. The Swift fragment below uses actual ReadingRecord and UserDefaults types. The JS model is an independently executed behavioral abstraction, not a language port or Swift result. Never activate only the Atlas callsite: that leaves bypass writers.

## Source-pinned census
{
  "DuoReader/AtlasBookDirectory.swift": "4906e8bfb752bb0f1ce353acd1e4f55650ccf701",
  "DuoReader/CitationBrowser.swift": "be7e790c8c60e2191d2cd293270f0da935570bec",
  "DuoReader/CitationDecision.swift": "7c6a635c9510b3923a0820953790599485fa18ee",
  "DuoReader/CollectionStore.swift": "523db497f38d35e92b6376ee8553f51204928efb",
  "DuoReader/DuoReaderApp.swift": "016e75ab3f5888f3d121016eb8859f39d3468cd2",
  "DuoReader/LibraryView.swift": "73ee907b5a7f391022f3b0da3a3c312057e6f882",
  "DuoReader/PDFVolume.swift": "a9cd5506afd1a33c977e4ba1b5cf22297ccbe2d1",
  "DuoReader/PersonalShelf.swift": "ad378abbd5e015fba5a144a9e52a29a7a9bcb516",
  "DuoReader/ReadingNote.swift": "fda1448452e203b3c16af12a23a6a03a5f157586",
  "DuoReader/ReadingRecord.swift": "fd912b6e91bb853492c786a1d42407eb2593cd69",
  "DuoReader/ShelfView.swift": "e6eb00a5ad3e8abbb90fa9c5a191d0fcf3ec5284"
}

Fetched and inspected all 72 DuoReader/*.swift files at exact commit. Primary owned-key writers:
- PersonalShelf.swift VolumeText keep L658–668 changes paragraphCount/page/first visit, writes .paragraph and cached ReadingRecord. Callers include close L673, scroll L718, lamp L778 and open initialization L834–837. Dwell L791–810 awaits hash/tag work then updates cached record/extract. Reader-note L812–821 invokes snapshot.capture on cached record and saves even if capture did nothing; note sheet currently void auto-dismiss. Route DOCX through this same owned reader (ShelfView dispatch L115–121; PersonalShelf DOCX view L721–725); TXT/EPUB likewise. Do not assume DOCX qualifies for Atlas source validation.
- LibraryView.swift L546–550 reads/clamps/annotates/saves same key from source projection. Separate sample-only branch (ordinary sample keys) remains unchanged; actual imported legacy private-note operations must use boundary, never introduce provenance. Temporary route to reading-page editor remains distinct.
- PDFVolume.swift L109–119 loads latest primary record and visits page, then saves .pdf-v1 anchor. L122–124 also saves sidecar on independent anchor actions. This is a real primary owned-key writer even though PDF is outside current Atlas eligibility. Gate both primary and anchor sidecar with live reader lifetime and exact volume, including post-await load. Do not route PDF into TXT/EPUB proof.
- CollectionStore.swift L628–648 removes file then both sidecars and primary key; archive/recover use change L607–625 and can create membership ABA. Simulator-only preparePassageEPUB L665–682 seeds a new record + paragraph sidecar BEFORE manifest append; fixture setup only, separately isolate/precondition fresh key, no production bypass.
- ReaderScreen.swift L400/474 writes sample records only in actual integrated ShelfView dispatch L108–130 (owned PDF branch, then other owned, then sample ReaderScreen). No production owned-key mutation in the opening preview (ShelfView only loads). AtlasTopicCheck, AtlasBookDirectory and PassageSearchView only read primary records. 
- ReadingRecord.load L148–158 silently defaults/clamps on missing, corrupt and out-of-range. ReadingRecord.save L160–162 discards encoding failure. Neither qualifies for transaction writes.

## Concrete Swift split / migration, not yet applied
Proposed dormant code can be inserted at the unique CollectionStore.swift anchor "@MainActor\nfinal class CollectionStore: ObservableObject {" (before it), using existing import Foundation. It is intentionally unreferenced; store it as .swift under ci draft directory so it is not app compiled. Actual eventual app wiring must add private let importedRecordAuthority = ImportedRecordAuthority() inside the class, then expose only typed internal wrappers with opaque sessions/versions (public reader callers must not receive arbitrary mutation closures). Keep current persistence format and keys; no second authority/database.
  
1. CollectionStore wrapper begins a reader/imported editor session only when !locked, exact single live OwnedVolume and canonical key/path identity are present. Capture before any async work. Recheck exact live membership immediately before every primary mutation and sidecar write; gate writes when manifest transition active. For reader reopen acquire a new session. Do not provide a "session from current stale view" escape hatch after failed lifecycle check. The adapter itself relies on these wrappers; membership is not authenticated by the key string.
2. At manifest change after successful manifest write and BEFORE index = next (L532–535), invalidate lifetimes for changed live entries (old/new symmetric difference by full OwnedVolume; conservative invalidation on metadata change acceptable) and changed bin entries where relevant. Use transition guard/defer around publication to reject synchronous reentrant writers. Invalidation before publishing index means archive→recover/reimport of same bytes cannot revive old reader session. A metadata-only change may conservatively require retry. Rotate on successful purge before clearing records/sidecars; make purge gate explicit. Starting a session after archive/purge is impossible through live wrapper; do not move this gate into bare adapter. Initial direct fixture assignments before live readers need explicit isolated setup, not production raw write. Existing collection.revision includes floors/focus/jackets and is NOT a precise primary-record write version. 
3. Position keep: typed delta on latest strict record, set paragraphCount/page; add first visit only if current seen empty. Save .paragraph only after accepted primary set/readback, same synchronous live guard; report unconfirmed set as reload-required, not no change. Preserve current last position policy and sidecar compatibility (currently open uses .paragraph integer), but two keys are not atomic. All close/open/scroll/listening keep callers use this one path. Replace cached reading state only with latest returned record. If another writer updates while visible, reload on authoritative refresh; stale UI display is not a mutation permit.
4. Dwell: acquire live session before hashing awaits; retain same ticket/current dwell, cancellation, file/source and exact excerpt checks. After await, same lifetime and latest record loaded inside typed delta, source.capture(...afterDwell:true, annotation:nil, into:&latest). Never capture on cached whole record. Do not change reading.page, note/absence or visit in dwell. Post-delete dwell may independently remember an extract but cannot resurrect a note.
5. Reader-note sheet: explicit save/delete vs cancel (change ReadingNote only through prepared independent UI module), old note/record version captured when editor starts, commit on exact current version and separate source/intent gates; use existing exact old-proof semantics for private legacy notes, no automatic recertification. Existing VolumeSnapshot.capture can change extracts as well as notes; retain reader-specific behavior only as specifically reviewed, do not borrow it for Atlas verified-note-only write. Future Atlas verified editor demands its own nonce plus expected Version; token here is equality evidence, not standalone write permission. On conflict keep draft/reload, never overwrite a newer note by rebase. 
6. Atlas private legacy/sample branch split at exact callback; owned mutations use authority version plus explicit intent (source proof separate), sample branch unchanged. Verified Atlas writer performs annotation-only update from full exact row, source hash/eligibility recheck outside and latest same-version check inside. Do not use projection as storage record. 
7. PDF typed primary delta on latest valid record sets page and visits; .pdf-v1 save uses same live session and primary accepted outcome where combined with page selection. Independent font/reflow/line anchor writes are guarded by that lifetime too. PDF load captures lifetime before awaits and cannot restore a dead key. Do not conflate with dual PDF UI acceptance or claim sidecar/record atomic crash consistency. 
8. Purge is synchronous main actor, actual file removal and manifest authority as today; after success remove primary and .paragraph/.pdf-v1 under invalidated lifetime. Any late queued reader/dwell/editor/anchor call must fail, including purge→same-digest reimport. On purge file-delete failure, rollback manifest as current; old lifetimes may remain invalidated conservatively.
  
The Swift adapter uses exact Data and per-book generation together. Raw A→B→A through coordinated writers changes generation even when exact bytes return. Outside-authority same-byte ABA, external process writes, raw duplicate JSON object keys, Unicode exactness/unknown schema compatibility and power loss/durable commit remain independent gates. The conservative canonical round trip blocks unknown decoded-away fields, repeated Set array values and explicit null encodings, but may reject valid legacy shapes and does not prove raw duplicate-key rejection. Validate against real Codable synthetic fixtures and genuine backwards schema before activation. JSONEncoder may reorder Set members, so normalize only known Set arrays for comparison; do NOT normalize source strings. A cancelled task after successful set must still show committed/reload outcome. In-process readback is not disk durability.
  
## Required native acceptance
Distinct old/new PIDs, exact same book key/source revision/full row with both literal topics; save/delete on valid verified source preserves page, bookmarks, visits, independent verified extracts and all other notes, no resurrect after queued keep/dwell. Reopen from genuine process restart. Exercise corrupt Data/wrong type/unknown shape with old bytes retained, no silent repair/no close, absent-only fresh path, archived/recovered/purged/reimported same digest invalidates old session, same-byte ABA, cross-book and foreign owner tokens, cancellation before/after commit; simulate queued schedule deliberately and report that test, not unobserved current product race. Verify PDF sidecar no recreation after purge and sample reader behavior unchanged. No product activation without all ownership paths, strict schema compatibility, native source/UI checks and separate authorized environment.
  
## Actual source controls (23/23) 
Anchor checks run over pinned sources, full tree writer census above. Checks are not compilation.
[
  [
    "reader keep full cached write",
    "PersonalShelf",
    "reading.save(key: volume.storageKey, store: .standard)",
    3
  ],
  [
    "reader position sidecar",
    "PersonalShelf",
    "UserDefaults.standard.set(i, forKey: key)",
    1
  ],
  [
    "reader close funnels keep",
    "PersonalShelf",
    "keep(requestedParagraph ?? readingAnchor ?? reading.page)",
    1
  ],
  [
    "reader scroll funnels keep",
    "PersonalShelf",
    "if let i = readingAnchor, !closing, lamp == nil { keep(i) }",
    1
  ],
  [
    "reader lamp funnels keep",
    "PersonalShelf",
    "keep(target)",
    1
  ],
  [
    "reader open funnels keep",
    "PersonalShelf",
    "if let position { keep(position) }",
    1
  ],
  [
    "reader dwell source verify",
    "PersonalShelf",
    "return source.matchesFile(url) ? terms : nil",
    1
  ],
  [
    "reader note captures",
    "PersonalShelf",
    "snapshot?.capture(i, key: volume.storageKey, quote: quote, terms: terms, annotation: note, into: &reading)",
    1
  ],
  [
    "atlas untyped writer",
    "LibraryView",
    "record.save(key: id.book, store: .standard)",
    1
  ],
  [
    "pdf primary writer",
    "PDFVolume",
    "record.save(key: volume.storageKey, store: .standard)",
    1
  ],
  [
    "pdf anchor writes",
    "PDFVolume",
    "UserDefaults.standard.set(data, forKey: key)",
    1
  ],
  [
    "purge primary clears",
    "CollectionStore",
    "UserDefaults.standard.removeObject(forKey: book.storageKey)",
    1
  ],
  [
    "purge text sidecar clears",
    "CollectionStore",
    "UserDefaults.standard.removeObject(forKey: book.storageKey + \".paragraph\")",
    1
  ],
  [
    "purge pdf sidecar clears",
    "CollectionStore",
    "UserDefaults.standard.removeObject(forKey: book.storageKey + \".pdf-v1\")",
    1
  ],
  [
    "manifest publish",
    "CollectionStore",
    "            index = next\n",
    1
  ],
  [
    "seed writer",
    "CollectionStore",
    "record.save(key: key, store: .standard)",
    1
  ],
  [
    "owned PDF dispatched separately",
    "ShelfView",
    "else if let volume = book.owned, volume.file.hasSuffix(\".pdf\")",
    1
  ],
  [
    "all other owned dispatched to VolumeText",
    "ShelfView",
    "else if let volume = book.owned {",
    1
  ],
  [
    "sample separate ReaderScreen",
    "ShelfView",
    "ReaderScreen(book: book, destination: destination,",
    1
  ],
  [
    "decode fallback",
    "ReadingRecord",
    "else { return Self() }",
    1
  ],
  [
    "lossy clamp",
    "ReadingRecord",
    "record.annotations = record.annotations?.filter",
    1
  ],
  [
    "void encode write",
    "ReadingRecord",
    "if let data = try? JSONEncoder().encode(self) { store.set(data, forKey: key) }",
    1
  ],
  [
    "one production store",
    "DuoReaderApp",
    "@StateObject private var collection = CollectionStore()",
    1
  ]
]

## Actual behavioral model controls (19/19)
[
  [
    "empty only when absent",
    true
  ],
  [
    "save initial",
    true
  ],
  [
    "A->B",
    true
  ],
  [
    "B->A exact bytes",
    true
  ],
  [
    "ABA stale despite exact bytes",
    true
  ],
  [
    "keep after edit preserves new note",
    true
  ],
  [
    "dwell after edit preserves new note",
    true
  ],
  [
    "confirmed delete",
    true
  ],
  [
    "queued keep doesn't resurrect",
    true
  ],
  [
    "queued dwell doesn't resurrect",
    true
  ],
  [
    "cancel before compare preserves bytes",
    true
  ],
  [
    "cancel after delta before set preserves bytes",
    true
  ],
  [
    "foreign book token refused",
    true
  ],
  [
    "foreign authority token refused",
    true
  ],
  [
    "cross-book mutation does not alter a epoch",
    true
  ],
  [
    "purge and reimport same key invalidate old session",
    true
  ],
  [
    "corrupt data retained",
    true
  ],
  [
    "wrong range retained",
    true
  ],
  [
    "unconfirmed set not reported as no change",
    true
  ]
]

## Files
`ImportedRecordAuthority.swift` is the dormant proposed fragment for CollectionStore.swift, not a standalone build target. `model.mjs` is the executed behavioral abstraction. Run `python3 verify.py <exact frozen checkout>` and `node model.mjs`; neither proves Swift compilation or runtime. The private core's arbitrary delta callback must never be exposed to views. The source pins and conservative schema review remain mandatory before integration.
