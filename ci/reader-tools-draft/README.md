# A03 · same-region reader toolbar geometry (dormant)

Formal source baseline: `1cede001a6f0767e31b81f4980e47b206ff31c60`. No workflow, product branch, or existing UI test edits. Roadmap A03 requires 44pt buttons, no crease crossing, no pagination change on narrow/inner/large-text screens.

## Grounded defect and minimal change

The old built-in fixed and continuous reader width uses the full paper width minus two times `abs(controlsOffset)` and both safe insets, but centers independently at the physical pane center (fixed reader only offsets asymmetric insets in one comparison branch). Example, in a synthetic 400pt single pane with trailing inset 130, eight old commands fit four per row; their existing padded toolbar is 199pt wide, centered at x200, ending at x299.5 even though the safe edge is x270. This is a source arithmetic counterexample, not an observed device failure. Similarly a 700pt vertical spread with active hinge [342,358], trailing inset100 has physical right pane center529 and a safe right edge600; existing row sizing may extend past it.

`reader-tools.patch` adds a pure horizontal `PaperToolRegion` to ReaderLayout and uses its *same* width and center for both opened toolbar and hidden 44–88pt margin control in ReaderScreen and ContinuousReader. It intersects actual logical safe insets (explicit LTR/RTL mapping) with an existing physical pane and known active hinge rectangle/spine, retaining the original preferred physical pane wherever it fits one 44pt command + 14pt existing toolbar padding. A narrower preferred pane falls back to the other only if larger; content remains original. Horizontal offset is independent of pagination, text, gestures, settings, and record/history. No visual design/styling, command size, row algorithm, dynamic type, tool IDs, first-hint animation/timing, or reduced-motion changes.

`d10-ordered-import-followup.patch` is **separate and NOT part of the first candidate**. It updates only PersonalShelf's VolumeText toolbar/margin with the same geometry. Rebase and independently verify it after any D10 edits; do not overwrite or co-activate existing D10 candidates. Legacy controlsOffset remains to retain exact historical use/tests until follow-up.

## Verification and limits

From a disposable checkout of exact baseline, apply only the first patch. `git apply --check reader-tools.patch` and actual disposable apply succeeded. The follow-up separately passed apply/check against the untouched exact PersonalShelf preimage after the first patch. No repository writes. Source-bound arithmetic Python tests (5/5) ran from baseline repo using `python /path/test_geometry.py`; set DUO_READER_REPO if not running from repo. They explicitly verify source formulas and historical constants, old-red/new-green, LTR/RTL, both physical folds and bounded grids. Swift compiler not available: `swiftc DuoReader/ReaderLayout.swift /path/ToolRegionChecks.swift -o /tmp/reader-tool-check && /tmp/reader-tool-check` is supplied but not run. Compile iOS App separately. Existing UI/historical tests unchanged.

Native acceptance still needs actual frame/hittability and first-discovery checks under asymmetric safe area (both sides), RTL direction, open/closed/static and active fold, fixed/continuous/import (follow-up), comparison pane, rotation, large text, paging unaffected and outside tap/long press. Arithmetic covers horizontal geometry only; it does not prove SwiftUI RTL placement, vertical row fit on unusually short stacked panes, first hint pill width, or system gestures. If a physical safe region is less than 44pt, a 44pt target cannot fit; 44–57pt cannot contain all old decorative padding. Candidate preserves hit target rather than falsely promising impossible dimensions. This is not A02 first-hint or A06 native scope acceptance.

A06 route review: current historical AisleTests deliberately opens `parallel-open` from active listening settings, while ImportTests accesses import/parallel from hall. Despite broad wording, removing that active route would break intentional current behavior; no A06 product changes proposed.

## Exact SHA-256 source preimage -> postimage

| file | pre | post |
|---|---|---|
| ReaderLayout.swift | bbbb19ece7feccdeda32f6e30ef46f73dc7691626114ea06693daf724d857e54 | 89f92080cac6396585e3c9f4292d9e94c3c3342e2574e10f4a270f15bf7ae3d0 |
| PaperTools.swift | 79737c3d5dfd7ddfd2a55df60b03a623c92065846308f0e914cb571fd66e258b | c41520a086601fdf4e093d54c8b34255c8a84765ac4bb23a0135482bd3d5f9ed |
| ReaderScreen.swift | da49f53e2b7853895560c5be9689604429e483f4a939a83550a28b30a8d0cd76 | 0620e8cd4a846b35698be05507f941b84c80530253ba5ff27aac8395fc2a08ef |
| ContinuousReader.swift | 1207f69f9c35a9315ce18b2ac5bac790c4c8a2b360624455f5bd1e7a85fcde49 | 7f2ab10e93712866d06366bd3636d7e049c7f29c6a9ad0354bf66a2920c46cea |
| PersonalShelf.swift (D10 follow-up only) | baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89 | 30d4ee087daab3dfea142a74f764bfd769ef7b5cd1e0c33a3da3e8ee18f9a80c |
