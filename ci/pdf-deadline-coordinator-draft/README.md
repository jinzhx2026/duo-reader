# Dormant PDF exact cooperative coordinator and body-only wiring

This is a tested isolated coordinator plus partial activation wiring.
No live workflow, native run, product change or process-group termination.
The existing committed admission utility is pinned. The independent shim
uses nonblocking flock, samples monotonic after lock/read/replay and checks
a full allowance again after durable append. An admitted row denotes only
admission, not launch or completion; if remaining allowance is lost before
return, the command is not launched. Fsync and scheduler dispatch can still
be delayed: no hard-bound claim. The exact derived runner moves the ledger
cleanup note AFTER original cleanup, not before, so no ledger lock can hold
the actual EXIT cleanup hostage. Original cleanup result failure stays failure.

The stage transform preserves every original native/ACK/recording/Swift
decoder assertion and wait. Removing only new stage commands reconstructs
the original precompiled runner byte-for-byte. Exact derived SHA:
925e8565daf77433cc6b227f70569690e2ccee2fff43f230c34e62913eb3a260.
No run_group or no-detached-child contract is asserted; the native Bash,
compiler helper, original simctl/XCTest recorder and existing cleanup trap
remain original. 180m outer cap with original reviewed Plan admissions,
setup clock captured at workflow start before INPUTS, setup margin 1200s.
Formerly unbounded commands remain unbounded; provider outer job kill can
still prevent cleanup or receipt. Never describe this as hard supervision.

Coordinator starts the exact derived disposable Bash only after source
pins, clean checkout and private ledger setup. After Bash returns:
1. Require registered exact UUID and cleanup attempt. Independently obtain
   fresh bounded simctl list devices -j, require expected runtime present
   and exact UUID absent. Never delete broadly or launch speculative cleanup.
2. Require real native return code zero, original cleanup marker
   cleanupConfirmed=true, exact phone.json UUID/case/runtime, and all
   admission stages complete through validate.
3. Admit full strict-original phase; invoke original strict gate exactly
   once (not old run-disposable wrapper, which would duplicate it).
4. Append private ledger bytes base64 + SHA to existing run.log only.
   Independent evidence.py replays exact prior admission ledger, checks
   order, digest, summary identity and actual cleanup markers. Does not
   claim a new independent absence check from historical log alone.
   Existing historical binder and original strict gate remain mandatory.

Any failed/denied/unknown stage returns fail, never pass; available genuine
original proof remains. No proof creation if native runner never emits
evidence. The outer workflow's existing failure/pass ciphertext seal
remains byte-identical and independent; absence of evidence can prevent
sealing and must be reported. No substitute media or receipt.

workflow_contract.py only transforms exact prior body (SHA 79385299...)
with 180m outer cap, authoritative setup env, new coordinator and additional
binder, unchanged historical host/native UI binder/ciphertext seal.
It intentionally DOES NOT replace old trigger path/message/parent or add
new exact support pins. It is not runnable activation output. A separate
exact-parent generator must pin all files here, current candidate/helper/
admission trees and prior workflow, emit one new path/message/attempt-1
fence, retain existing concurrency, include this test suite and pass
actual bounded shallow pretoolchain validation. Only then may root choose
activation after current native terminal. No new native test performed.

Offline from exact repository root:
  python3 -B ci/pdf-deadline-coordinator-draft/test_coordinator.py -v

6 tests passed against commit d2d884ae2f3203da4db857370e66c98f84efbfdf:
exact source and Bash, lock/stale post-fsync rejection, actual cleanup
first, synthetic successful strict once and failure cases, private ledger
digest/marker negative fixtures, source-only workflow body and isolated -I
CLI import smoke. Synthetic proof is not native evidence.

## V2 independent safety review corrections

The strict phase's admission is not enough to publish a completion marker:
sample the monotonic clock immediately before invocation, after the actual
strict return, and again immediately before the paired ledger/OK append.
Completion must fit BOTH the admitted strict row's full allowance and active
phase cutoff. A late strict return fails even when its native/encoded sample
checks succeeded. This is a cooperative observation, not a hard-time
guarantee; clock can cross a cutoff while logging or scheduling.

Proof directory must be regular directory mode0700, and run.log must be
regular single-link nofollow mode0600. Enforce prospective 8MiB cap,
including exact ledger+OK bytes and a 16KiB returned original gate log
reservation before strict. The exact original gate runs once, its returned
output goes through private bounded log append; no native output exposed.
Reject duplicate JSON keys in cleanup outcome (including conflicting true/
false), fresh independent simulator inventory (including duplicate devices
maps), and native phone identity. These were actual independently reproduced
counterexamples against V1.

Outer seal/upload remains deliberately unwired in this BODY-ONLY partial
draft: exact activation generator/outer coordinator must independently check
the remaining full seal and upload reservations and known cancellation at each
boundary, reject late pass labeling or cancellation even if native strict
passed, and preserve a failure receipt only if enough genuine proof exists
and the seal/transfer can actually be attempted. Do not start full seal or
upload after admission denial or claim provider hard cancellation recoverable.
The historical ciphertext seal itself is unchanged; this draft does not
assert an enforced seal/upload deadline or cancellation monitor.

10 offline tests pass (original six plus strict-return >strict allowance
and >active cutoff, mode0644/parent0755/prospective cap, duplicate cleanup
fields, duplicate fresh devices mapping and duplicate phone UUID).
