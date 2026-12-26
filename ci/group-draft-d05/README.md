# Dormant D05 classification draft identity / reorder guard

Roadmap D05 calls for rename/floor-move retaining the same classification
motif. Historical UI #375/#376/#377 exercised the common rename/reorder paths.
This candidate addresses a different source-model bug: GroupForm previously
saved the existing captured ID if found, but otherwise fell back to insertion.
A stale edit of a removed group therefore resurrected it under the old ID.
An existing edit could also overwrite a changed title/keywords from a stale
snapshot. These are source-level counterexamples, not claims of observed UI
failures or multi-device sync behavior.

Explicit create vs edit intent now goes through a pure Foundation-only
GroupDraftPolicy. Existing edit resolves the *current* index by its exact ID
and requires unchanged original name/keywords; an intervening pure reorder is
allowed and keeps current position. Removed/changed IDs or ambiguous catalog
reject without inserting or overwriting, until the user cancels/reopens. New
creation uses existing generated UUID and cannot replace an existing ID.
Retain title trim/24-character limit/case-insensitive duplicate, keyword
separator/lowercase/deduplication, and prior insertion-at-front semantics.
Inbox name-only edit preserves hidden keywords rather than editing them.
Cancel remains dismiss-only; all animations, presets, existing IDs/accessibility
and plaque/geometry rendering remain unchanged. Exact same classification ID
means existing motif hash remains unchanged across supported rename/move.
The snapshot guard is not a cross-process generation protocol; a hypothetical
ABA recreation with the same ID and exact value is not detectable, and the
normal app creation path generates a fresh UUID.

Product scope is exactly GroupEditor.swift and new GroupDraftPolicy.swift.
Neither CollectionStore, LibraryView, archive/3D geometry, visual motif nor
reading code is edited. Formal project stays untouched. Original GroupEditor
SHA256 531fa7d9e9bcdb0e57bf6f8fbbb2142394ab7f620ac44ce4e4166771a1a44114,
new GroupEditor b8f701615d7428cfab6754f8ef4e0bb3aa3bc37119fb865c6204254719a8cf8c,
new policy 475a8d2c521472de1473fa00dd32318c2a93e9f68288e12a6755d2218822aad2.
Patch SHA256 77e14d44af9df7aa92f0ba8bec5a621d1687769e6f6ce6fdb1712eca95b3e1a5.
Base 57f582902fd2cf013a4f8a1d56a5b3ccb7a03a2b.

Only in a reviewed disposable exact-base checkout:

    git apply --check ci/group-draft-d05/group-draft.patch
    git apply ci/group-draft-d05/group-draft.patch
    python3 -B -m unittest discover -s ci/group-draft-d05 -v
    swiftc DuoReader/GroupDraftPolicy.swift ci/group-draft-d05/GroupDraftPolicyTests.swift -o /tmp/group-draft-policy-tests
    /tmp/group-draft-policy-tests

The five source-bound synthetic Python tests passed on actual patched files,
including clean git apply/check; standalone Swift tests are included but local
Swift compiler unavailable, so no Swift compilation or actual UI claimed.
Future exact Mac gate should compile model, rerun real existing create/edit/
cancel, long name/duplicate/boundary/reorder and motif identity unchanged.
Do not claim physical weak-light, fold, gesture or visual verification from
the synthetic tests. Keep as isolated candidate until separately reviewed.
