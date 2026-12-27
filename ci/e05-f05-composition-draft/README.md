# E05 truthful scope + F05 exact direct source · independent composed38

Source-only integration audit, no formal merge and no native acceptance
claim. Exact root review 1681d9a7f96f2140b8087506990a01962f809b47 /
7e715d25ae60f943b692efad0fc02ee70b225624; formal five paths remain
1cede001a6f0767e31b81f4980e47b206ff31c60. Exact independently reviewed
E05 source freeze dde3f7abe621ec000d00b658308b454fcd2f3a6f /
bd5bb5ea9261a3960ae1bdec89ac21848010ff5e and F05 source freeze
078d29d84bf12ff9511c70002a9b97445f40bdc9 /
5b63ef15bb3cc5f2c0db96dd075bf59ef0534551.

Actual cue-cleared combined36 prior map
29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f.
Both already reviewed independent patches share StarAtlas.swift but
their hunks are disjoint: E05 only replaces a whole-book admission guard
and the scope header caption, F05 adds ephemeral chooser state, actual
same topic/root PageAddress resolution, source selector and fresh
quote check identity. E05 adds pure scope helpers to KnowledgeMap, not
graph construction, evidence ranking, passages or focus. F05 exact helper
unchanged. Real reconstruction tests apply E05 then F05 and reverse/reapply
both, apply F05 then E05 and reverse/reapply both, require byte-identical
postimages. The new union patch separately applies, reverses and reapplies
the exact same result plus the untouched F05 helper; no additional
product delta or prior-path alteration. This demonstrates source
composition, not actual native interaction acceptance.

Three exact composed product paths:
* StarAtlas.swift a6f1fc07… → a783338bd893861c1df7ac42bdf47c90023ac0cea47325abc50ed191eb7c7386;
  intermediate own E05 38ff6913… and F05 e7f4fae2… both verified.
* KnowledgeMap.swift formal ad7b7358… → exact E05
  a367928a70caa9e784328fa302755cb6ebece24db638b4b0ae6cb46af9dce9ed.
* AtlasTopicSourceRoute.swift new exact F05
  e112b90e40396883738dd8a840056617ee68ead42f8d3ef8f79473b40bd6cca2.

Result independent 38-path source map
befde8e943323664f82f98db274db8d03b45637ef175266a3ff71ba12a399717
(35 old product paths unchanged, one old product path changed,
two newly tracked paths: existing formal KnowledgeMap plus new F05
helper). No app build in this source candidate. Neither independent
actual acceptance history is merged, replaced or copied. Do not confuse
this with either grouped39 or any other existing scope.

Truthful caption remains neutral for imported or unvisited candidate
evidence; only actually seen fixed passages use the previous read-page
caption. Whole explicit option remains single fixed edition only.
The chooser never treats caption as permission. If actual current
graph scope changes, an offered exact address that remains valid in
the same topic/root may resolve, a disappeared address rejects, and
a newly admitted whole-book address was not originally offered and
must reject. No quote or positional/book-title fallback, no access
without existing imported AtlasTopicCheck, no new persistence, reader
launch, notes/seen change or network. Actual prior A08 comparison and
existing refresh/quote methods byte-identical.

New single pure compatibility fixture targets combined graph/model:
genuine fixed seen scope and explicit whole scope, neutral mixed sparse
import, same visible title/different exact key, original imported
paragraph number, stable re-rank resolution and rejection on scope
removal/newly admitted address, changed root/duplicate, records and
graph unchanged. It uses actual production KnowledgeMap/AtlasTopicSourceRoute,
LibraryTexts, ReadingRecord, ReadingWindow **and ReaderLayout** (actual
TurnPickup dependency closure, no host stub). Original E05/F05 fixture
source hashes verified, not rerun as old independent native evidence.
Future actual host runs only this new fixture, then independently
strict app compile if authorized.

Offline exact tests:
    umask 077
    python3 -B ci/e05-f05-composition-draft/test_check.py . <exact-ref> -v
    python3 -I -B ci/e05-f05-composition-draft/check.py --repo . --ref <exact-ref> --out /private/new-scope-route
Future actual Swift host (not run here):
    python3 -I -B ci/e05-f05-composition-draft/check.py --repo . --ref <exact-ref> --swiftc /path/to/swiftc
    # E05_F05_SCOPE_ROUTE_COMPOSITION_OK
Output only three exact product postimages and manifest, no source
checkout changes. Actual combined scope UI/sheet/cancellation/stale
quote/whole toggle, readable header and no graph/record mutation still
need distinct authorized native acceptance. No raw, push or workflow
activation.
