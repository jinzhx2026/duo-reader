# B08 actual ordinary-phone landing feedback request intent (dormant)

The frozen B08 paper-haptic candidate (ci/paper-haptic-draft, c63cbc9)
already passed real Mac host Swift helper and strict app compile. Historical
#183/#131 accepted actual turn/cancel/return targets and paper rendering
on earlier versions. Do not rerun those as new vibration acceptance. They
did not establish the candidate's release-speed and frozen-grip bridge to
its actual PageImpact/sensoryFeedback callback; simulator cannot establish
physical vibration, pressure, actual sensor or tactile strength.

This is a separate diagnostic-only simulator observer on exactly that
candidate SpreadReader.swift. Existing release velocity/grip, target,
Hermite animation, page commit, sequence update and actual requested impact
intensity preserved. The original feedbackIntensity result is computed once,
logged and returned unchanged. Observe actual boundary rejection, real
landing UUID/release, actual task settle before/after page and impact, and
actual dynamic sensoryFeedback callback optional intensity. Under simulator
plus explicit b08ImpactAudit only, append small JSONL to app temp directory.
No debug button, manually injected gesture velocity, mutation of defaults,
synthetic reducer call, new haptic API or feedback trigger. Observer does
not change production branch or reuse prior accepted raw evidence.

One ordinary iPhone native UI case starts from normal hall, navigates real
library settings and verifies quiet off, opens actual sample paper via
volume-0 (existing demonstrated UI). Real reverse boundary page1, short
cancel, slow corner forward, same direction slow and fast center forward,
slow/fast center backward, resets to page1; stable actual page ID and
reader-control anchor before/after each. Return to hall, turn quiet on
with actual desk-quiet button/AX value, reopen same paper, accepted turn
still lands silently, then restore quiet off through normal settings.
No direct launch-to-reader shortcut, fake state or pressure. Requested
slow/fast input is not accepted as proof of measured speed. Host replay
requires measured actual grip, directed speed, strictly contrasting
same-direction committed request and actual feedback callback exactly
matching it. Missing contrast, callback, release, commit, wrong page,
unexpected boundary/cancel/quiet feedback or outside-stage event fails
closed, not a claim of physical effect.

Scope: actual simulator feedback request intent only. No actual Mac or
UI yet; system Reduce Motion hardware/OS setting, physical vibration and
interrupted re-grab race remain unverified. Do not manufacture them by
injecting a setting/state or infer from sample timing. Existing -stillLab
is a simulation fixture, not actual OS accessibility verification.
Screenshots are private adjuncts only. Native runner must subsequently use
exact actual iPhone 17 27.3/24C64, one case, original raw strict encoded/
decoded receipt and span gate, actual XCResult/case/source/cleanup,
bounded read-only exact device/application temp b08-impact.jsonl
from fresh fixture (not arbitrary user container), private encrypted
receipt with actual UI markers and full original recording. No workflow,
activation, native or raw public evidence in this draft.

Exact source preparation: original frozen two-path B08 patch, then
single-path passive observer, then one new XCTest fixture (3 paths).
Reverse observer must return exact candidate postimage. Formal product tree
unchanged. User acceptance paths real, detailed future native runner pending.

    python3 -I -B ci/b08-native-ui-draft/prepare.py --repo . --ref <FULL_SHA> --case DuoReaderUITests/B08LandingImpactUITests/testPhonePaperLandingRequestIntentAndQuiet
    python3 -B ci/b08-native-ui-draft/test_native.py <complete_repo> <FULL_SHA> -v

Synthetic no-Mac test metadata is not native request evidence. No new
Swift compile or haptic hardware test.
