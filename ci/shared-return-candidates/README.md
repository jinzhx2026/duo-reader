# Shared shelf return: independent candidates, not integrated

## Findings

EPUB and dual PDF failures involve the same visible management control after
the physical reader's closing sequence. Successful DOCX / first PDF close
show it is intermittent and format-independent; PDF hides its reader AX
during closing already, so adding that to VolumeText alone cannot explain
the shared failure. No evidence establishes a broken physical tap or an
incorrect activation point framework algorithm.

Current source:
* ContentView keeps LibraryView/NavigationStack mounted but dynamically
  hides accessibility and disables hit testing on the whole navigation host.
  Independently, LibraryView.gallery toggles both again on its own entire
  ZStack. The management Button also gets a fresh identity by
  `.id(controlsReady)` during return. The previously rejected structural
  console candidate did not move either ancestor gate.
* ClosingJacket is a full-window visual GeometryReader, including when
  blended to opacity zero. It is AX-hidden, but never explicitly excludes
  hit testing. ContentView gates the Library and each live reader branch
  during closing, so the decorative jacket does not need to participate.
* The original transit finish is already in a disabled-animation
  transaction. Do not add sleep or timeouts. A separate jacket completion
  transaction candidate is unnecessary before observing actual evidence.

## Two independent options

1. `closing-jacket.patch` (single file): add `.allowsHitTesting(false)`
   to the purely visual jacket. Preserve existing appearance and every
   animation completion; no behavior change to reading or controls.
   Test alone only if evidence suggests overlay occlusion / retained
   geometry. It does not claim to fix AX identity.
2. `leaf-gate.patch` (LibraryView.swift and ShelfView.swift): remove both
   dynamic host-level gates. Pass explicit opening/closing state from
   ContentView into LibraryView. Compute one combined readiness predicate,
   equivalent to the previous two gates across all 256 boolean states.
   Apply it to scene and console, and use it for native toolbar visibility
   and existence. Keep the 44-point management Button and action, use
   stable identity, add action guard for stale AX invocation. The scene
   visual and console opacity logic are unchanged. The decorative color
   and gradient never receive pointer/AX. No movement or size adjustment,
   no coordinate tap and no new timing.

Use exactly one candidate per first differential native run. Apply only
to disposable baseline with exact pins, after reviewed combined-source
verification and ordinary preparation. The AX observer preimages are
intentionally different: do not stack the existing observer onto the
leaf-gate patch without a separately reviewed rebase. No change to any
canonical XCTest or evidence validation. Never integrate before actual
native PDF/EPUB passes and other controls regressions.

## Visibility and navigation safety

The library's NavigationStack has no path-based navigation destinations
or NavigationLinks; its actual controls live in only the scene, console
or conditional toolbar. Source tests verify these three scopes exactly.
During splash the console remains absent. During flight / opening /
reading / closing the predicate is false, scene and console are hit-
disabled and AX-hidden, and native toolbar is absent. Reader close guards
and reader hit-testing are unchanged. The visual preview remains drawn
at the original time but inaccessible. Once returned all inputs become
eligible only when the original combined gates would have allowed them.

Inventory, document picker, hall-levels, bookstore, service-desk and
Atlas presentations keep exactly the original sheet/fullScreenCover
bindings and dismissal callbacks. Their entry actions still belong to
gated console/toolbar controls. Existing flows: sheet dismissal precedes
personal book fly; picker round-trip re-presents inventory while idle;
levels' locate action visits a section rather than opening a reader;
Atlas opens a book only from its onDismiss callback. No new transition
or presentation path. The model cannot establish SwiftUI's native AX
tree or impossible/stale modal presentation timing, so confirm on Mac:
- Existing EntranceTests: before threshold dismiss, no query/management
  or native toolbar AX controls; then real shelf normal tap.
- Separate visibility pass during stable opened PDF and EPUB, and when
  cover/flight known active: management, query, volume, library-settings,
  library-search, library-categories, library-atlas, library-store,
  archive-rotation must not be exposed to VoiceOver/XCUI; no inventory
  or hall/desk/Atlas sheet appears unexpectedly. Reader controls remain
  interactive before actual normal close. Avoid extra polling of these
  checks inside canonical native acceptance where it could perturb timing.
- After close, actual XCUI normal management button hit-testing and tap,
  no coordinate substitute; reopen and check exact EPUB paragraph, dual
  PDF independent state, and original HEVC decode.
- Repeat actual TXT/DOCX, cancellation, four-hall, star map and native
  bar/geometry tests before product integration.

Apple documents that allowsHitTesting controls participation in hit tests:
https://developer.apple.com/documentation/swiftui/view/allowshittesting(_:)
and accessibilityHidden hides accessibility features:
https://developer.apple.com/documentation/swiftui/view/accessibilityhidden(_:)
Explicit accessibilityActivationPoint is also documented but its CGPoint
overload coordinate semantics are unsuitable to assume without SDK/native
verification. Do not set hard-coded coordinates or an unverified UnitPoint
overload; only consider a correct native activation-point candidate if
valid on-screen geometry and both gates are confirmed.

## Offline tests

From repository root:
    python3 -B ci/shared-return-candidates/test_candidates.py -v

Five pass: exact before/after and rejection on drift, 256 combinations
of readiness including native toolbar flags, exact navigation/modals/
scope source check, unchanged gesture/reader/return animation source,
and disjoint patch applicability. No Apple SDK compilation or native
execution was performed.
