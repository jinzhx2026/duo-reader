# Dormant D10 group identity boundary, compatibility review required

The prior exact D10 candidate guards startup and publication with
`ArchiveRecoveryPlan.validHistory`, which checks book ID uniqueness and
live/archive disjointness but not group identity. HallRack.layout iterates
group IDs; duplicates can project identical books twice, or a live book with an
absent group may be omitted from rack arrangement.

This proposed two-patch adjunct reconstructs the prior D10 source boundary
(through its pinned existing helper), changes one predicate only, and adds
separate synthetic Swift host checks. Reject duplicate group IDs, a missing
inbox, or a live book with an absent group. Archived groups may be absent:
the existing fresh recovery plan falls back to inbox. Non-inbox anchor groups
may legitimately be deleted. Do not change title/keyword/group ID schemas or
repair any previous catalog. This is not a formal product or workflow change.

Read-only history audit of the 30 public CollectionStore source revisions from
32f22225fabdd32a69c690521be7c49f4ddeb266 through
1cede001a6f0767e31b81f4980e47b206ff31c60 showed inbox defaults throughout.
The 28 later versions guard inbox deletion and remap live books; the first two
versions perform those actions through GroupEditor. Early move logic did not
validate the target during assignment, so older malformed catalog states cannot
be excluded. The proposed inherited lock could make an existing anomalous
catalog unavailable. Compatibility review is mandatory: preserve original
bytes, no automatic repair, and verify valid legacy catalogs including absent
removed history and deleted archived groups before considering integration.

Run in an authorized full checkout:
```sh
python3 -B ci/d10-group-identity-draft/verify.py /path/to/public-repo
node ci/d10-group-identity-draft/model.js
```
Both exact source patches apply and reverse in scratch. Seven synthetic JS
checks and duplicate shelf projection are model-only. The added Swift host
checks have NOT been compiled or executed. Future Apple host validation must
include the existing full plan/byte/rollback tests; actual startup with
synthetic pathological and healthy legacy manifests must preserve their raw
bytes, no production data. No simulator, App, signing, upload, deletion,
or crash-consistency result is provided.
