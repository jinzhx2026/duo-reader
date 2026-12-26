# Dormant exact fresh simulator UUID cleanup evidence

This standalone adapter is not an activated native runner or receipt gate.
The caller must bind the UUID to this run's actual successful fresh create,
never accept arbitrary user input, guessed identities or broadly delete.
Record exact shutdown and delete status/errors; separately read complete
unfiltered simctl inventory with expected iOS27.3 runtime and exact UUID,
reject duplicate/malformed/wrong-runtime records. The bounded 280-second
cooperative budget permits only a read-only final-list timeout retry;
does not repeat deletion, lower existing gate, or claim hard cancellation
recovery. Command launch/OS stalls may still prevent evidence.

Shutdown timeout is still strict fail even if subsequent independent
observation positively shows shutdown and exact UUID absent. Initial final
verification timeout remains strict fail even if read-only retry confirms
absence, and cleanupAbsenceConfirmed remains a separate neutral fact.
Do not reclassify previous receipt or mark product pass. Native integration
requires exact fresh device/runtime ownership and actual inventory evidence
binding. Six offline synthetic negative/positive tests; no native run.

    python3 -B -m unittest discover -s ci/exact-uuid-cleanup-draft -v
