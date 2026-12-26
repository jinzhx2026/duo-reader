# A02 first paper-tool hint lifecycle (dormant, actual UI candidate)

Distinct unresolved ROADMAP A02: prior actual #320, #328 and #330 tested
long press, dismissal or listening entry; first one-time prompt lifecycle
was not independently verified. Current formal PaperMargin uses shared
reader.marginHint.v1, 380ms delay and 2900ms hide, with an AX-hidden and
non-hittable overlay. The user-visible hint, accessibility hidden status,
timing, original default mutation, normal button/gesture behavior and
existing geometry stay unchanged. No new functional issue is asserted.

One separate simulator-only passive observer logs actual PaperMargin mount,
task start/explicit already-introduced return, actual existing hint view
appearance/disappearance, actual first completion and footer reveal.
Observer logs actual native ProcessInfo PID, state and epoch only under the
explicit a02FirstHintAudit argument, no new button, writing of defaults,
manual hint state, exposed hidden AX or extra animation. Exact reverse
returns formal PaperTools bytes; only one diagnostic path plus one XCTest
path (2 total). The existing A03 combined PaperTools geometry candidate
is not applied or rerun. If integrated geometry changes, its visible hint
must also be assessed separately.

One ordinary phone case starts through real enter-library and real
volume-0 reader, not the direct-reader fixture or artificial defaults.
Watch actual page1/anchor and hidden tools stable for full hint interval.
Capture actual first view transition and timed screenshots while AX stays
hidden; real footer opens tools and real return to hall. Warm re-open
same sample, actual first-hint task must explicitly return as introduced.
Actual terminate, XCTest notRunning, relaunch, normal hall and same paper.
Reopen actual passive PID distinct from first/warm, same introduced state,
no reappearance. Footer interaction is context for reopening, not
repeated acceptance of earlier toolbar geometry. Real gestures remain
unchanged. No synthetic cold PID or pretend visible hint.

Host replay requires one actual first mount/task, actual shown/disappeared
overlay and completed first state, plausible source delay/span, exact
normal footer, actual warm/cold mount and skip witness, same/different
actual ProcessInfo PID and actual XCTest terminate/relaunch markers,
and rejects any repeat anywhere. This is passive lifecycle evidence only.
Absence of a log alone is never accepted. The future exact native runner
must independently observe same first/warm live process, actual no reader
process after termination, distinct cold live PID on the same fresh
native app/container using bounded read-only host process checks and
actual ACK barriers. Collect exact native original capture from before
first open through entire hint window and from both later reopen windows,
with full strict encoded/decoded original samples and plausible span,
exact case/device/toolchain/source/cleanup and one private encrypted
receipt. Human/private optical review of original recordings is REQUIRED
to establish the first hint was actually visible and both later windows
visibly free of its recurrence. Passive events and sparse screenshots do
not certify visual discovery. No display beyond actual ordinary phone,
other reading modes, physical sensor/hinge or true hardware claim.

Source preparation against exact formal tree 1cede001 and actual current
anchor c4457d00caa737abf75395a2509873b5dafec55c:
    python3 -I -B ci/a02-first-hint-draft/prepare.py --repo . --ref <FULL_SHA> --case DuoReaderUITests/A02FirstHintUITests/testPhoneFirstHintNoWarmOrColdRecurrence
    python3 -B ci/a02-first-hint-draft/test_native.py <complete_repo> <FULL_SHA> -v

Actual isolated source preparation/reverse and synthetic lifecycle
metadata negatives only. No native workflow, Mac, real observer read,
Swift or actual optical evidence in this draft. No remote changes.
