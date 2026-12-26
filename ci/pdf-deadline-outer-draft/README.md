# Dormant PDF outer seal/upload budget guard, body-only wiring

No native, remote, product or workflow activation. The exact V2 cooperative
coordinator and strict-original gate remain unchanged. The prior workflow's
parent/path/message/pins are intentionally retained by this source-only
transformation: it is NOT a new activation. A separate exact-parent generator
must bind these files, coordinator/admission/helper inputs and all old pins,
add the tests, exact one-time trigger and verify actual shallow pretoolchain.
Do not activate solely from this document.

The historical body-only contract sets the 180m job cap and monotonic setup
clock before INPUTS. New outer init captures native-start boundary before
the coordinator runs, anchored no later than coordinator's actual ledger
init. The immutable private boundary outside disposable checkout survives
both successful and failed native outcomes. If setup exceeded 1200s,
no native/pass admission; bounded failure seal may still be attempted only
if genuine proof and full reservations remain. Actual Plan 10800 with
1200 setup, 180 upload, 30 stop (three phases), 300 cleanup, 420 seal. Seal
requires full420 remaining; cannot spend next phase reserve.

The original pinned ci/d09/seal.py is invoked exactly once with unchanged
allowlist/manifest and actual native+binder pass/fail outcome. A direct
pipe streams original tar to pinned age v1.3.1 public X25519 recipient;
no plaintext archive, new receipt type, reconstructed footage or raw output.
Both actual child Popen objects are owned individually and their natural
completion inspected; timeout/cancel/failed child terminates/kills/reaps
direct children within reviewed stop reserve, not arbitrary group/PIDs.
No claim of killing detached descendants, provider recovery, or hard bound
against stalled OS process creation/I/O. Pending ciphertext is not the
published object; late/cancelled/failed pipeline deletes only its own
pending/published ciphertext, never original proof. Genuine zero evidence
makes original packer fail, no invented receipt.

Only nonempty regular single-link mode0600 age ciphertext is published
after successful original pipeline, exact hash, actual full seal cutoff
and prospective full180s transfer +10s dispatch margin. Private immutable
transfer state binds run/commit/outcome, exact hash/size and seal chronology.
Separate upload admission step uses same job host monotonic boundary,
checks copied guard source hash and helper pin, duplicate-free state,
actual ciphertext hash and full180+10 remaining again. Both guard and
upload have GitHub success && !cancelled conditions; upload additionally
requires guard's exact allowed=true and timeout-minutes:3. Artifact path,
retention1/compression0 and uploader action SHA unchanged; failure receipt
still preserves failing native outcome after ciphertext transfer. Known
cancellation blocks publication/transfer, no late pass upload on failed
guard. GitHub scheduler delay between guard and action or provider hard
kill is outside control; margin+action timeout do not guarantee a live
deadline or cancellation recovery. No action-side real time hook exists
inside immutable upload-artifact action. Do not claim guaranteed transfer.

Run offline from exact repository root:

    python3 -B ci/pdf-deadline-outer-draft/test_outer.py -v

9 synthetic/offline tests pass: actual boundary/outcome/identity/cipher
tamper, preseal deny, late/cancelled seal not published, late/cancelled
transfer guard, duplicate state JSON, direct-child timeout/failure, exact
source-only workflow and uploader condition+timeout. The authorized local
Linux age v1.3.1 executable streamed a real synthetic failure tar from
original sealer to existing public recipient and validated ciphertext
header/hash, and rejected a genuine empty proof (no receipt). No private
key, user content, original native evidence, or Mac action used. Local
age test uses the existing tools-local/age/age executable if present;
on hosts without it, those two tests skip. Native Darwin age binary remains
pinned by historical archive hash/version in the exact workflow.

## V2 corrections from independent actual-code review

The preceding V1 text is retained as historical context. V2 now creates
an immutable prepared ciphertext hash/outcome record before publication,
then checks the full seal cutoff and full prospective upload allowance after
durable prepared fsync, immediately before rename, after rename, and after
durable final transfer-state fsync. The final transfer state binds
seal_started, seal_finished, prepared_at, rename_started and published_at;
all must be ordered within admitted seal cutoff, with common prepared and
published identity/hash/size. Exact late/known-cancelled attempt removes its
own pending/published ciphertext and state; never report SEALED. The upload
guard rejects invalid publication chronology, wrong common record, or
insufficient full transfer budget/cancellation. A known init cancellation
is persisted as a separate exact-run marker and any later read-boundary
refuses. After writing allowed=true to GITHUB_OUTPUT, check monotonic,
remaining full transfer allowance and cancellation again; failure makes
the guard step fail even if stale output survived.

Body-only workflow adds explicit job success() && !cancelled() fence,
guard actual outcome success plus allowed=true, separate upload step ID
and immutable uploader settings (3m timeout). Final step explicitly
requires successful actual uploader outcome, numeric positive artifact ID,
64-lowercase-hex reported artifact digest, and no native failure marker;
it cannot silently pass a skipped upload. Job cancel skips final step.
These are prospective provider/action fences, not guarantees about
scheduler delay, signal delivery, provider hard kill, or artifacts already
uploaded before later cancellation. Terminal successful job and independent
ciphertext authentication remain required.

13/13 synthetic/offline tests passed including both independently reproduced
fsync/rename lateness, final-state fsync lateness, altered publication time,
post-output known cancel/time lapse and init cancellation persisted,
successful/failed actual transfer-outcome marker fixture, existing actual
local age synthetic seal and empty-proof rejection. Native Mac, remote
branch and active workflows untouched. V2 body still not activatable:
exact one-time new-parent generator/pin/actual shallow pretoolchain remains.

Finalizer extension: the separate final action-result step also verifies the
copied exact outer script hash and runs finalize against the same immutable
boundary and publication chronology, with platform uploader success,
positive artifact ID, lowercase 64-hex digest, no known cancellation, and
actual final monotonic time no later than upload_end. It does not require
a second full upload allowance after upload. Scheduler delay beyond the
10s prospective margin can therefore still produce an already-uploaded
immutable ciphertext, but the terminal job fails; no relabel/delete of
that ciphertext. Receiver must require terminal success plus independent
authenticated receipt, not merely artifact availability. No guarantee of
provider scheduling or signal delivery. Final suite 14/14 local tests
passed, including actual terminal completion at cutoff versus late,
cancelled and malformed uploader output.
