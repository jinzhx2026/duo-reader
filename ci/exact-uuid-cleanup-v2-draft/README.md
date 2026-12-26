# Dormant exact UUID cleanup V2, strict outcome unchanged

Independent revision of ci/exact-uuid-cleanup-draft. Future caller must
establish the exact freshly created owned simulator UUID in the same run
before invoking cleanup; unknown create cannot authorize deletion. Only
fixed shutdown/delete for that UUID and complete unfiltered read-only
simctl inventory are allowed. A final inventory timeout may trigger one
bounded read-only retry. No broad deletion; no repeated destructive step.

V2 rejects expired/nonfinite/regressing monotonic clocks before/after
commands, after JSON inventory validation and before final strict success.
Every row must have known supported state and exact unique UUID, expected
runtime must exist, and subprocess stdout/stderr are bounded to 1 MiB each
with strict decoding and continued exact cleanup/verification when budget
and ownership allow. Initial failures can never be erased by a subsequent
neutral observation of actual valid absence. An observed within-budget
absence can be retained as neutral if the final cutoff loses strict pass;
late validation cannot establish absence. No synthetic receipt, no
promotion of historical cleanup failure, no claim hard provider/daemon
termination or guaranteed wall-time if OS calls stall.

11 offline tests (including actual bounded local child process output),
independent reviewer re-ran five former counterexamples and confirmed
strict result fail closed. No native simctl, device cleanup, workflow
activation or formal product change. Future exact single-route integration
must pin caller ownership, source inputs, actual runtime and independent
inventory evidence, preserve strict original/binder/sealer, and run real
native acceptance.

    python3 -B -m unittest discover -s ci/exact-uuid-cleanup-v2-draft -v
