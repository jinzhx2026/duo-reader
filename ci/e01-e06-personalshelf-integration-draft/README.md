# E01 + E06 PersonalShelf composition candidate (source-only)

Both independent frozen patches modify the exact actual cue-cleared combined36
PersonalShelf postimage (088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059).
They do not modify the same functions:

- E06 changes only the earlier VolumeSnapshot declaration/open/worker-only
  chapter availability; one new ChapterSnapshotProvenance helper preserves
  optional immutable digest-verified chapter metadata. It does not alter
  the existing belongs(to:) method, note/progress, parsed paragraph indices,
  rendering, or annotation state. The extra cancellation check after parsing
  is retained. Chapter availability is not a visible/reading/chapter-end or
  model/summary claim.
- E01 changes only the later VisibleReading.annotationTarget, VolumeText
  openAnnotation and imported ink double tap, including exact tapped row,
  stable viewport, current snapshot, active/idle/overlay gates. It does not
  consume E06 provenance or change the snapshot initializer. It continues to
  reject wrong/adjacent row or blocked state without changing notes.

The unique source marker "// Begin visible reading" has byte-exact disjoint
regions: E01 keeps the complete earlier prefix byte-for-byte and E06 keeps
the entire later suffix byte-for-byte. The combined source is exactly the
E06 prefix plus E01 suffix. No conflict resolution, manual patch rewrite,
fuzz adjustment, or new behavior was needed. Both original Git patches
apply in either order with check/whitespace-error and both independently
reverse in reverse order to the standalone exact postimage and actual
baseline. Isolated Git apply temporarily uses 022 inside a private 0700
scratch tree to preserve the reviewed 0644 new helper mode under caller
umask077, then immediately restores the original mask even on error. New helper bytes, file modes, and all other 35 baseline path
postimages are exact.

| Exact source | SHA256 |
|---|---|
| E01 standalone shelf | cc95beb50d4a8920b8b46ad1a87b35c787f139db599c168a6a00ced71c70cbcc |
| E06 standalone shelf | 07e4a1a14886eef10530fd3a55aa1d1faba287a242fdf038b7f57200bab4b2f8 |
| Combined shelf | 53d208bbe85929ad1572a2c0387c4c14c0cda4df57a0b04a27c609b3267131b6 |
| E06 unchanged helper | 8726f42a9b9b771f98666673e3a1638a0979a214f9efb880967deb5ad9220983 |
| Exact new changed37 map | e3f634f2f2825e505e84fe20f743098cc573ea62ba90ad22104da056eef7da46 |

Exact actual36 source ancestry, original source freezes, independent compile
package and corrected E06 host dependency package trees are pinned. E01 pure
VisibleReading extract bytes are identical to its original standalone
extract (e16baa2f2fe52c5ba9dcb9587483f1a2e4b521a1129894d4f847d9ac4395874f).
All eight corrected E06 host extracts are byte-identical to its independent
reviewed expectations, including actual prepared ReaderLayout. The original
E06 extractor is loaded into an isolated module and its **input shelf hash
only** is temporarily rebound inside this process; committed historical files,
output hashes and historical results are untouched. No pure Swift/native
code runs in this source checker. The exact strict filelist parser can be
tested with synthetic 36 App + 1 XCTest records; no actual compiler
claim from synthetic records.

Offline:
    python3 -B ci/e01-e06-personalshelf-integration-draft/test_source.py "$PWD" -q

Separate exact detached disposable candidate only:
    python3 -I -B ci/e01-e06-personalshelf-integration-draft/prepare.py check --ref "$REF"
    python3 -I -B ci/e01-e06-personalshelf-integration-draft/prepare.py prepare --ref "$REF"
    python3 -I -B ci/e01-e06-personalshelf-integration-draft/prepare.py verify --ref "$REF"

No formal product merge, native, push, paid/cloud runner, public transfer,
recording, or private state access. Standalone E01/E06 actual evidence
history is not relabelled as combined37. Future exact real combined Swift
compile and corresponding scoped native acceptance remain separate.
