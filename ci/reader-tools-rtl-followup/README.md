# A03 RTL physical comparison pane follow-up — dormant

Exact order: formal `1cede001a6f0767e31b81f4980e47b206ff31c60`, then existing
`reader-tools.patch` from the reviewed A03 draft, then `rtl-comparison.patch`.
No branch, workflow, native execution or existing candidate modification.

Concrete pre-existing asymmetric RTL mismatch: comparison textSecond=false
selects physical left 410pt leaf for W700, active fold x400–420, but logical
`.leading` aligns it on the right x290–700 in RTL. Even the first A03 local
region correction can yield seven-command toolbar x336–676 crossing the
actual fold. In this follow-up, map physical second to logical trailing as
`second != rightToLeft`. Text chrome and StudyStage reader/partner/printed
placement use the same mapping; logical hinge-side chrome insets follow it.
Comparison note editor and companion padding use the same physical partner.
For that case new text frame x0–410 and toolbar x24–364 stay left of fold;
physical second frame x410–700 and toolbar x466.5–665.5 stay right. LTR and
stacked branches preserve prior behavior. Original ink/pagination inputs,
leaf sizes, reader state, turn gestures, animation timing/geometry and tool
commands remain untouched; this does not resolve all pre-existing RTL ink,
turn direction or animation behavior. Actual SwiftUI offset semantics,
physical AX bounds/hittability and fold rendering still need native RTL
comparison acceptance; no native success claimed.

Exact pre/post SHA256 following first A03 patch:
- ReaderLayout `89f92080cac6396585e3c9f4292d9e94c3c3342e2574e10f4a270f15bf7ae3d0` -> `833e5c771e77a8924e14a6cca8bf157911d4cbecee4c0fb9b0212a460acafc06`
- ReaderScreen `0620e8cd4a846b35698be05507f941b84c80530253ba5ff27aac8395fc2a08ef` -> `c2862ccf2417c1011a910e001abb9a146b69184cbca50119c70524da2ebf8832`
- LeafReveal `69be931aa4436df4c59a3a31d5a7fa7e375c0253d4f09f5185bda9acd58e9df8` -> `948860d9f7c396f939a62922d15288ca45f869d22b05f796177e919996be7993`
Patch SHA `32f5226111704778bf560d9cf0595981628c86669c767da804f9075f8f30d98b`.

Independent D10 ordered import follow-up check: formal frozen 32783c,
apply D10 archive transaction, D10 archive follow-up, A03 reader-tools,
then `d10-ordered-import-followup.patch`: actual clean apply with whitespace
error checking passed, PersonalShelf SHA before `c81efd649bb8ae072b12d3f416740c247e23067eee3e7e5ebf5d6e42d9f79f29`, after `2a6d294be5cc2d2891e2a5e7e59faa8f854ce02dd8133d80a5ea4e02767c3b02`. No PersonalShelf modification in this RTL follow-up.

Offline three source-bound tests passed, including exact real ordered patch
application, old-red/new-green asymmetric fold, LTR unchanged and multiple
RTL widths/insets/both panes. Existing A03 five tests passed independently.
`swiftc DuoReader/ReaderLayout.swift RTLComparisonChecks.swift -o /tmp/rtl-check && /tmp/rtl-check`
from a clean applied clone is the pure Swift check; local compiler unavailable,
so neither Swift compilation nor actual UIKit/SwiftUI geometry verified.
