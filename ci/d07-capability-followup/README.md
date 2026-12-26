# Distinct D07 real filesystem capability + independent aggregate compile

Actual prior 51974256275 failed only at line119 constructed NFC/NFD URL key
inequality; earlier real exactly-one regular same path/device/inode/bytes,
parent alias/listing/relative coalescing, symlink and hardlink distinction
assertions were reached. This is **not** evidence of actual distinct
filesystem entries being suppressed. Neither earlier raw identity marker
nor diagnostic output was observed because the abort buffered stdout.
Both prior failed runs retain their original status.

New DownloadCapabilityChecks.swift preserves exact one-file and all
earlier queue checks. Raw URL diagnostic and safe classification now write
directly to stderr before subsequent assertions. The invalid constructed
nonexistent URL string comparison is replaced by actual POSIX O_EXCL
create + lstat on same-prefix canonical-equivalent Unicode spellings.
Two actual independently UUID-prefixed files must always have distinct
inode and representable distinct keys. If the same-prefix filesystem
accepts both entries, distinct inode is required; actual URL round-trip
identity must then either prove representable distinct keys or report
explicit URL-unrepresentable capability. If the second O_EXCL returns
EEXIST, exact same inode and URL round-trip coalesced key are required.
Other outcomes fail. No unsupported capability is mislabeled as successful
distinct-file proof.

Single SourcePolicy.swift refinement after prior D07 two-path patch:
canonicalize only parent directory (trim redundant trailing separator)
and derive leaf from filesystem representation bytes of the original
absolute URL, not normalized Swift String leaf. No leaf symlink resolution,
hardlink suppression, I/O replacement, permission/rights/format/lock
change. Captured immutable key through queue/defer unchanged. Foundation
may already have normalized String URL upstream; a key cannot recover
raw names that URL itself cannot represent. All production download,
local staging and share staging destinations have independent UUID prefix,
so equivalent suffixes do not collapse legitimately independent staged
files. No assertion of actual prior production data loss.

## Independent aggregate

Prior exact 15 patches + D07 two-path follow-up remain immutable. One
additional existing SourcePolicy postimage + one corrected D07 fixture
plan, same 30 final Swift paths and remaining eight fixture plans. 78
inputs pinned by generator, exact prior failed workflow preserved. Prior
first strict app audit code untouched; one actual app/extension/XCTest
compile with 30-path source proxy and semantic generated plist/binary/
SwiftFileList checks. Actual app is a separate owned child even when
independent fixture compile/run fails, once valid source/toolchain.
Nine host groups report PASS/FAIL/BLOCKED; failed compile binary never
executed, ZIP module/setup failure blocks only two EPUB groups, remaining
groups continue. Overall exact marker only all 9 actual PASS + strict
app PASS; any failure remains terminal fail, no native/UI launch.

Each host command in owned new session, wall timeout (300s compile,120s
fixture; ZIP stages bounded), best-effort TERM/KILL only while own leader
still live; no guarantee for separately detached descendants/hard kill.
Per-phase private retained log cap 4MiB, app child 32MiB; oversize/timeout
fails phase; final existing workflow encrypts bounded head/tail diagnostics
only. Separate strict app child has 3600s ceiling preserving existing
inner command limits in normal execution. 150-minute job ceiling shared
free xcode-27 / existing concurrency; no paid runner or dispatch.
Public whitelists only fixed group names/results and safe identity/
capability markers, never raw paths or detailed failures.

## Dormant use / validation

Copy directory as `ci/d07-capability-followup`, commit reviewed source
only; exact generator parent must be latest full commit descendant of
c74c2854dcfa178ec747aff22891efd97efe8e44 and failed workflow
3c618a33adcf21be2199cba5859e5215dbb98fe1. Generate outside checkout,
review one-new-workflow diff and current free queue before authorization:

    python3 -B ci/d07-capability-followup/test_run.py /exact/local/repo -v
    python3 -I -B ci/d07-capability-followup/build_wiring.py --parent <actual-latest-source-commit> --out /fresh/outside/checkout

5/5 offline tests passed: exact synthetic-parent one workflow and bash -n,
actual 30-path source check/prepare/hashes, injected failed compile + ZIP
blocked + later group still executes, actual app-attempt control path
after failure rejects overall, owned process timeout/missing marker fail.
Fault injections are offline mocks, not native successes. Swift/Darwin
capability and app compiler remain pending actual reviewed Mac job.
No branch mutation, push or activation.
