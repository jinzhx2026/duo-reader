# Duo pose V6 bounded single panel enumeration — source only

Authenticated actual V5 run52061162375, activation
207750b3958741bd0df1f4a4a2480ffc0af77223 /
01d95d29179ded9d04ba890a580d80e4eb63556d: official exact runtime install,
create/boot, initial complete inventory, model/SDK/app absence/XcodeGen
all succeeded. Exact repeated Metal missing prefix accepted, official
Metal component install rc0, actual Apple metal post-probe rc0, full
build-for-testing rc0. Exact XCTest invocation was issued, then first
owned UUID read-only simctl io enumerate timed out at20s. No pose rows;
strict cleanup true. No previous result rewritten or claimed as device/
display/physical/product evidence.

Exact V5 freeze68ea69846222a7edf5a37ee611438b54caa545ec /
2b7d394ec6fe0976af4365b70fc7a6394f3a81b1 and actual activation above.
Exact previous derived native SHA
a4d4016f5f08fa6c3fad3bdd561c127ee7e27e8503c32db6302c4d44cb1fe1d9,
receiver SHA0b646a757c436f5f6f9d0f2ea0025864376116a86399994ea6ce1c59c79a568c.
No changes to original fixture or V5 runtime/install, afterboot timeout,
Metal, build/strict source, actual pose/display, toolchain, cleanup gates.

Only failed read-only pose enumerate changes. Same exact canonical owned
UUID, same simctl io enumerate argv, same phase label and actual raw stdout
ledger, using unchanged V3 strict owned-direct-child bounded collector.
One attempt only, timeout cap40s (instead of20), clamped to earlier
conservative requestEpoch+55 and existing global native monotonic deadline
remaining. Refuse exhausted/nonpositive windows, no repeated query or ACK
wait extension. Failure, timeout, output cap or unconfirmed owned child
exit still stops; no fake result. Existing XCTest fixture 55s ACK starts
after stable marker write, so earlier requestEpoch+55 is a deliberately
conservative freshness cutoff, not a claim of simulator uptime clock
synchronization. Existing 300s case deadline untouched.

Preserve original stable marker/proof order. Require test still alive at
query start and at publication, host request≤settled≤query start≤query end
≤ACK, actual measured query interval ≤40s and ACK-requestEpoch ≤55s.
Check publication freshness and test liveness before and after atomic
ACK rename, including global deadline. Fail closed on late publication
even if file already moved; no positive pose based on a stale ACK.
Existing XCTest post marker, summary, raw mapping and exact test gates
independently hold. No new pose assertion or fake marker. Receiver
only changes distinct kind duo-native-pose-mapping-query-window-v6 and
adds identical recorded query/ACK interval check on actual positive
V5-equivalent ledger, retaining exact command and previous assertions.
Private D09 fail-only transport same three member allowlist; incomplete/
blocked no pose proof. No new report field or version fallback.

Offline:
    python3 -I -B ci/duo-pose-query-window-v6-draft/run.py check
    python3 -B ci/duo-pose-query-window-v6-draft/test_window.py "$PWD" -q

Actual local6/6 PASS1.673s. Exact source inverse transforms retain all
unrelated bytes; original source check; one query command and capped
remaining budget, timeout/nonzero fail with one attempt, exhausted or
wrong command stops before query, stale/late or dead-test ACK fails;
eight preserved prior runtime/afterboot/Metal ledger combinations pass
synthetically. Two otherwise coherent late recorded query/ACK intervals
explicitly accepted by old V5 receiver are rejected by V6, and wrong
command/duplicate, old kind, prior cleanup/XCTest negatives retained.
No real Mac, simulator, original footage, private material access,
workflow activation, push or product source edit.

Future private receiver only after authentic official ZIP/cipher hashes,
age and exact D09 members/run/commit:
    python3 -I -B ci/duo-pose-query-window-v6-draft/diagnostic.py --authenticated-proof PATH --run RUN --commit HASH --repo ROOT
