# PDF dual return AX observer (disposable checkout only)
Actual run 51909669528 imported both matched PDF bytes and reached A page 3
reflow 22 and B page 2 reflow 26. The first A return and inventory opening
worked. After closing B, pdf-next disappeared and personal-shelf existed,
but native XCTest could not compute an activation point before reopen.
The EPUB resume case independently failed the same control; the structural
console refresh trial failed. No coordinate bypass or product changes.

Overlay these three files onto the exact branch in a disposable checkout:
observe_return.py, test_observe_return.py, run.sh. The default and --hevc
paths remain unchanged. Explicit diagnostic mode:

    python3 -B ci/pdf-dual-d09/test_observe_return.py -v
    bash -n ci/pdf-dual-d09/run.sh
    bash ci/pdf-dual-d09/run.sh --hevc-return-ax

The preparer verifies exact PDF prepared preimages and existing observer
source hash; shared observer app logic measures both outer/inner gate state,
management-button frame and the real PDF close/seat callbacks. It uses the
dedicated -d09-return-ax argument, not -shelfAudit; retains the original
UI readiness, normal native tap, import and two-book reopen assertions.
Each return labels a minimal XCUI snapshot (return-a, return-b,
return-a-original, return-b-reopen) after original exists check but before
the original isHittable query. Successful first A return is same-process
control. App bounded 192 rows/128 KiB; host collects before native cleanup,
including on failure. Keep run.log private, do not print raw externally.

Interpretation: Compare actual app gate/frame timestamps with XCUI count,
frame, enabled and adjacent volume-4, allowing coordinate-space differences.
If the AX_PDF end sentinel is absent, mark diagnostic incomplete, not
the original failure. If valid frame and open gates both coincide with the
invalid activation-point result, next candidate only is an isolated real
Button accessibilityActivationPoint(.center) after SDK support check,
not coordinate taps; if gate or geometry is wrong, trace visibility/layout
instead. A pass only under added observation is timing sensitivity, not
a demonstrated product correction. Re-run uninstrumented shared path.
