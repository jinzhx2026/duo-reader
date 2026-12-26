# Dormant second-batch strict Mac compile activation package

No remote action, product merge, simulator/app/UI launch or native compile
during preparation. First actual strict Mac audit run 51969990602 succeeded
with authenticated receipt (root independently verified); this separate
run compiles the second 30-path candidate only after that success. Source
input base is exact 816e5a55be785d58fbbc37e69ed9b46c3b039bc6 plus reviewed
descendants with formal source unchanged. Second-batch manifest/checker
are unchanged and exact-pinned from ci/second-batch-compile-draft.

Copy this directory as `ci/second-batch-run-draft` into the reviewed
development branch as a dormant source-only commit. The generator must
be rebound to that actual latest complete parent. It rejects source drift,
existing workflow, non-full ref, shallow generator checkout, ancestor
mismatch, formal product drift, and depth256 insufficiency. It writes
exactly one new workflow outside checkout. It never creates a commit or
runs any job.

    python3 -B ci/second-batch-run-draft/test_wiring.py /exact/local/duo-reader -v
    python3 -I -B ci/second-batch-run-draft/build_wiring.py --parent <exact-latest-source-commit> --out /fresh/outside/checkout

Activate only after reviewing generated workflow, exact one-new-file diff
and no other running shared native job, via root-owned branch lease.
Exact commit message is printed by generator. Workflow is a first-attempt
push trigger on existing public dev branch, no dispatch/PR, permissions
{}, xcode-27 shared free group duo-d09-root-273, no concurrent cancel. It
uses depth256 and exact ancestor counts, 70 explicit hash inputs, one
new workflow diff, current reviewed age recipient, immutable artifact
action, private bounded encrypted diagnostics only, and terminal result
guard. 150-minute job ceiling accommodates nine separately bounded Mac
fixture compiles/runs + ZIP module + unchanged existing app compile
setup/build, without reducing intended phase budgets; provider scheduling
or hard-kill recovery not guaranteed. No paid/other provider.

## Run contract

- Source-only check reconstructs exact 15 patches, 30 initial/final paths,
  49 pinned fixture files, exact extracted RegionRules and 19 synthetic
  EPUB byte hashes. Actual prepare requires exact clean detached activation
  checkout, writes only pinned paths and verifies full tracked + untracked
  source set. No formal branch writes.
- On actual arm64 Mac verify USER/LOGNAME effective account, no inherited
  CI tokens, Xcode 27.3 / 27C47, exact iPhoneSimulator SDK 27.3 and Mac SDK.
  Nine distinct host Swift compile/execution plans come from pinned
  manifest; verify per-binary success marker exactly once with exit 0.
  Real parser checks use existing exact ZIPFoundation 0.9.19 source commit,
  isolated local synthetic EPUBs. F03 uses actual final worker/index
  paired with synthetic TXT adapter. E06 presentation pure-only, not app
  integration. No model inference, real download, native gestures or UI.
- Existing proved final-audit compiler and audit modules remain byte-exact.
  Reuse them unchanged; a process-local GateProxy replaces only
  reconstruct/assert_prepared for 30 paths, verifies full before and
  after source set, and reuses strict two semantic generated plist
  checks, unchanged pre/post raw hashes, product binaries and all
  candidate SwiftFileList inputs. Prior account/Metal/XcodeGen setup and
  one real app+extension+XCTest compile are reused; no test action/launch.
  Previous raw plist hashes in actual first audit are Reader
  eb93629964ec94edc29b1df5ac8f8b66aa31548703eab5dc6b616599dd0fabb4,
  Share d467bbf928863876c990eb66d9fa4598846aad35137852ab3459ddd8e94e19a2.
  Preserve semantic audit and current-build before/after bytes rather
  than inventing a new compiler success criterion.
- Exact terminal marker SECOND_BATCH_FIXTURES_AND_STRICT_COMPILE_ONLY OK
  printed only after nine fixture checks and reused full compiler audit
  returns. Existing first compiler's old marker remains private, not
  accepted as second outcome.

## Offline validation performed

Two tests passed in fresh detached clone from exact 816e5a55, including
real source check and prepare, all 30 SHA256 outputs, repeated prepare
rejection, exact one-file workflow generator and shell `bash -n`, repeated
generator output rejection. Independent synthetic generated plist mock
uses actual original strict audit through new proxy; accepted exact 30
paths+2 plists, rejected unwanted source and unexpected plist semantic key,
checked same generated hashes before/after. Mock invokes no Xcode/Swift
tool and is not actual compilation evidence; true host, app and XCTest
compile remain pending live reviewed job. Exact parent in synthetic local
test differs from future activation parent; generator recomputes parent,
ancestry counts and allowed input hashes each actual invocation.
