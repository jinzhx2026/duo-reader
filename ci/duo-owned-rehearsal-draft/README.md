# Inert single-owner deadline rehearsal
Run `python3 -B rehearsal.py -v` (standard library only). Eight independent
matrix cases with a fake host; no raw files, private receipts, subprocesses,
network, Xcode, Simulator, or workflow. No native acceptance claim.

The relative model caps mirror the existing owner ledger: active +1320 s,
ownership resolution +60 s, then cleanup +300 s (+1680 s from start).
480 s is an illustrative minimum, not an observed native requirement.
The fake assumes create returns a known identity and every adapter enforces
its cap. Production requires evidence for ambiguous create recovery, exact
boot identity, external watchdog and reap, complete original and its
independent review, cleanup verification, and separate transport reserve.
No application mutation or repo integration.
