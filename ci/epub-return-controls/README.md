# Return controls candidate (disposable native checkout only)

HEVC run 51890596795 reproduced an invalid accessibility activation point on
the visibly restored personal-shelf button after the owned reader closed.
The actual EPUB import and 16-paragraph traversal completed, persisted
anchor was nonzero, but reopen was not attempted. Native XCTest failed;
device shutdown also timed out. No assertion substitutes a coordinate tap.
Both original HEVC recordings decoded with strictly increasing PTS,
but this aborted case does not establish a complete acceptance.

The current view switches identity only on the personal-shelf Button
when controlsReady flips, while both preview and live console occupy the
same structural branch. Candidate `controls.patch` isolates that switch at
the console level: live console only if controlsReady; visual preview
separately inaccessible and non-interactive. It retains original preview
visibility, layout/controls and return clock, removing the inner Button
identity swap. The AX explanation is a hypothesis, not a proven root cause.

`ci/epub-d09/run.sh --return-controls` applies the exact pinned EPUB restore
candidate and this independent LibraryView patch in a fresh checkout;
existing exact test and actual user selection, normal taps, observed
nonzero anchor and strict original HEVC decode checks remain. Do not
integrate either patch until the single native test and originals meet the
acceptance contract. Follow with the real TXT/DOCX/cancel/PDF tests.

## Independent diagnostic after failed structural refresh (51894122248)

The exact candidate above repeated the same invalid activation-point error.
Both HEVC originals were monotonic and decoded, but this was not a complete
test because neither reopen nor observed restoration happened. Reject this
candidate for integration. Do not repeat identical conditions or replace the
failed normal tap with coordinates.

Apple's [isHittable](https://developer.apple.com/documentation/xcuiautomation/xcuielement/ishittable)
describes system computation of an interactive point; existence alone does
not establish it. [Frame](https://developer.apple.com/documentation/xcuiautomation/xcuielementattributes/frame)
is in screen coordinates. [Debug description](https://developer.apple.com/documentation/xcuiautomation/xcuielement/debugdescription)
is only diagnostic, not a stable acceptance API.
[Accessibility activation point](https://developer.apple.com/documentation/swiftui/view/accessibilityactivationpoint(_:isenabled:))
defaults to descendant geometry or the frame center.

Next diagnostic on exact baseline plus the separate EPUB position candidate,
without this rejected console patch:
- Retain all original actual selection, normal tap, original text and resume
  assertions. Immediately after closing record target count, screen and
  target frame, neighboring live controls' frames, and bounded debug
  description before the original isHittable query. No coordinate fallback.
- Use the existing private `-shelfAudit` app argument to preserve
  `returning`, `returned` and `controls-enabled` milestones, plus passive
  measured management-button bounds at the transition. Collect before
  device cleanup even when the test fails. Compare with presentation frames;
  capture may perturb scheduling, so separate observed timing from proof.
- If valid on-screen frame but invalid activation point, verify the SDK
  supports an explicit correctly centered accessibility activation point,
  then test that isolated candidate on actual controls. If frame is wrong,
  instead trace layout and occlusion. No hard-coded coordinate hits.
- Keep source/observed results independent; actual finger hit and VoiceOver
  cannot be declared solely from XCTest metadata.
