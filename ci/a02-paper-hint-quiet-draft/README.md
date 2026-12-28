# A02 first hint animation honors desk quiet, independent source-only review
Public HEAD 0b78d32e23ecefcbf0e9c94340d72cfd6d10b39d at review time. Existing A02 first-hint persistence and midpoint native proposals are distinct: mount seen flag, earlier suppression, actual hard-stop/seen-only cold persistence remain separate. Existing B10 closing quiet changes only ClosingJacket; E04 quiet only ReadingNote/Constellation; D03 live reduction only selected category turn. No previous A02 quiet-policy candidate found. ReaderScreen and LibraryView already compute system accessibility motion OR existing desk.quiet (reader and library both). PaperMargin reads only real system accessibilityReduceMotion, so quiet-only mode still *requests* easeOut 0.2/0.3 seconds for first hint show/hide. This is precise source-policy inconsistency, not actual visual proof or a claim that quiet must hide hint or disable gestures.

## Exact source pin and reconstruction actually performed
Read formal DuoReader/PaperTools.swift Git blob 8d920d00e8ccca1df23e57a51331de2dfbea9375, SHA-256 79737c3d5dfd7ddfd2a55df60b03a623c92065846308f0e914cb571fd66e258b.
- Apply only its hunks in ci/a03-minimal-formal-integration-draft/a03-minimal-five-path.patch, Git blob 25bed80a5aababce0d01e3580b5adb8b88732667. Exact output SHA-256 c41520a086601fdf4e093d54c8b34255c8a84765ac4bb23a0135482bd3d5f9ed (matches A02 prior36 pin).
- Apply only ci/a02-first-hint-persistence-draft/a02-first-hint-after36.patch, Git blob 87aabced62f403b64d2403a4dda55f956953180a. Exact output SHA-256 eda15c4ff424950f7c1de4e32a7ba389d2ca416d7fafac31af51864be0be18a0 (matches A02 revised36 product map, not diagnostic midpoint overlay).
- On this exact revised postimage, uniquely replace full line (including LF):
```diff
-    @Environment(\.accessibilityReduceMotion) private var reduced
+    @Environment(\.accessibilityReduceMotion) private var deviceReduced
+    @AppStorage("desk.quiet") private var quietDesk = false
+    private var reduced: Bool { deviceReduced || quietDesk }
```
Post SHA-256 **641180c11e0f02a98aa9971a50ac0821d4050947f679bd1790316bc99d25b60a**. Unique replacement and exact inverse verified in hosted scratch. SHA-256 independent JS implementation checked known abc vector. Keep all other bytes unchanged. Not applied to formal source, no build, no new workflow, commit, or user content. Existing diagnostic observer/midpoint/other compositions have exact prior pins; do not silently relabel or overwrite them, rebind explicitly if later selected.

The two existing calls `withAnimation(reduced ? nil : .easeOut(duration: 0.2))` and `withAnimation(reduced ? nil : .easeOut(duration: 0.3))` already read reduced, so no changes to animation durations in normal mode, admission, persistence, display window 380/2900ms, actual hint mount assignment, tap/long press, hit targets, AX hiding, or text. Both motion flags false keeps normal behavior; either true yields nil animation at the respective call in source if the value is read as such. No new hard motion cut or task restart policy; no promise of cancelling a started interpolation, synchronized toggles during sleeps, real SwiftUI live update, source-only flag durability, or optical visibility.

## Actual source-bound independent offline test
After reconstructing old and post exact source above, the following actual JS checks ran. Matrix ordered (OS, desk): false/false old/new true/true; false/true old/new false/true; true/false true/true; true/true true/true. Thus old 3/4, new 4/4, and 10 exact independent unchanged source anchors. Model is source predicate/output only; no Swift/SwiftUI/Apple system execution.
See `model.js`.

## Future native acceptance boundary
First-use hint has persistent one-time admission, so four true UI combinations must use independent genuine fresh installs/data domains, not reset/inject old flags to fake first use. Set app preference via actual allowed service desk before first reading; OS flag through actual user-visible system settings if available, read independent actual flag and app effective value. For each valid arm actual first paper and hint mount, untouched original-speed full first-show/hide interval; compare normal fade versus reduced no requested interpolation and inspect real visual behavior without inference from callback alone. Existing A02 first-use, midpoint kill, geometry/footer accessibility and other mode tests remain separate; don't relabel old compiled or diagnostic evidence. If native OS toggle route unsupported, report subset explicitly. No claim from this source model about in-flight changes, actual pixels, test execution, Mac availability, or physical Duo.

Reproduce with `python3 -B -O verify.py <repo>`; it runs the source-bound Node projection after exact reconstruction.
