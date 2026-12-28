# Dormant D09 nonempty cancellation acceptance candidate

The existing exact D09 cancellation case from 20bddffb0c16ac467b024e99afc4627a7adc2e8c
only tests an initially empty catalog. This separate case imports the same 80-byte
synthetic TXT via official Files first, expects one existing entry, returns from
two actual cancellation interactions (no selection; selection without confirming
Open), checks the displayed count and entry, and waits before a final checkpoint.

The original picker helpers are byte-preserved with only a separate diagnostic
marker/class name. Four checkpoint requests carry unique UUID nonces and require
exact ACKs, on top of the previous clip signal pattern. No host collector or
callback observer is implemented here, and no existing D09 receipt can be reused.
Before any native use, design and independently verify a passive ordered real
delegate callback observer (old selected marker cannot count repeat callbacks),
same owned session and device/app/runner/container identities, exact no-follow
regular-file bytes and metadata, raw manifest and owned preferences, all visible
and hidden staging entries, and actual checkpoint request/ACK chronologies.
The observer must report selection and cancellation separately, not infer
callbacks from UI or use synthetic data as evidence. Ensure independent
recording and cleanups per the existing authorized evidence policy.

```sh
python3 -B -O ci/d09-nonempty-cancel-draft/verify.py /path/to/public-repo
python3 -B ci/d09-nonempty-cancel-draft/test_nonempty.py -v
```
The Python checker is only a synthetic contract for already-collected state;
explicit return flags hostIdentityProven and nativeAccepted are always false.
Thirteen synthetic regressions include exact ordered callback count, nonce/session,
raw manifest, source association, same-length changed original, file stamp,
private staging, and preference drift. A valid synthetic row is not App proof.
No Swift compile, native picker, app state, recording or upload was performed.
D04/D07/D10 product candidates remain separate, as do duplicate, invalid import,
and failure-preservation tests. No workflow or formal product source is changed.
