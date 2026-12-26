# Dormant A06 ordered integration after exact second batch

Exact final second-batch activation b8d13731ef26871b412385d8c021d0c816edcc21,
parent 15baf990692ab4e358e7c0dfc9afe9b01a758cce. Regenerated exact 84-pin
workflow SHA256 776ce62a61c247c639e0ec84f24756f2df7a293fb0e50fbf122e509de44d77c4,
ran actual source check and prepare, verified all 30 final paths.

Original standalone patch fails direct application on PersonalShelf due to
D10 region calculation adjacent to BookPaper. Exact three-way merge applies
cleanly; ordered patch has precisely identical changed lines per file as the
standalone candidate, with different context and correct ordered source pins.

- PersonalShelf.swift 2a6d294be5cc2d2891e2a5e7e59faa8f854ce02dd8133d80a5ea4e02767c3b02
  -> 6fd3aa06e6bb3034ab912571a79e82b068610d75b6c5af87cc2a4ad36147c926
- LampSettings.swift 7da1bd773c28b1cf7f4dc82704aaf0acc61cd59ce8cb2bae521de221be4ae0b5
  -> 5da9baea3de96b7fffbec278d5d47ddeabfba6224f9ac9b2503ddd3e0e84d0ce
- OwnedReadingAppearance.swift absent -> 9e207478a21b06cda3102fe110722a10eb70083b22cbf7028d729268c3f6f57a

All 28 other second-batch paths byte-identical. Patch reverse restores entire
prepared source byte-for-byte. A03/D10 RTL region/width/offset/margin and E07
recycle changes are preserved, as is prior explicit local-insight consent desk
logic. Exactly 31 final paths with A06 alone; if E02 also added, 32 paths, and
needs separate explicit gate. Existing 30-path pinned gate must remain immutable.

Offline test:
    python3 -I -B ci/a06-owned-appearance-ordered-draft/test_ordered.py <complete_repo> ci/a06-owned-appearance-draft/owned-appearance.patch

Actual test passed including generator, exact source check+prepare, standalone
edit equivalence, pre/post hashes, 31-path scope, reverse and reapply. Reuse
unchanged original A06 AppearanceCheck.swift and generated user-entry test;
actual Swift, app, UI, receipt not run. Existing PaperTools width-adaptive layout
is retained unchanged; adding a fifth command when a source link is present
(and fourth otherwise) still needs actual phone/Duo geometry, actual settings
readback and scroll-anchor roundtrip checks. No native pass or A06 closure claim.
