# Dormant hardened Duo simulator-only read-only CoreDevice stage0

This is **not a physical handset acceptance**. Actual old read-only stage0
run 51948205430 / e0afca390e629f4f83d8b783378697587c75b7c7 was unallocated,
no steps/receipt. Existing fresh alias (source freeze 88650543) is dormant.
No actual installed CoreDevice 27.3 feature, native recording, optical,
physical hinge or UI is claimed. Source reviewed against actual branch
`7c36343c3d39267d6c605fa9ceb74d2f65502483`, tree
`4d33339dd0dbc10c1084f0c51997e6ed6818928c`. Exact old generator/source and
historical D09 fail receipt remain unmodified. No native activation/push.

Concrete old host counterexamples reproduced with synthetic routing:
existing lower-case UUID not equal to uppercase create-returned same UUID,
old host could boot and delete that existing device; old subprocess
capture returned 3MiB stdout before the advertised 2MiB check. New isolated
host derives exact old source (SHA af392... → derived d8fcd0857e87e3eaee77fbabca451fd1bb3a63c64c2823e28a45a0398ab46948),
uses reviewed V2 complete canonical inventory shape/state/unique UUIDs
before creation and again in actual booted exact-device identity, validates
actual sole create result distinct from every existing device regardless
of case, applies only exact fresh UUID cleanup. A duplicate/malformed prior
inventory means no create; duplicate returned UUID means no boot, no cleanup
of unrelated device and unconfirmed creation outcome. No deletion by name.
Preflight and read-only commands use prior reviewed bounded collector
1MiB per stream, strict UTF8, command timeouts; actual boot same commands
bounded (90/180s); V2 strict first shutdown/delete/list absence and neutral
absence recorded separately, no strict positive on command timeout.
Only exact old installed Xcode27.3/27C47, SDK/runtime27.3/24C64, arm64 Darwin,
exact iPhone-Duo/iPhone19,4, exact dedicated sim and actual installed help.
Sole disposable simulator create/boot and exact cleanup are intentional;
no physical device selection, new connection/pair, deployment, app build,
install, UI, actual capture or runtime download. Only original exact read-only
CoreDevice info and help commands. Explicit physicalDeviceEvidence=false.
Even real valid JSON returns schema-review-required; no schema guessing.

Save six files at `ci/duo-devicectl-cap-hardened-draft`; prior original and
fresh-alias paths must remain unactivated; do not run both. Exact current
headroom to oldest previous baseline was ~220 commits, so distinct bounded
512 with 8 commit reserve and exact first-parent distances avoids impending
256 shallow failure without an unbounded fetch. 25 minute ceiling includes
original cumulative command bounds + V2 max280s cleanup + age/fetch; same
free shared serial `xcode-27` group, no new retries or paid runner.

    python3 -I -B ci/duo-devicectl-cap-hardened-draft/generate.py --repo . --parent "$PARENT" > /tmp/duo-stage0-hardened.yml
    python3 -I -B ci/duo-devicectl-cap-hardened-draft/test_generate.py . "$PARENT" -q

Single new `.github/workflows/duo-devicectl-capability-hardened-d09.yml`,
exact trigger `Discover exact fresh Duo simulator CoreDevice capability with strict identity [duo-devicectl-capability-hardened]`.
Use `--verify-head "$ACTIVATION"` for exact one new regular workflow, exact
parent/trigger/bytes. Only after independently choosing one free native slot.

Existing exact D09 fail-only sealer/age pinned release and v3 public
recipient, unique diagnostic ciphertext and stable sender `SEALED <sha>`
marker. Allowed diagnostic `checks.json`, `run.log`, `toolchain.txt` only.
Partial/no host means explicit incomplete/cleanup unconfirmed, no success.
Job intentionally exits failure after valid encrypted diagnostic upload.
After private authentication by existing D09 receiver using actual unique
run/commit/ZIP+cipher digests, use new `diagnostic.py` only on authenticated
private extracted proof with exact manifest (no key in draft):

    python3 -I -B ci/duo-devicectl-cap-hardened-draft/diagnostic.py --authenticated-proof "$PRIVATE" --run "$RUN_ID" --commit "$ACTIVATION"

Independent exact failed diagnostic manifest allowlist/byte hashes/actual
host report and log identity, canonical strict cleanup report, read-only
command admission and same fresh simulator UUID JSON; classifies only
schema-review-required-cleanup-confirmed/unconfirmed or blocked/incomplete.
No physical/device capability pass, no optical/hinge or recording proof;
actual schemas require future manual review. Offline tests include old
source/host synthetic suites, strict V2, new 5 harmless local/synthetic
negative controls, actual shallow pretoolchain with growth and exact scope;
all synthetic rows are checker fixtures only, no actual Mac/device/age/key.
