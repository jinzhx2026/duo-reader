# Dormant exact-parent CoreDevice stage-0 workflow generator

This is only the short fail-closed read-only discovery, not a recorder or any
app/UI evidence. The host requires installed Xcode 27.3 build 27C47 / SDK /
runtime build 24C64 and exact installed help before creating or booting the
sole fresh disposable DuoDevicectlCapability. No download of runtime, app
build, install, UI, active-display guessing or capture. Actual JSON schema
review remains mandatory even if all read-only calls succeed. Stage0 always
exits 2 and the generated job intentionally fails after one ciphertext upload.

The host reuses pinned bounded boot/status/cleanup from ci/start-ab/ab.py,
with preflight help consumed once, read-only port/identity/JSON from the
committed probe, explicit fresh UUID and unique device name, and no retries.
Cleanup logs distinguish no creation, known-device cleanup confirmation
and unknown create/termination failure; do not infer cleanup confirmed if no
validated UUID was returned. Timeout 18min, usual latency much shorter.
No allocation is made by these scripts offline.

Copy this directory as ci/duo-devicectl-cap-workflow-draft and commit it
(with skip CI) separately before generation. At that exact latest parent:

    python3 -B ci/duo-devicectl-cap-workflow-draft/build_wiring.py --parent "$(git rev-parse HEAD)" --out /fresh/wiring
    python3 -B ci/duo-devicectl-cap-workflow-draft/test_wiring.py --parent "$(git rev-parse HEAD)" --wired /fresh/wiring

Only the new generated .github/workflows/duo-devicectl-capability-d09.yml is
eligible for a separately approved one-time workflow activation. Exact
parent SHA and reviewed sources/support, formal product tree, bounded shallow
first-parent baselines (128/256), single added workflow path, first attempt,
public repo/branch, unique exact commit message, existing xcode-27 shared
concurrency retained. Never re-run historical activation or activate when
other higher-priority work is allocated. This generator does not push.

One encrypted age 1.3.1 v3-recipient object.age using pinned public release
and exact existing D09 fail sealer. This is a distinct artifact with only
diagnostic allowlisted checks.json, run.log, toolchain.txt (partial/missing
when preflight fails). No media, private identity material, plaintext archive
or raw Actions logs. Receiver verifies D09 fail receipt under unique run and
commit; read-only completion is never a product pass. If age/tool/input
preflight fails before allocation, no native work begins or device exists;
receipt unavailable rather than falsely reporting a sealed result. A job kill
outside bounded time may prevent cleanup/seal: inspect status rather than
claim results.

Synthetic tests exercise actual host entry logic and failure pack for
successfully blocked, help failure/no boot, failed creation, failed boot,
failed JSON/cleanup routes. Wiring test imports PyYAML locally and performs
the real generated shell's shallow pre-toolchain section only, no Mac tools,
network, capture, activation or remote write.
