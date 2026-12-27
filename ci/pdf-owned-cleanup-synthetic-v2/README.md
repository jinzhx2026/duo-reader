# PDF owned-cleanup synthetic supervisor v2 (independent, host-only)

Not a repair for native PDF, not the earlier prototype, and not an
alteration of the frozen deadline suite. Runs only trusted self-fixtures
under the current test interpreter. No product command, files, install,
package, network, or copied simulator data.

Reproduce from this directory:

    python3 -B -m unittest -v
    sha256sum -c SOURCE.sha256

Controls: fixed executable and mode allowlist, nonce over inherited
anonymous control socket, 1–5s absolute monotonic budget, reserve for
TERM grace + reaping, independent fixture watchdog. Only the live,
unreaped, direct child whose PID, current PGID and SID all match is
eligible for group TERM or KILL; KILL needs a new proof. Exit,
ESRCH/ECHILD, mismatched PID/PGID/SID, or unsupported interface never
grant signal permission. No PID fallback. The normal fixture preserves
exact exit status; negative cases do not report success. The shared
sentinel inheritable only by both controlled descendants closes only
after all holders close it; it is a synthetic EOF check, not a general
descendant-liveness guarantee. No detached children, competing reaper,
or untrusted workloads are supported. Portable Popen itself is not
interruptible by the monotonic budget; an outer job timeout would be
independent. Final termination status is explicit, not converted to pass.

Possible later Darwin admission (not authorized/activated by this
package): source-only freeze these exact bytes on the verification
branch after writer release; use one reviewed host-only secondary job,
standard public xcode-27, same common secondary lane, no paid runner,
no duplicate and no eviction; exact frozen blob and real bounded history
guards, official already-installed Python, job hard cap ≤5 minutes,
no transfer/artifact/permission/third group. Run named unittest cases,
allowlisted names and counts only, with normal logs suppressed; only
exit 0 proves that synthetic host suite. Original frozen deadline suite
stays unchanged, no native launch or claim. If unsupported/unknown
host behavior remains or output cannot be filtered, stop instead of
trying another interpreter or replacing any proven gate.
