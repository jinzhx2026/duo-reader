# D04 selected archived leaf deletion safety (source-only)

Exact actual36 CollectionStore preimage cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41
and D10 candidate d8fa78418d6ef9b7175dc5a8e7ee22f609fbfd42e0a76ee50d331a5265ab43a6
contain the same permanent-delete body. Old fileExists follows a dangling
symlink and may skip removing it; removeItem can recurse into an anomalous
directory at the selected digest path. The same recursive primitive is
used for best-effort removal of the selected cover cache. No actual user
archive corruption or loss was observed.

The isolated CollectionStore patch uses Darwin.unlink for the selected
original and selected jacket leaf only, accepts only rc0 or immediately
observed ENOENT. It never follows the target symlink or recursively
removes an anomalous directory. Failure of original unlink preserves the
existing manifest-first rollback and does not erase reading keys; jacket
failure remains best-effort as before. Existing selected identity,
manifest/key order, independent book B and unrelated source unchanged.
This is not a crash-consistency solution or general hostile parent-path
race guarantee; no new data migration or destructive real-user operation.

Synthetic disposable POSIX tests reproduce the old directory recursion
and dangling omission, show unlink rejects directory with child sentinel,
removes valid file, missing path and dangling/live symlink leaf without
changing its target, preserves selected-A rollback and B keys, and
does not recursively remove a jacket directory. The state model is not
actual Swift/Foundation/storage execution. Both exact D10 patch orders
and inverse restore the old bytes. hashes.json pins every postimage/map.
Future separate Apple Swift/actual disposable storage verification needed
before integration. Existing D04 native producer/consumer/negative
routes not rerun and not relabeled.

    umask 077
    python3 -B ci/d04-purge-leaf-draft/test_source.py "$PWD" -q

No actual Apple compiler, app, simulator or user deletion; source and
synthetic POSIX checks only.
