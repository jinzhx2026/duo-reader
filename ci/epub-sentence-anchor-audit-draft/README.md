# EPUB sentence anchor information-boundary audit (not native)

Exact official bcbacf815816ba1cbf5b8e1776d2118e19243794, tree
9d001174cffa91e13d0d72a0567b8d85f7aa72c2. Formal VolumeText still
has only paragraph-level state: one Text per source paragraph, Int row
ID, requestedParagraph/position Int, persisted .paragraph Int.
Its visible anchor accepts one clipped em, not a visible sentence.
The separate exact EPUB restore candidate likewise uses Int target and
scrollTo(target, anchor: .top). The separate A06 ordered appearance
candidate captures settingsAnchor: Int, sets requestedParagraph and
position back to that same Int, and clears settingsAnchor. It adds real
font controls but does not carry an exact source sentence/range through
the explicit reflow handshake. Those candidates are not formally merged.

The test uses the unchanged exact EPUB Files donor generator and original
ZIP bytes (same c8e00691... digest), confirms all 16 paragraphs from its
XHTML in actual spine order, and distinguishes two UTF-16 source ranges
within exact paragraph #8. Both ranges project to the same paragraph ID.
This proves the source-state representation cannot distinguish those two
sentence identities, not that the real renderer jumped to either after
changing font. SwiftUI may retain a pixel offset or display both
sentences at once; neither behavior is established by the source audit.

No product patch is safe from this evidence alone. A semantic-range
renderer would require an independently measured line/character mapping,
an explicit source identity (digest, paragraph, exact offset/range), and
a shared migration/restore contract, not a guessed pixel-to-character
conversion or splitting the existing indexed paragraphs. Do not alter
the old EPUB8 first-readable reopen gate or existing DOCX/notes/index
identities. Also do not claim A06 existing TXT first-paragraph font test
establishes EPUB same-sentence reflow.

Next legitimate isolated ordinary-phone case: actual real Files import
of a separately named original synthetic EPUB long enough for two
distinguishable first-readable sentences within one paragraph, verified
source bytes and parser row; actually scroll to the later readable
sentence; preserve the original uncut clip from before normal settings
entry through actual font change, dismiss and settled no-scroll return.
Require actual setting values and exact source/paragraph, then independent
visual proof of the same complete sentence before/after; a passive measured
line/range observation may corroborate only if bound to real renderer
geometry. If the same paragraph is all AX can establish, report that
narrow result, not same-sentence pass. Physical Duo folding and DOCX
remain separate. No fake UI, new recorder, or native activation.

Offline source audit:
    python3 -B ci/epub-sentence-anchor-audit-draft/test_scope.py "$PWD" -q
2/2 passed against exact frozen commit (0.059s). No SwiftUI, parser/actual
iOS reflow or optical test ran; source information-boundary only.
