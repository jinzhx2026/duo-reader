# Dormant Duo CoreDevice capability discovery

This is intentionally **stage 0 only**. The Linux authoring host cannot inspect
installed Xcode 27.3 help or authentic 27.3 JSON. Published firsthand reports
establish that the command and boot-scoped display UUIDs existed on 27.1, but
not the complete 27.3 schema, exact cross-API identifier correspondence, or
capture start/stop clock semantics. **No recorder is launched by this draft.**
No UI, media, hinge or product evidence claim, even on successful discovery.
Exit 2 is intentional. No worktree/formal product changes, workflow activation,
Mac invocation, or new third-party dependency.

## Read-only stage, exact disposable simulator only

On a future explicitly authorized Apple Silicon Mac with Xcode 27.3 build
27C47 and simulator SDK 27.3, create/boot a new disposable iPhone Duo named
DuoDevicectlCapability on runtime 27.3 build 24C64. Do not select a real
device or use any existing project/device. Existing ci/duo-files-d09
bounded inventory/boot/cleanup practice may be reused; this script itself
does not create/boot/change/delete anything. Pass the exact fresh uppercase
UDID you created; do not choose booted/first device/active fallback. Run
from dedicated fresh scratch workdir (not a historical receipt folder):

    umask 077
    python3 -I -B /exact/checkout/ci/duo-devicectl-cap-probe-draft/probe.py \
      --udid "$FRESH_UDID" --out citation-proof
    # expects exit 2: reports capability-only blocked

Required installed flags are tested before all device queries. The exact
installed toolchain, native simctl runtime/device/model, LCD port ID and
geometry, and explicit CoreDevice details/display responses are recorded in
private citation-proof/run.log with each command's exact stdout/stderr and
return code. Each CoreDevice info command uses an explicit fresh absolute
--json-output file in a distinct private temporary directory outside the
receipt. No stdout JSON assumption, preexisting file, link, alternate path,
or retry. Read bounded regular single-link JSON only after command succeeds;
its exact content is retained only in private run.log. Temporary directory
and JSON file are deleted before seal. JSON rejects duplicate keys,
nonfinite constants and oversized objects. Queries are bounded and not retried; the script does not infer a
schema merely because data is parseable. Even if all succeed it reports
schema-review-required. If help or a command does not work, stop. Retain
actual diagnostic receipt; do not guess aliases or another CLI.

### Private receipt delivery (future approved orchestrator only)

Reuse existing D09 v3 public recipient and pinned age 1.3.1 provision from
the exact prior workflow, no secrets or private key required. Use a private
citation-proof root and existing ci/d09/seal.py fail allowlist (run.log,
toolchain.txt, checks.json only; all other D09 files missing by design).
Never call seal pass. Guard against extra/foreign files before sealing;
assign unique diagnostic run/commit and artifact name, not an old
same-case receipt. Redirect raw CLI output to private log (already done
by script), upload exactly one ciphertext, no plaintext archive or raw
diagnostics to Actions console/artifact. Example after stage 0, with
pinned age executable already provisioned and exact public recipient:

    set -o pipefail
    test "$(find citation-proof -type f | wc -l | tr -d ' ')" = 3
    python3 -I -B /exact/checkout/ci/d09/seal.py fail "$GITHUB_RUN_ID" "$GITHUB_SHA" \
      | "$PINNED_AGE" --encrypt --recipient "$CURRENT_D09_V3_PUBLIC_RECIPIENT" -o "$FRESH_CIPHER"
    test -s "$FRESH_CIPHER" && test -f "$FRESH_CIPHER" && test ! -L "$FRESH_CIPHER"
    # Upload ciphertext only, verify checksum and receiver-side failed receipt.

A shell exit before citation-proof creation means no diagnostic file, not
success; if partial diagnostics exist retain only regular approved files,
seal fail if available and report missing evidence. Fresh device cleanup
must be confirmed independently. This draft does not activate a workflow,
install age, invoke a capture or transfer files.

## Stage 1, only after reviewing actual stage-0 receipt

1. Review authentic 27.3 JSON schema, strict exact boot UUID/device type/
   simulated model/OS version/build association. Verify LCD 1398×2034
   active uniquely, LCD-1 inactive if present, distinct UUIDs. Cross-check
   raw native simctl LCD port index/Screen ID/geometry. Require explicit
   unique correspondence, not a coincidentally sized active display.
   Existing simctl enumeration uses numeric Screen ID; CoreDevice unique
   ID is boot-scoped. Do not assume numeric ID equals UUID. Reject extra
   ambiguous displays, stale IDs, unknown schema. Repeat mapping around
   recording and native hinge markers.
2. Prepare disposable UI test/app only after stage 0, no product mutation.
   Use real XCUIDevice.shared.hinge under native simulator compile flag
   (existing D09 true native XCUIHinge); assert angle 0 and actual cover
   app frame 466×678 before/after. Genuine synthetic app displays full-window
   changing colored panels with unique visible counter labels at moderate
   rate, no overlays injected into recording. Verify fresh XCTest case/UUID
   and genuine screen activity. Synthetic capability, not Files/reader pass.
3. Only exact installed help-confirmed supported options (syntax from
   firsthand 27.1 reports):

       xcrun devicectl device capture screen-record --device "$UDID" \
        --display-unique-id "$LCD_UUID" --destination "$FRESH_MP4" \
        --codec h264 --mask-policy ignored --duration 25

   Fresh explicit H264 original; no retry/fallback/concurrent recorder/
   mutation/repair. A 25s sustained activity test during recording with
   start/finalization timings and native logs retained. Require supported
   duration and reasonable total timeout; do not infer readiness merely from
   process spawn/file appearance. Timeout or unsupported exit code fails.
4. Validate untouched fresh regular single-link MP4, exact H264 AVC1/AVC3,
   native raw 1398×2034, finite duration, >=2 actual frames, genuine visible
   color/counter activity. Existing strict ci/original_sample_table.py must
   verify original tables and exact all native AVFoundation decoded rows;
   reject fragmented MP4, duplicate/non-increasing PTS, raw/decoded
   discrepancies, invalid edits, extra/missing data. Require H264 separately
   (generic hevc=False accepts either codec). Native AVFoundation reader
   should use original pixel buffers, record every PTS/count/geometry in
   order, reject unreadable/partial decode. Independently use original
   ffprobe per-frame PTS and dimensions, exact count and source timescale/
   ticks against ledger, and full FFmpeg pixel decode with -xerror
   -err_detect explode -fps_mode passthrough -f null - (read-only, no
   output media); require unchanged SHA-256 before/after. Explicitly reject
   silent dropped frame, duplicate sample, sizing or capture provenance
   issue. Human review original synthetic activity and endpoint sequence
   privately. Seal distinct diagnostic kind with original media+native/
   independent ledger+actual identity/metadata+hashes. Existing D09 two
   clip schema does not cover this one-file synthetic experiment; add
   separately allowlisted verifier when schema actually known. Do not
   misname video or reuse old D09 pass.
5. Even clean short capability does not establish uninterrupted exact
   export/import capture in later genuine case. Documented duration only
   provides auto-stop; no reliable native first-frame acknowledgement,
   clock origin or variable-length event-driven finalization found.
   Require documented or actually observed/tested capture readiness, event
   handshake and normal finalize semantics, with strict same-case time
   brackets, before a separate actual Files proof. Until then do not
   schedule another full closed case; separate native hinge transition
   proof remains independently valuable.

## Sources and tests

- Apple: [Device Hub/devicectl](https://developer.apple.com/videos/play/wwdc2026/260/)
  general official CLI tooling, no recording clock contract.
- Firsthand Xcode 27.1 [Duo LCD and capture findings](https://foldhunt.com/guides/everything-your-agent-needs-for-iphone-duo/):
  two displays, boot-varying UUIDs, explicit display, raw framebuffer capture,
  one-device recorder lock. Not 27.3 verification.
- Firsthand [CoreDevice capture options](https://github.com/rplayai/rplayhub/blob/main/doc/COREDEVICE-SCREEN-STREAMING.md)
  including MP4 extension, capability errors, no proof of distinct backend.
- Primary [AXe developer issue #74](https://github.com/cameroncooke/AXe/issues/74)
  reports JSON active and uniqueId fields; complete shape not established.

Run python3 -B -m unittest -v in draft directory. All tests use synthetic
inventories/JSON/commands, not native runtime. No private files accessed.
