# Held native device orientation / turn-over contract

This is separate from hinge fold-back and 90-degree half-fold. Apple iPhone
Duo care instructions dated Dec 22, 2026 state that normal motion ends at
flat opening and prohibit opening beyond. Literal 180+ / back-to-back
reverse folding is unsupported hardware, not a missing software test.
Do not request beyond .pi, inject poses or ask anyone to force the hinge.

Official XCUIDevice.orientation is a public get/set UIDeviceOrientation
property. It simulates physical orientation, not an app UI rotation.
UIKit faceUp and faceDown describe a screen facing upward/downward while
the device lies parallel to the ground; portraitUpsideDown describes an
upright device with front camera at the bottom. These are distinct.
The SDK's existence does not establish a particular iPhone Duo runtime
honors every case or establishes which physical panel is down in half-fold.
XCUIHinge.angle is separate public radians getter/setter; changing angle
can switch screens, and angle cannot determine UI layout by itself.
No UIKit KVC, trait override, simulator fixture flag, orientation launch
argument or private device manipulation is permitted.

Current formal source:
- project.yml UISupportedInterfaceOrientations lists portrait and both
  landscape orientations at target and Info.plist configuration. It omits
  portraitUpsideDown. This is current intentional effective restriction
  for the present product source; a system getter matching upsideDown
  cannot prove upside-down reader UI. Do not widen the declaration here.
- ReaderHinge only clamps continuous angle for lighting, within 0…180;
  live OS status, divider and window ownership choose layout.
  BookViewport.offersListening explicitly cannot infer table contact.
- Existing formal ShelfAtlasTests.testShelfFoldPage2 and HalfFoldPage2
  use real native hinge; existing standard phone orientation comparison
  uses portrait, landscapeLeft/right only. AisleTests also uses native
  orientation for landscape/portrait. Inspection of all sixteen current
  XCTest Swift sources found no existing explicit faceUp, faceDown or
  portraitUpsideDown case. No native device-turn-over evidence is known.

## Smallest separate native orientation contract (held)

Use a fresh admitted real iPhone Duo 27.3 with Xcode27.3/27C47 and
SHELF76/HAS_XCUI_HINGE; actual owned UUID and correct active LCD mapping.
Use the same native formal entry and page2 in 雾港来信 as ShelfAtlasTests.
Establish actual closed angle0, portrait, native source=api,status=closed,
deg=0, one displayed page and known heading 回信地址 and matching original
first-body text. Preserve current book and original anchor, no reset/relaunch
to fake restoration. Require actual stable viewport and same App process.

Separate actions: native XCUIDevice.shared.orientation=.faceUp,
then .faceDown, then return .portrait (never change hinge angle to simulate
turn-over). One bounded readback gate per action, e.g. at most 20 seconds,
two consecutive equal system getter values with hinge still0. Read
XCUIScreen.screens.count and current main object info only as auxiliary
system active-screen evidence. Do not capture screenshots or assume object
index equals panel ID. Pair with actual host simctl io enumerate on same
owned device and targeted original video for each mapped physical active
LCD event and return. Public screenshots API is not a substitute for video.
No broad recorder duplication.

If orientation value is unsupported, getter never settles, current device
was not admitted, display becomes unmapped/blank/inactive, or returned
reader source cannot be verified, preserve actual partial evidence and
mark that physical phase HOLD. Inactive screen may be correct OS behavior:
record it as such, not content failure or proof of a paper state. Do not
force App activation or inject a layout. After actual return to portrait,
require same app process/foreground, real closed source and preserved exact
page2 body and visible heading, no manual scroll or reset. Hinge0 with
faceDown system receipt is a valid simulator orientation event only if
actual native setter/getter and panel mapping are established; not physical
hardware contact, contact force, or optical motion not actually recorded.

Upside-down upright is another separate test. The current App does not
declare portraitUpsideDown; it can only be evaluated for safe state
preservation when the system supports that orientation and then returns to
portrait. User-facing actual rotated layout would require an independently
reviewed product orientation policy change and native controls/geometry
checks on both Duo and ordinary iPhone. No such change here.

Half-fold turn-over is separate again: first pass the existing real
testShelfHalfFoldPage2 on the same allowed angle .pi/2, then only use public
system orientation action and require same native angle/status before/after.
Even if getter reports faceUp/down, it cannot tell which half of the
foldable is facing a surface or whether either makes contact. Without
independent active physical LCD and real supported runtime posture evidence,
keep that specific face/contact acceptance HOLD. Do not convert this into
a literal reverse-fold test or use App layout feedback alone.

No new XCTest implementation, App edits, execution or native PASS in this
review. Current smallest action is actual bounded host/selector admission;
new donor should be written only when physical screen/recorder capability is
admitted and exact endpoint receipt can be trusted, not a synthetic model.

Official sources:
- https://support.apple.com/en-us/149898
- https://developer.apple.com/documentation/xcuiautomation/xcuidevice/orientation.md
- https://developer.apple.com/documentation/uikit/uideviceorientation/faceup.md
- https://developer.apple.com/documentation/uikit/uideviceorientation/facedown.md
- https://developer.apple.com/documentation/uikit/uideviceorientation/portraitupsidedown.md
- https://developer.apple.com/documentation/xcuiautomation/xcuihinge/angle.md
- https://developer.apple.com/documentation/xcuiautomation/xcuiscreen.md
