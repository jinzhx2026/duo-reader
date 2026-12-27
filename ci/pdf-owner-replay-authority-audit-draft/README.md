# PDF owner replay authority and absolute reserve audit (read-only)

Exact owner 394cdcc4c84442476c80679519833bcb170a6ab1/tree
f06248c03ba5243b54dcba61ebcef7290c18c374, replay.py SHA ab784e2a...
and frozen original control deadline.py SHA128fb86e..., exact V2
ce12f81912c90d424b3aafeb327432d38e18fcd9 SHA75969534...
Actual older Darwin 52125342184 observed unreaped direct leader reported
exited by waitid, then getpgid ESRCH; no KILL and cleanup unknown.
This audit simulates only that syscall result, not actual Darwin.

Owner replay's separate watchdog is a valid architectural distinction.
But watch() still requires getpgid/getsid of its child after waitid
reported TERM15; parent owned() also queries that child after TERM.
If this child's exited/unreaped PID has ESRCH as previously observed,
the candidate rejects the KILL (safe, but not the intended success).
The existing watchdog itself may retain live group authority.
Candidate repair design only: establish workload PGID/SID membership
while live before TERM, keep the child unreaped or retain independently
observed exact TERM status, and after it exits use a nonce-bound current
watchdog and fresh direct-live watchdog PID=PGID=SID proof to authorize
KILL of that watchdog's still-owned group. If current watchdog proof is
absent, mismatch, ESRCH/ECHILD or exited, reject; no signal to the old
workload PID, no stale PGID fallback, no new product admission.
This does not prove a general workload didn't detach or that all
descendants are gone; original direct-group-leader-exit contract is
still not literally achieved by replacing the group leader.

Owner replay's fixed local timer start+allowance and end=when+1 does
not consume the original shared absolute Plan/Timeline admission.
For old Plan(20,1,1,1,1,1) t0=100, active/cleanup/seal/upload ends
113/115/117/119. Old full .35s active at 112.8 and full 1s cleanup
at114.8 reject; at114 exact cleanup fits and has stop bound116.
Local fixed fixture timer alone cannot establish this reserve contract.
No change to owner or old V2, no duplicate guardian or native runner.

    umask 077
    python3 -B test_audit.py /complete/repo -q

Actual Linux 4/4: exact frozen blobs, mocked historical ESRCH reject,
mocked exact V2 guardian-only authority/negative scenarios, one real
disposable directly owned child read-only live/reaped observation
(no actual signals), original absolute reserve assertions and owner
source audit. V2 real eight, owner synthetic replay, and historical
Darwin ten remain separate. No product, native commands, real user
data, push or activation. No implementation repair in this package.
