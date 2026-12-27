# PDF owned replay draft (offline, fixed synthetic commands only)
Keep control/ byte-identical; check both original SHA256 before running controls.
Candidate and control are distinct, no production replacement, CI or Mac admission.
Run candidate: python3 -B -m unittest -v. Candidate watchdog holds group
identity and records the workload's observed TERM status independently; a
watchdog SIGKILL or sentinel EOF never invents the unobserved workload status.
Cancellation is real timer (.15s), .25/.35s original deadline controls and
.1s TERM grace/.5s reap reserve. A timed signal requires nonce-bound current
watchdog confirmation and OS live direct-watchdog PID/PGID/SID and controlled
workload's group/session. The watched leader may be a zombie until reaped;
the stable watchdog is the actual signal authority, never the exited workload.
Sentinel EOF is synthetic evidence, not a general liveness enumeration. No
spawn interruption guarantee, arbitrary argv/streams, detached child guarantee,
Darwin proof or general native integration. Cancellation/drain are fixture
phase evidence, not proof of the full production phase admission model.
