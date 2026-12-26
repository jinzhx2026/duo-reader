# Dormant native deadline supervisor (not wired)

This proposal comes from the allocated PDF run 51940123229 which was cancelled
after a long allocated run, with no ciphertext artifact or readable job logs.
The cancellation cause is unverified; the budget mismatch is a separate risk.
Its native UI outcome is unknown, not a product pass/failure.

## Budget model

Start a monotonic timeline at the FIRST controlled job command. Explicitly
review the outer job allowance J, setup/provider margin S, upload reserve U,
bounded termination reserve K (each of active/cleanup/seal), independent
cleanup C and seal E. The phase boundaries are:

    active_end  = t0 + J-S-U-3K-C-E
    cleanup_end = active_end + K+C
    seal_end    = cleanup_end + K+E
    upload_end  = seal_end + K+U

Reject a plan with no work allowance. The aggregate admission must include
every intended existing stage's FULL reviewed maximum and previously
unbounded build/toolchain/install phases, based on measurements, not guesses.
Per-stage admission is now+full_max <= phase_end; never shorten existing UI
assertions or silently cut the intended stage. If admission fails, do not
launch that stage. Known runtime 690s + exact decoder compile 300s + boot 660s
+ four recorder handshakes 2600s + decode 420s alone = 4670s (77m50),
before xcode builds and reserves. A 60m job cannot contain this maximum.
Do not increase hosted job timeout until provider/free limits are verified;
if they impose 60m, split independent cases with separately authenticated
receipts or use another reviewed workflow architecture. Do not simply rerun.

The utility does not know the actual hosted setup duration, which happens
before t0. S is a reviewed margin, not a guarantee. Upload is still the
platform's separate step and must be independently bounded/observed.
This is only a generic local utility, not an approved workflow or runner.

## Process-group contract

For an explicitly reviewed command that joins its own descendants and does
NOT create nested sessions or daemonize, run_group requires the caller's
affirmation, a fresh owned POSIX group (start_new_session), and waitid WNOWAIT
support. On an active deadline/cooperative cancellation it signals only this
fresh group, TERM then KILL before leader reaping, with bounded grace and reap.
It does not signal caller-provided PIDs, recycled groups or unrelated jobs.
Uncertain ownership/reap returns unknown; no broad pkill or global simctl.
A natural direct-child exit is not a separate descendant audit.

Current native wrappers are NOT yet eligible as a single command. The
existing exact Swift precompiler creates its own nested session; CoreSimulator
may also use managed services. A reviewed future adapter must centralize
process-group creation under the supervisor, or use a control/ack protocol
for registering each fresh nested PGID (before work) with retained identity
and bounded termination. Do not pass no_detached_children=True merely to
force an unreviewed wrapper to run. Native compiler flags, source hashes,
recorders, assertions, decoder outputs and strict sample gates remain unchanged.
Verify actual Darwin waitid WNOWAIT behavior first; only Linux synthetic
execution tested. Popen itself or host kernel may stall; hard host kill
cannot be recovered or guaranteed by a userspace supervisor.

## Cleanup and receipt integration (future review only)

Record supervisor-owned creation state immediately before actual device
creation. Persist the exact fresh validated simulator UUID immediately on
creation before further work, then independently shut/delete only that UUID
in reserved cleanup allowance and perform fresh complete simctl inventory.
Require runtime identity and exact UUID absence, never infer absence from
missing registration or an attempted cleanup command. Existing EXIT trap is
useful but cannot replace independent confirmation. If creation was attempted
without trustworthy identity, cleanup is unknown: do not invent identity or
delete all simulators.

Cooperative cancel sets CancelFlag from the supervisor's own signal handler.
Stop active groups; use reserves for genuine failed cleanup and seal if the
host remains available. It is never a pass even if UI previously passed.
Hard platform cancellation/SIGKILL may prevent cleanup, seal and artifact
transfer; no receipt means unknown. run_group only provides child bounds,
not a hard-host-kill guarantee. Unknown process ownership, unconfirmed
cleanup, strict original/native gate failure or cancellation can only select
result=fail; actual ciphertext receipt generation and upload remain separate.
Use the unchanged D09 allowlist, reviewed v3 age recipient and one ciphertext;
never publish raw logs or video. Don't promote older failed or partial receipts.

## Offline tests

    python3 -B -m unittest discover -s ci/native-deadline-draft -v

Ten Linux synthetic tests cover absolute reserves, full-stage admission,
60m infeasibility, no-detached contract, success/failure/TERM/KILL and
same-group descendants, unrelated process isolation, cancellation, exact
UUID cleanup evidence and fail-closed seal labels. No native jobs, actual
simulator commands, service calls or product/workflow modifications.
