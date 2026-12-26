# B08 paper landing feedback candidate (isolated product patch)

Source-read against formal product at 57f582902fd2cf013a4f8a1d56a5b3ccb7a03a2b.
Roadmap B08 requires corner light, center firmer, release faster stronger,
cancel silent, reduced motion and quiet desk silent, no pressure data.
Current geometry/turn target/printing already has separate acceptance;
do not alter its previously accepted curve, page progression or appearance.

Concrete defect: old intensity computed velocity from animation
initialSlope, which is clamped at 3 to avoid overshoot. At equal directed
speed=5, from=.42 gives normalized flick 1, from=.99 gives ~.0625 and
from=1 gives zero, despite actual same finger velocity. Thus animation
remaining distance incorrectly controls haptic. The old release uses
mutable grabYNorm sampled at last onChanged, not actual onEnded grip;
callback could miss a final cross-axis movement, and separate feedback
value/trigger lack explicit single-event binding. Simulator -stillLab
forces ReaderScreen reduced but not the former SpreadReader feedback.

Exact patch touches only DuoReader/ReadingWindow.swift and
DuoReader/SpreadReader.swift. Keep animation target/distance/timing/Hermite
and gesture acceptance unchanged; independently store directed actual
release velocity in completed turn, frozen damped onEnded grip, normalized
finite values. Same coefficients (.24 corner, .15 center contribution,
.14 velocity contribution, saturated at 4 normalized turns/sec): at slow
center .39/corner .24, fast center .53/corner .38, independent of remaining
distance at the same speed. Retreating release contributes no speed,
cancellation and unavailable edge never increment feedback. UUID identity
guards interrupted/re-grab tasks even if wall-clock timestamps coincide.
Atomic PageImpact sequence and strength feed SwiftUI's dynamic
sensoryFeedback(trigger:_:) closure. Check reduced-motion/quiet at commit
and actual feedback evaluation; identical successive strengths still have
distinct sequence. No extra gesture/tap or rendering hook. Device reduced/
quiet suppress feedback; simulator -stillLab matches surrounding reader.
Does not alter visual drag behavior or claim physical haptic intensity.

Official Apple dynamic feedback API:
https://developer.apple.com/documentation/swiftui/view/sensoryfeedback%28trigger%3A_%3A%29-7r5v7
(the callback receives old/new trigger and may return nil).

Offline verification from exact repo root:
    python3 -B ci/paper-haptic-draft/test_haptic.py -v
    git apply --check ci/paper-haptic-draft/b08-paper-impact.patch

Five tests passed on isolated Git blobs/patch, exact two path/postimages,
synthetic velocity/center/corner/direction/extreme finite+NaN cases,
repeat/cancel/reduced/quiet, unchanged acceptance/turn math and actual
release/trigger/UUID source bindings. Python model tests numerical contract,
not Swift execution. Local Linux has no Swift compiler. For real Swift
pure helper verification on disposable copied product with only this patch:
    git apply ci/paper-haptic-draft/b08-paper-impact.patch
    swiftc DuoReader/ReaderLayout.swift DuoReader/ReadingWindow.swift ci/paper-haptic-draft/PaperHapticChecks.swift -o /tmp/paper-haptic-check
    /tmp/paper-haptic-check
    bash ci/test_reader.sh
Pure Swift fixture covers both directions, single/spread, fully seated and
partial releases, near-end velocity saturation, cancel/boundary, invalid
inputs, repeated trigger, quiet/reduced, release grip/pickup and geometry
endpoints. Compile/app UI/actual haptic verification pending on appropriate
Xcode, no claim of pass for those. Physical matrix on haptic-capable device:
upper/center/lower × slow/fast × forward/reverse, withdrawal/boundary,
re-grab before snap, quiet setting on, reduced motion on; compare tactile
strength only using actual hardware. Simulator/log proves intent, cannot
establish tactile strength. No audio or copyrighted content.

No shared source, branch, push, CI or native execution was performed.
