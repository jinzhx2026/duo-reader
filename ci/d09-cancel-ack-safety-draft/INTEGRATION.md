# Dormant D09 passive delegate / ACK contract

The exact public ShelfDocumentPicker.Coordinator fires
documentPicker(_:didPickDocumentsAt:) and documentPickerWasCancelled(_:),
then resolve clears the retained completion. A future test-only observer
must record the reached actual delegate methods before forwarding unchanged.
Record real duplicate method calls as a failure, never synthesize a callback
from resolve, a visible row, or a request. Bind exact active picker/controller
identity and session token; events report only picked/cancelled, monotonic
ordering and bounded synthetic file identity for the positive path. Do not
log paths, UI hierarchy or actual book data. Product observer and private
receiver are not implemented by this review.

The independent passive host verifies exact run/case/owned simulator and
installed roles, app/runner container and live identity, real delegate event
sequence, same-fd archived bytes, full catalog/preferences and all visible
and hidden stages. Stage order is baseline/picked → cancel-1/cancelled →
cancel-2/cancelled → settled/no-new-callback. The host reads each exclusive
request with verified bounded descriptor and unique nonce, checks full staged
snapshot before ACK, and checks request identity again. Domain/ownership,
matching timestamps, digest/descriptor proof, generation and scan failure are
separate stop conditions; raw results stay private. A successful return or
visible label can never replace the independent callback.

For ACK publication on the admitted Darwin host, use exclusive temp leaf
under owned directory fd, write exactly 36 ASCII UUID bytes, verify readback,
then Darwin renameatx_np(..., RENAME_EXCL) within the same owned directory;
never overwrite or unlink an unknown part of the lease. This keeps one-link
identity for the verified reader (a temporary hard link would briefly expose
two links and can be rejected). No ACK on cancellation/expiry, unexpected
existing ACK, changed request or incomplete evidence. No fallback to plain
overwrite, arbitrary temporary path, or heuristic progress. Record cleanup
separately; no stage release or product file mutation.

Reviewed XCTest reader opens terminal nofollow/nonblock/cloexec; exact
regular single-link 36-byte file, read cap 37 on same fd, stable stats before/
after, then exact nonce and existing monotonic deadline. Symlink/FIFO/large
or malformed output blocks. Parent owned-directory verification remains a
mandatory prerequisite, not a consequence of O_NOFOLLOW on the terminal leaf.
The scratch reference suite only tests local filesystem primitives/model;
it does not run Darwin, the observer, Apple App, native picker, or recordings.
