# Held native paper fold-back rendering boundary and 08-inner / cover receipt

Scope: exact public source review only; no App patch, execution, recorder
activation, native geometry result, or new pure model. Product source
44ee5864d635d9780d5c02241456b872939c1fda. Existing native selectors and
prior A03 cadence gate remain authoritative, not superseded.

## Why direct composition is held

- All 72 top-level DuoReader Swift sources were inspected at this source commit.
  FoldingLeaves and WrappedJoint have no active consumer. ReturnBend in BookPaper
  has two references, both stationary margin geometry. WrappedSection is used
  only inside the unused WrappedJoint.
- ShelfView.focus (around L306-368) changes folding, then expands. Outer cover
  rotates as one plane (-90 degrees), then disappears. Preview-only SpreadReader
  has a real resting printed page and the stationary FoldedMargin driven by
  bindingFold. It does not have the moving flexible leaf. Inner first-open and
  real physical hinge handoff are different paths. HingeBookWindow directly
  derives the layout from live geometry/hinge; old layout may leave the
  display hierarchy at the OS handoff. No animation transaction establishes
  a continuing old render on a new physical display.
- FoldingLeaves contours start at x=w and extend left; blindly overlaying the
  right printed rectangle would put the joint on the wrong edge. At depth=0
  last=0, the current material expression draws stock not cover; printed()
  can draw ink on that sole would-be cover. At depth>0 last=min(3,ceil(depth*3))
  supplies only a bounded representative sheet count, not literal pages.
- WrappedJoint has hard frame34 / offset -33, whereas an outer full-width
  pane begins at x=0; existing enclosing .clipped/.mask can hide the leading
  edge entirely. BookPaper already draws FoldedMargin, so layering a second
  return section risks double seams or obscuring the current right text.
- LeafReveal.StudyStage receives depth but does not use it: the previous
  printed leaf fades and the independent card appears. Do not conflate
  this separate atlas interaction with physical hinge fold-back.

Do not enable either unused renderer or alter clipping until a real inner
and cover display handoff is measured. A future smallest composition should
use the existing stock paper and cover colors, one exclusive binding overlay
owner, a real source-side coordinate mapping (not x=w guessed on right pane),
exact cover-only state with no ink and thin board, representative text layers
only from landed reading progress, and zero overlay after completion.
Protect underlying current right-page text and blank left side, avoid a
second active AX element or any replacement of native hinge/reader selection,
haptic/page-landing continuation, and preserve reduced motion. If actual
display continuity or clipping cannot be guaranteed, retain HOLD rather than
simulate a posture or hide the only visible ink. No guessed source patch is
included.

## Existing actual target and missing receipt

Use the exact existing native selector
DuoReaderUITests/ShelfAtlasTests/testShelfFoldPage2
compiled with SHELF76 and HAS_XCUI_HINGE on iPhone Duo 27.3, Xcode 27.3
build 27C47, exact iOS runtime, owned UUID, native hinge .pi to 0. Source
test uses real Files-free stock book, stable inner and exact page2 text,
then starts 08-inner, marks inner, calls hinge.angle=0, verifies stable
cover page2 and ends. It does not prove a paper leaf rolls or the transition
was continuous. No fabricated poses/window resizing/lab flags.

ci/record_shelf76.py prepare_pair uses LCD/LCD-1 IDs present in initial
enumeration, different from each other; simctl captures only LCD-1. The
08-cover attachment is exported afterward from xcresult based on one matching
case movie and nonempty size. ci/record_duo.keep_recordings requests retained
screenRecording attachment but supplies no physical display proof; generic
attachment creation time is not a begin/end time. The comment describing
one simultaneous simctl recorder per device is not current runtime capability
evidence. Existing paired output names alone are insufficient.

Next admitted Mac, before any product test: verify exact canonical own
Xcode/SDK/runtime and actual native device, obtain bounded read-only
simctl io help/enumerate on owned device, confirm supported display recording
and whether a real independently bound two-track capture is possible. Do not
guess display numbers, run two simctl recorders blindly, or treat XCResult
attachment as cover by name. Record both actual LCD identities and
mapping before/after actual fold with unchanged UUID/test and exact native
timestamps. If tool/attachment metadata cannot bind both movies to the
physical panel and same real action, leave motion/display-handoff HOLD;
individual clips can still support clearly scoped endpoint observations.

For the targeted original-speed uncut 08-inner/08-cover, seal SHA256s and
decode full timelines with monotonic PTS. Both tracks must cover the measured
native action bracket and enough stable frames before/after; compare actual
common-time alignment from recorded host/clock evidence, not creation
timestamps or assumed PTS zero. Apply existing A03 cadence gate within the
claimed action window; no tolerance relaxation, no stitched or interpolated
footage. Full optical review: inner stable both pages; as fold occurs actual
curved material turns toward back before settled full right page, cover-only
thin board and text-page layer color/progress distinction, no detached
double seam, mirrored/duplicated ink, blank flash, jumping viewport or
wrong sentence. If OS display switching creates missing bracket frames,
mark motion unverified; don't require impossible pixels while physical
screen is inactive, report which panel interval is actually visible.

Existing cover-only testShelfNaturalOpen 02-book and progression
testShelfPaperStack 03-turn76 remain separate cases; matching book/viewport,
anchor and paper tone across these clips establishes thickness trend only
with independent optical review. Existing testShelfPaperLandings gives
rollback/forward/backward landing separate from fold-state transition.
No new XCTest case or recorder re-run until a genuinely supported same-job
physical panel mapping exists. No evidence of motion from this review.
