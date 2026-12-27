# E05 ReadingWindow transitive host closure · dormant corrective adapter

The existing direct E05 scope37 and grouped39-B D01/E01/E04/E05
candidates build the entire actual ReadingWindow.swift in their pure E05
host. That file contains PageLanding.pickup returning and constructing
TurnPickup; its actual declaration and ReaderLayout dependency reside in
ReaderLayout.swift. The E05 original host list omits that file.
A separate actual E06 host encountered this missing-symbol pattern.
This is a concrete source dependency correction, not a product change,
not an actual E05 compiler-failure claim.

Exact ReaderLayout prepared SHA256:
66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06.
Exact ReadingWindow:
a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff.
ReaderLayout defines ReaderHinge, ReadingMode, ReaderLayout,
ComparisonPhase and TurnPickup, imports only Foundation and conditional
CoreGraphics and has no further external product type dependency.
ReadingRecord, LibraryTexts, KnowledgeMap and fixture remain the exact
previous inputs. The additional ReaderLayout is a previously compiled
application path in both candidate maps, not a new app file or stub.
F05's already reviewed pure host includes this exact support.

D01 grouped host uses the intentional Foundation-only extracted history,
visibleBooks and width snippets with original synthetic model fixture
types (single Swift file). E01 uses exact extracted VisibleReading with
Foundation/CGRect and its fixture. E04 uses the exact extracted
StudyMotionPolicy boolean function and fixture. None includes full
ReadingWindow or another missing product type, hence unchanged.
A09/E02 have a distinct related host correction outside this package.

This adapter supports exactly two independent scopes:
* e05 (37 paths, 36 App + 1 XCTest), exact product map
  1482f5f190b8ee04965bfc611b09965ffd7a5fc48b785101d897425096fe20f5,
  old source runner freeze50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33.
* group39-b (39 paths, 38 App + 1 XCTest), exact independent map
  8d5e82f8e8d502c9fc6a303e1135139400726e8dce8e87e08975e608794e48e2,
  old source runner freeze7db59178f6ee96f2ef3ad4aa970a75d671dcc18e.

The exact immutable old source package ancestry, trees and SHA,
previous source overlays, product maps, strict filelist and plist
audits remain unchanged. Both source reconstruction and exact prepared
disk bytes verify all five product host inputs including actual
ReaderLayout. Host binding checks the unchanged original list and
fixture SHA, verifies actual dependency declarations, uses the exact
original E05 synchronous host implementation with the one additional
ReaderLayout input and restores the old list even after failure. Prior
host flags, unique success marker, timeout and failure behavior remain
unchanged. The group continues exactly the four independent prior host
groups, then its strict app compiler; does not call another aggregate or
run the prior15. E05 standalone only runs one new host and strict app.
Original strict app runner is deliberately retained because app source
scope is unchanged.

New adapter marker on actual host invocation:
    E05_READING_WINDOW_EXACT_HOST_CLOSURE <ReaderLayout SHA>
Required new final marker after the original strict aggregate succeeds:
    E05_HOST_CLOSURE_STRICT_COMPILE_OK <scope> <ReaderLayout SHA>
A future distinct outer must verify both the original host/strict app
success markers and the one adapter host invocation/final marker.
Never dispatch either old incomplete-host workflow. Independent actual
Mac receipt is required; this is source-only.

Save this package to ci/e05-reading-window-closure-draft. From actual
clean detached candidate parent:
    python3 -I -B ci/e05-reading-window-closure-draft/run.py <scope> check --ref <ref>
    python3 -I -B ci/e05-reading-window-closure-draft/run.py <scope> prepare --ref <ref>
    # Eligible real Mac only with separately reviewed outer:
    python3 -I -B ci/e05-reading-window-closure-draft/run.py <scope> compile --ref <ref>

The isolated local regression suite exercises both genuine source maps
and the exact closure-corrected compiler command with a mocked compiler
phase, original fixture marker, skipped fixture after failed compile,
drift rejection before any compiler phase, unchanged original package
and retained strict source scope:
    umask 077
    python3 -B ci/e05-reading-window-closure-draft/test_run.py "$PWD" -q

No actual Swift compiler available locally, no Mac/UI/native workflow
activation or push, no formal product change and no private files.

Final isolated local verification: 2/2 PASS80.789s over both actual
detached source maps with exact original source check/prepare/reconstruction,
strict source-scope verification, actual corrected compiler command
mocked (exact prior four product paths plus ReaderLayout plus original
fixture), actual marker protocol, failed compile skips execution, tampered
ReadingWindow or ReaderLayout stops before compiler phase. No actual
Swift/Mac or UI result.
