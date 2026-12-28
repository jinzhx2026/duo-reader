# D09 nonempty cancellation: dormant delegate observer and session wiring

Exact source-only sequel to b7facb58196962aa38d612b36127b0c57fb99816, not an App
change or native job. Old D09 uses overwritten selection marker / cumulative
cancel marker; those cannot prove exact mixed callback ordering.

The two review patches apply to detached copies of PersonalShelf.swift and the
new nonempty XCTest, respectively. The proposed observer is compiled only for
DEBUG simulator builds, additionally requires an externally supplied fresh UUID,
and is attached at the real UIDocumentPickerDelegate entry before resolve.
It records all callbacks (including completion already nil), exact selected
synthetic basename match and count, fixed ENTER/WRITTEN log messages and
exclusive ordered rows. It emits no original bytes, paths, or file contents.
The original resolve, product receipt and catalog behavior are unchanged.
The testcase binds its state request and reader launch environment to the
externally supplied UUID; do not stack the old D09 callback instrumentation.

```sh
python3 -B -O ci/d09-nonempty-callback-draft/verify.py /path/to/public-repo
```
This verifies both exact patches and inverses, loads the pinned prior state
checker in a separate namespace, and runs 17 synthetic checker tests.
Callback counts are derived from supplied exact logs and raw rows, not accepted
from a state assertion. Detect incorrect session/PID/order, prefix drift,
uncommitted/missing/extra callbacks, wrong selection and state changes.
All positive scope results explicitly set hostIdentityProven and nativeAccepted
false. Neither capture nor actual collection is implemented by the checker.

Remaining independent prerequisites: verify host owned device/App/runner PID,
start, executable, data-container identity; exact preexisting absence; complete
actual process log capture from before launch through termination, same UID/UUID,
log format/sequence, exclusive no-follow bounded file and state snapshots,
raw checkpoint requests and nonce ACK captured independently, and actual
recordings/cleanup under existing policy. Do not infer log completeness,
atomic crash durability, real file identity or actual callback behavior from
synthetic input. Missing/extra logs or unproven identity must stop. No source
patch applied to formal App, Swift compilation, native UI, recording, workflow,
upload or signing is performed.

Related parallel work (b5f70e06aa18045eb0f3b5c708e9e17a750a91a2):
`ci/d09-cancel-ack-safety-draft/` and `ci/d09-cancel-passive-ack-model/`
address bounded/exclusive ACK behavior; they do not supply the actual
delegate journal or host identity. Do not replace their receiver or write logic
with this observer, and do not concatenate patches without checking exact
source overlap. Combining both still needs a separate native evidence review.
