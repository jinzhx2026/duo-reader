# D07 URL identity follow-up · dormant distinct second-batch run

Actual previous Mac second-batch run 51972860854: D07 permit Swift
compilation succeeded. Synthetic hidden/revoked stage assertions passed,
then historical DownloadLifecycleChecks.swift line64 failed on
`after == [target]` after a successful hidden-to-visible rename.
This proves only the old raw URL array equality failed, not its reason.
Do not relabel old run. Neither actual visible count nor path/inode
identity was printed by old fixture.

## Distinct stricter fixture

DownloadIdentityChecks.swift preserves all permit and hidden/revoked
tests; requires exactly one visible file with byte-exact expected name,
regular nonsymlink status, equal resolved canonical file path, matching
filesystem device/inode, and same original bytes from both URLs. Logs
actual count, raw equality, relative/base/absolute URL, directory and
resolved path into existing private encrypted diagnostics; does not expose
these raw fields publicly. Only after all identity assertions pass emits
D07_STAGE_IDENTITY_REPRESENTATION_MISMATCH if the old raw array equality
is false, or D07_STAGE_IDENTITY_RAW_EQUAL if true. If count/path/device/
inode/bytes differ, fails before either classification marker. The latter
marker does not explain historical failure. Actual Mac rerun needed to
establish cause; no Swift compiler available on Linux authoring host.

## Separate narrow product hardening, not a claim of observed duplicate

Ordered two-path patch after the exact existing 15-step/30-source
second manifest. Old CollectionStore active Set<URL> could admit the same
existing provider file both from direct newly visible URL with BookSource
and a directory scan URL with different representation. Later processing
could see removed data and overwrite success with failure. Current
candidate keeps actual original URL and BookSource for validation/I/O,
but chooses immutable byte-exact queue key from standardized/resolved
*parent directory* and raw byte leaf name only. It never resolves the
leaf for queue equality, preserving symlink leaf and hardlink distinct
entries and distinct UTF-8 names; no nofollow/format/source policy/
eligibility/storage change. The captured key travels with pending tuple
and is removed in defer, even after file deletion. Directory alias and
relative URL refer to same original local path and coalesce. Separate
file leaves cannot suppress a legitimate target. This addresses a
source-grounded risk, not a proven production incident. Actual queue
key compiled into pure RegionRules and exercised via synthetic file/
directory aliases, symlink/hardlink leaves and distinct UTF-8 names.
No product route/UI, source/rights, hidden stage/lock/retry, archive or
history policy changed.

## Exact ordered manifest extension

Previous second-batch manifest and runner unchanged. pins.json documents
exact two source pre/post SHA256 and fixture/patch/generated RegionRules.
followup.py overlays one ordered step only after previous reconstructed
final source; validates exact two-file scope, pre/post modes and hashes,
preserves 30 unique product paths, replaces only D07 host plan with new
fixture and success marker. Other eight actual Swift host plans, 49
original input pins/19 synthetic EPUB byte maps, strict generated two-plist
audit, real app+extension+XCTest single compile and compiler file lists
remain unchanged. Previous run failure is explicit in public safe marker.
Distinct final success marker only after new fixture plus complete
existing strict compiler returns. Existing older marker is private and
never accepted as new outcome.

## Activation package (not activated here)

Copy this directory as ci/d07-url-followup in reviewed development branch;
commit dormant inputs only. Generator rebinding uses exact latest complete
parent, ancestor of failed workflow 60e7d711eecbdf24f0679ab403d7603a3994dfe0
and source e3f0872bf09d988410641219b8a4d01973b7eb23. Exact prior 70 inputs
and four new pins (74 total), original failed workflow hash, 256 depth/
ancestor counts and formal baseline scope enforced. One NEW workflow
outside checkout, exact first-attempt push trigger, current same free
xcode-27/concurrency/150min, encrypted-only diagnostics+terminal outcome;
public classification markers safe, raw URL diagnostics stay private.
No dispatch, no push, no actual Mac work here.

    python3 -B ci/d07-url-followup/test_followup.py /exact/local/repo -v
    python3 -I -B ci/d07-url-followup/build_wiring.py --parent <latest-dormant-source-commit> --out /fresh/outside/checkout

Three offline tests passed: exact synthetic-parent one workflow and
bash -n, old pins check + actual 30-path preparation all hashes, source
guard checks and independent POSIX synthetic parent alias/leaf distinct
model. Python POSIX test is not Foundation execution; actual corrected
Swift fixture and app compile pending. No prior failure reclassification,
no false native success, no product modification.
