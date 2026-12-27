# D01 visible actual card count width correction after cue-cleared 36

A specific current source-policy mismatch, not an observed clipping diagnosis:
the multi-floor hall displays four fixed sample cards when no effective
history exists (including when all historical books are archived/missing).
The same source's compact multi-floor width policy tests recentBooks.count,
not visibleBooks.count. Thus exactly four fallback cards bypass the
existing 64-point floor-entry and shared row width budget, despite the
same actual rendered card count. Earlier #367/#368 proved labels and only
first card hittable/inside, not all four; don't cite those recordings as
proof that the remaining cards were clipped. Historical #369/#370
established compact budget for three/four genuine history cards.

One precise ordered source line on already proven cue-cleared combined36
map 29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f:
DuoReader/LibraryView.swift
dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc
→ 14dacd50bb13bbf0ef2ed7ce62cda5b0a670018a59fafa0cc0eadf7b290dbdf6.
Independent new same36 map
0739c4d9d83d7e5180c01dd0fd0e998057ef4253ae1cee7611948628399dd9fa.
Exact 35 other product paths remain byte-identical, including actual
CollectionStore and previous D04 selected-rack/cue-clear semantics.
No formal/main change; do not modify old proven 36 gate/history.
No change to opened history, persistent keys, dedup/cap, archive/recover,
permanent purge, unpin, section, title/truncation or order. A valid one
or two recent cards never receive filler; nonempty 1–4 branches and
single-floor/selected branches are the same. Existing min48 and max104
card width unchanged; for four fallback cards at provided available
width ≥350 the existing reserve158 + 4*cardWidth is within that width
(402→61 each, 466→77 each). Actual SwiftUI sizing/hit regions and optical
clipping remain to be verified; narrower widths retain existing scrolling.

Exact current formal public anchor 86bb6627fc4fabb042b5b9349045db4ee804a30b.
Package includes real exact source reconstruction/reverse on ordered 36,
and a pure Foundation Swift fixture generated from exact actual
CollectionStore.recentBooks, LibraryView.recentBooks/visibleBooks and
its three width declarations, not a separate product implementation.
The local cloud has no Swift toolchain: generation/arithmetic/negative
tests are offline only; actual new independent Swift host compile remains
pending, no repeated older host group necessary.

  python3 -I -B ci/d01-recent-layout-draft/check.py --repo . --ref "$ref" --out /private/scratch/d01-fixture.swift
  # Future actual Mac only:
  swiftc -O /private/scratch/d01-fixture.swift -o /private/scratch/d01-fixture
  /private/scratch/d01-fixture  # D01_VISIBLE_FALLBACK_WIDTH_OK
  python3 -B ci/d01-recent-layout-draft/test_check.py . "$ref" -v

Distinct next true UI boundary (not prepared or run here): normal actual
-fiveRackTest / -emptyRecents existing fixture with ordinary phone,
verify ALL four actual fallback cards inside/native-hittable and nonoverlap
on ground and actual upper floor (not merely labels/first card), then
real sample open/return demonstrates one actual card only, next real
distinct sample open/return demonstrates two no filler, actual personal
shelf recent swipe "移出最近" all entries restores four fallback cards.
Separate actual five distinct opens, duplicate promotion, archive/recover
and stable cold reload still unverified; old D01_RUN pre-seeds history and
must not be relabelled as five genuine opens. No fake history writes,
physical/fold/Duo claim, no native/push/workflow here.
