# Return AX observer (disposable simulator checkout only)

This diagnostic is a separate path, not a product fix or an acceptance
shortcut. The existing structural controls patch was rejected by native
run 51894122248. Retain the exact EPUB position candidate with original
HEVC capture and normal XCTest hit testing. Never auto-apply the controls
patch, substitute coordinates, weaken claims, or expose raw evidence.

## Wiring

Add an explicit `--return-ax` case to ci/epub-d09/run.sh selecting
`prepare=prepare-resume; suffix="-resume"; capture=hevc; observe=return-ax`,
with `observe=none` as the default. Immediately after existing preparation
and HEVC capture preparation, run:

    python3 -I -B ci/epub-return-controls/observe.py prepare

Only for that case, after the existing `record` call and before `collect`
or simulator cleanup, attempt:

    python3 -I -B ci/epub-return-controls/observe.py collect || rc=1

Both commands must run in the same disposable checkout as the existing
EPUB suite, from the repository root. No raw diagnostic output should be
published. The runner already redirects to run.log; keep it within the
existing protected evidence package. Do not remove any original evidence,
cleanup, capture decode or assertion.

Offline check, from repository root:

    python3 -B ci/epub-return-controls/test_observe.py -v

The test prepares an isolated temporary copy, verifies all three exact
transformed hashes, rejects any preimage drift, and confirms the original
actual isHittable, tap and no-scroll paragraph(15) assertions remain.

## Interpretation

Dedicated -d09-return-ax flag avoids the -shelfAudit scene subscription.
App milestone records are bounded (80 rows, 64 KiB); checks reject process,
clock, record or stage drift. The observer records outer shelf gate states,
inner console gate states and measured personal-shelf Button geometry,
as well as the actual owned-close callback, jacket-seated and existing
ArchiveAudit return milestones. It never changes product gate values.
XCUI diagnostics sample query count, element frame/enabled, bounded target
and tree descriptions with adjacent live controls (including volume-4)
before entry, after close tap and immediately before the original
isHittable check.

Compare timestamp, app-local global geometry and XCUI screen geometry
carefully (coordinate spaces may differ). If both gates are open and a
valid on-screen frame is still associated with invalid activation point,
an isolated native SDK activation-point candidate on the actual button
may be justified. If gates or frame are wrong, trace the actual transition
and layout/occlusion instead. This is not a proof of a root cause or of
VoiceOver/physical-touch acceptance.

AX snapshot queries may fail or perturb timing. If the D09 AX_XC end
sentinel is missing and original readiness is not reached, mark diagnostic
incomplete; never treat it as the original activation-point failure or a
success. If the diagnostic passes, reproduce the uninstrumented path too.
No native Mac execution was performed as part of this offline draft.
