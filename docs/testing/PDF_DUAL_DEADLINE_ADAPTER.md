# Dormant PDF dual semantic AX deadline adapter: ownership and phase contract

Source review only: exact activation d328cbbf0609bb197a8c92fd629878eb5fb45a71,
ci/pdf-dual-picker-draft/root_ready.py and historical shared
ci/pdf-dual-d09/run.sh, record_phone_layout.py, record_shelf76.py,
start-ab/ab.py, cancel-decoder-preflight-draft/decoder.py; new supervisor
ci/native-deadline-draft/deadline.py. Run 51940123229 cancelled after assignment
without log or receipt. No particular UI, recorder, build or timeout cause
is asserted. This is an admission/ownership design, not a tested native
supervisor, product change, or live workflow.

## Full budget ledger

Use the existing Timeline.admit API at completed, unique source anchors.
Preserve the exact precompiled derived runner SHA d4bb12823b913a315b363afa5c01123a91c321913dfdf9833ba1fbf3a0e44cf7
as preimage. Maintain an independently bounded phase ledger, finite monotonic
clock and order. Check allowance before admitting a phase, never substitute
a shorter timeout for the existing native test/recorder. A suggested reviewed
job cap is 180m, not an asserted provider limit; 120m insufficient for this
conservative worksheet. Example Plan(job=10800, setup_margin=1200, upload=180,
stop=30, cleanup=300, seal=420) gives active=8610 seconds. Anchor timeline at
post-setup only if measured setup duration <=1200s from outer job start;
otherwise refuse native entry. Provider hard cancellation can still remove
all evidence. Admission allowances below are proposed planning numbers, not
measured guarantees or new command deadlines.

| Stage / exact anchor in derived runner | Existing verified wait or source | Proposed admission (s) |
|---|---|---:|
| PREPARE before pdf_dual_d09.py prepare; HEVC capture and observe_return.py prepare; root_ready.py prepare | exact transformations/pins; no new assertions | 120 |
| PRECOMPILE before root_ready.py compile | original swiftc -O source, exact bound toolchain/binary; one 300s helper timeout, its own session | 300 |
| CREATE at PHONE_UDID=$(python3 -B ci/record_phone_layout.py create) | 4 shell calls 25s each + create90 =190; register UUID immediately, no checkpoint that can exit before cleanup trap | 200 |
| DONOR_BUILD immediately before (cd ci/d09/Donor; xcodegen; xcodebuild build) | unbounded xcode commands currently | 600 |
| APP_BUILD before top-level xcodegen and xcodebuild build-for-testing | unbounded xcode commands currently | 900 |
| BOOT before BOOT_D09 heredoc | boot 90 + bootstatus240 + list60 + retry120 + model45 + runtime45 + freshness60 =660 worst | 690 |
| INSTALL before xcrun simctl install "$PHONE_UDID" ...OrbitCourier.app | unbounded today | 180 |
| RECORD before pdf_dual_d09.py record "$1" | 8 initial shell calls x25 (identity/inventory/mapping); 4x650s marker waits (first start, first end, second start, second end); first marker duplicate read immediate; each recorder ready32 + lead/tail .8+.8 + stop40; test wait100; final mapping25; finally75+15. Approx 3162s bounded components; I/O/digest and post-kill wait not hard-bounded. Entire capture transaction indivisible. | 3300 |
| OBSERVE + COLLECT before observe_return.py collect and pdf_dual_d09.py collect | observer app container40; PDF app container query currently unbounded | 120 |
| SUMMARY before xcresulttool get test-results summary | unbounded today; failure diagnostics query18 plus bounded crash report count/bytes | 120 |
| DECODE before root_ready.py decode | exact precompiled decoder binding, 420s original decode | 420 |
| VALIDATE before pdf_dual_d09.py validate-hevc / root_ready.py verify-log, then strict gate in run_disposable | original strict raw table/count/PTS/identity, max 1GiB per movie and bounded evidence; no new original gate | 240 |
| CLEANUP existing Bash EXIT trap, separate reserved phase | 3x60 shutdown/delete/fresh absence query + margin, independent fresh exact UUID absence | 300 |
| SEAL then UPLOAD outer separately reserved workflow phases | failed receipt if actual packable artifacts; age ciphertext only, unchanged sealer | 420 + 180 |

Active proposals total 7190 s; existing unbounded commands remain unbounded
until isolated process ownership/real completion audited. Do not label them
hard-bounded merely because admitted. If actual phase duration exceeds its
admission or the remaining budget cannot fit the **entire** next phase, no
new active work. Retain actual receipts and mark fail/unknown as appropriate.
Do not increase timeout of inner UI or mutate original frame recording
handshakes. PDF 02-import includes both semantic picker waits (225s max
each), actual two fixture imports and four real return/reopen sequences.
Do not lower 650s to fit the outer timeout.

## Ownership / no-detached-child contract

* Use Timeline.admit("active", finite_monotonic, allowance) cooperatively at
  before-command or completed-stage boundaries. Timeline.admit currently does
  not itself validate finite now; adapter must. Preserve strictly ordered
  bounded private checkpoints (entered/completed/failed/denied; no raw stdout).
* Never set no_detached_children=True for the whole PDF wrapper,
  xcodebuild, Xcode/simulator hosting, or recorder on assumptions. Existing
  root_ready.run_disposable launches Bash subprocess; decoder.exact_compile
  explicitly uses start_new_session=True and only its own reviewed 300s
  timeout can safely kill that child group. Outer group cancellation is not
  sufficient to stop it. Actual Xcode/service detachment not audited.
* Recorder host launches XCTest and simctl recordVideo in inherited group.
  Same-group SIGTERM can kill Python finally & recorder before SIGINT/40s
  flush. Never interrupt between start ACK and end ACK just to fit budget.
  Treat RECORD as one capture transaction. Existing post-kill proc.wait()
  is unbounded; XCTest fallback terminate+15 may throw without kill.
  Emergency takeover needs direct-child/process identity and original
  incomplete flag; no pass, no guessed completion. Supervisor stop_owned
  only for independently audited commands that join their own descendants.
* Device creation result validated exact UUID tied to fresh iPhone 17/iOS
  27.3; persist privately once returned; install ordinary EXIT cleanup
  immediately. If creation interrupted before registration, state unknown,
  never not_started. Do not insert an admission rejection between returned
  UUID and trap installation.
* Ordinary runner's EXIT trap owns shutdown/delete/fresh inventory.
  Outer takeover only when normal child exited and cleanup missing or
  unconfirmed, with exact validated fresh UUID; never indiscriminate
  simctl deletion. Independently obtain fresh inventory and require
  deadline.cleanup_state == ABSENCE_CONFIRMED before pass. Bounded
  emergency cleanup remains a separate phase; platform kill may prevent it.
* Wrapper owns original strict gate once, after Bash native success
  including cleanup and exact precompiled decode/binding/real UI marks.
  Outer workflow retains binder and ciphertext seal. Use seal_result
  only with true native completion/reaping, strict original success,
  independently confirmed cleanup and no cancellation. If admission fails
  before proof exists, report actual bounded phase denial, no invented
  receipt. Otherwise preserve reliable partial original files and fail
  manifest; never recreate missing capture/PTS or label completed UI.

## Required offline promotion checks (not run for this design)

Exact generated runner preimage and sole anchor insertions; unchanged native
arguments, observer, four return snapshots, two actual file routes, source
and executable digest, Swift compiler flags, and strict-original gate.
Synthetic monotonic clock admission tests reject inadequate remaining
allowance, unknown phase, invalid clock, duplicate/incorrect markers;
cleanup+seal+upload reserve intact. Fixture must prove that compile child
session cannot simply be claimed owned by outer group; recorder stop/digest
cannot be claimed successful after interruption; unknown creation cannot be
labelled not-started, and false cleanup/native/strict/cancelled never seals
pass. Audit each actual child contract before any run_group use. No code
wired or activated by this design.
