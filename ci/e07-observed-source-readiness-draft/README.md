# Dormant E07 observed source-readiness boundary

The prior exact E07 observed-readiness candidate already handles default-off
consent, new explicit UUID, revoke/reauthorize, stale request matching and
model readiness loss. Do not repeat those native or offline claims.

The card request context projects availability as
`blocked == nil && sourceCurrent`, where sourceCurrent derives from
`!sourceUnavailable && evidence.valid && evidence == liveEvidence()`.
Its observer watches only `blocked == nil`. If a source-only readiness loss
is actually observed while the card/request identity, consent and pair stay
unchanged, and subsequently observed restored, old presentation can become
visible again or an old pending request can complete. This is a state-model
counterexample, not a reported source leak or actual SwiftUI event.

This one-line dormant follow-up observes the same combined readiness as the
request context. It retains existing captured-ticket check, only clears the
matching request on false and does not treat recovery as fresh consent or a
request. Explicit source failure and card identity recreation remain unchanged.
No consent or source-grant behavior, model call, data or other source changes;
not a continuous monitor, and unobserved transients are outside the claim.

```sh
python3 -B -O ci/e07-observed-source-readiness-draft/verify.py /path/to/public-repo
node ci/e07-observed-source-readiness-draft/model.js
```
The verifier extracts only exact public AtlasCard and helper from pinned formal
source plus consent, character-boundary, prompt and observed-readiness patches
in scratch, confirms both prior byte images, applies and reverses the single
line, and verifies helper bytes unchanged. Actual synthetic JS old 6/8 and
new 8/8; actual SwiftUI callback order, identity reuse and native behavior are
unverified. Further actual UI source-only observation must prove the transition
is delivered before claiming loss is handled. No model execution, downloads,
API, real user content, App, signing or cloud run.
