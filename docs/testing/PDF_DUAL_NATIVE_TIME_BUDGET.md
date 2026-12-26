# Dormant PDF dual native time-budget worksheet

Scope: exact semantic dual-PDF activation d328cbbf and current public standard
GitHub-hosted xcode-27. No new native task, product or workflow change. Native
dual A/B state isolation must remain one case, one app/session, one fresh
simulator, two real Files imports, four actual return/reopen windows, original
HEVC captures and strict native/encoded sample gate. Splitting A/B into
independent jobs would not establish the intended interference test.

## Actual observed phase timing (seconds)

Retrieved GitHub published **safe status marker timestamps only** from seven
allocated completed historical jobs, subtracting consecutive timestamps.
Verify start is the exact group "Run set +x"; candidate, toolchain, runtime
and SEALED/SEAL status timestamps are visible, but actual private native
subphases are deliberately absent from public logs. "Runtime→sealed" includes
encryptor, preparation/build/boot/UI, decode **if reached**, cleanup and seal;
it cannot be decomposed from public logs. Upload is upload-step start to first
successful finalized/uploaded status. Rounded to 0.1s, not performance SLAs.

| Run (job identifier) | Actual scope / outcome | Verify→candidate | Candidate→toolchain | Toolchain→runtime | Runtime→sealed | Verify→seal | Upload |
|---|---|---:|---:|---:|---:|---:|---:|
| [51909669528](https://github.com/jinzhx2026/duo-reader/actions/runs/51909669528/job/160491783451) | Dual PDF partial, B return AX failure; encrypted FAIL | 7.4 | 49.3 | 211.4 | 910.9 | 1179.0 | 3.0 |
| [51935266535](https://github.com/jinzhx2026/duo-reader/actions/runs/51935266535/job/160573247415) | Dual PDF partial, second picker failure; encrypted FAIL | 8.4 | 40.7 | 311.6 | 706.3 | 1067.0 | 3.4 |
| [51937457741](https://github.com/jinzhx2026/duo-reader/actions/runs/51937457741/job/160580170859) | EPUB precompiled, native UI passed, duplicate encoded PTS; encrypted FAIL | 8.1 | 41.2 | 124.6 | 788.8 | 962.7 | 5.5 |
| [51921129014](https://github.com/jinzhx2026/duo-reader/actions/runs/51921129014/job/160528355334) | Two genuine cancels UI passed, decoder compile timeout; encrypted FAIL | 6.9 | 37.9 | 148.2 | 984.2 | 1177.1 | 3.2 |
| [51902245237](https://github.com/jinzhx2026/duo-reader/actions/runs/51902245237/job/160468172653) | DOCX positive, independently strict original ledger passed | 5.9 | 34.9 | 140.7 | 826.9 | 1008.5 | 3.4 |
| [51900017492](https://github.com/jinzhx2026/duo-reader/actions/runs/51900017492/job/160461085599) | TXT positive, independently strict original ledger passed | 6.4 | 39.9 | 121.0 | 832.4 | 999.7 | 3.7 |
| [51864868081](https://github.com/jinzhx2026/duo-reader/actions/runs/51864868081/job/160348120088) | Single PDF partial, real import and first-page reading, Stepper failure | 6.1 | 39.0 | 112.8 | 969.4 | 1127.4 | 4.6 |

Observed Verify totals ~16.0–19.7 min, but NO completed full dual PDF positive
case; this sample does not estimate its successful full-path time or guarantee
future host speed. Historical receipt metadata in HANDOFF_TAKEOVER_273.md:
dual first case original clip durations 29.941667 + 421.223333 = 451.165s;
second case 29.656667 + 226.323333 = 255.980s; these are media durations,
not full native wall-clock or performance measurements. Empty-device success
[51804553207](https://github.com/jinzhx2026/duo-reader/actions/runs/51804553207)
measured runtime install ~200s, boot 6.2s, bootstatus 120.2s, enumeration
34.2s, and actual cleanup succeeded; no app/UI was entered. Historical
single PDF 51862502494 measured ~50.26s inventory dismissal to actual
Browse tap despite old 45s shared picker window. Existing picker/XCTest
timeouts are not promises that each XCTest call returns exactly at that time.

Latest [51940123229](https://github.com/jinzhx2026/duo-reader/actions/runs/51940123229/job/160588547338):
allocated setup passed; Verify and encrypt was in progress for a long time;
terminal cancelled, transfer/preserve never completed, no artifact or usable
job log. No native UI outcome or cleanup confirmed; cancellation cause not
proved. Local project currently has handoff metadata but not extracted native
receipts; no private key accessed. No fabricated phase durations.

## Exact source limits vs unknown allowances

From the pinned activation d328cbbf, ci/pdf-dual-d09/run.sh,
ci/pdf-dual-picker-draft/root_ready.py, ci/record_phone_layout.py,
ci/record_shelf76.py, ci/start-ab/ab.py, ci/compile_inner_ticks.py.
These are specified command/wait ceilings, not observed durations nor a
guaranteed hard upper bound; process scheduling and unbounded waits remain.

| Phase | Existing specified allowance (s) | Status / note |
|---|---:|---|
| Git clone/input/offline/candidate | unbounded | Public observed 5.9–8.4s; no source max |
| Toolchain/Xcode/Metal | unbounded | Public aggregate 34.9–49.3s; possible unbounded Metal download; XcodeGen fetch separately curl max90 |
| Runtime availability/download/recheck | 75+540+75 = 690 | Observed aggregate 112.8–311.6s |
| Age download | 90 | No standalone elapsed marker; install/verify unbounded |
| Exact Swift decoder precompile | 300 | Earlier 120s timed out; unchanged xcrun swiftc -O and exact final source/toolchain |
| Simulator create | 4×25 + 90 = 190 | Independent host call bounds from phone_layout |
| Donor/app XcodeGen and build | unbounded | No standalone measured marker |
| Boot and identity (retry-list) | 90+240+60+120+45+45+60 = 660 | Keep full existing retry and freshness identity |
| Simulator install | unbounded | No standalone measured marker |
| Two-clip recorder plus XCTest | ~3162.2 nominal | 8×25 shell lookups, first start/first end/second start/second end four meaningful ×650, 2×(32+.8+.8+40), final test wait100 plus finally75+15, final mapping25. Duplicate first-start check normally immediate; unbounded post-kill wait may still occur. Includes semantic picker 225 each and all actual read/return assertions, not additional duplicate allotment |
| Passive AX container query | 40 | Other collect/app-container/xcresult calls unbounded |
| Native final decoder | 420 | Exact precompiled executable; never rewrite raw PTS |
| Strict original sample gate | unbounded time | Bounded input sizes, no wall-time maximum; must run before pass seal |
| Cleanup exact new simulator | 3×60 = 180 | Shutdown/delete/confirm absence; keep independent proof |
| Seal/move artifact | unbounded time | Existing D09 allowlisted ciphertext only; seal alone not timed |
| Upload | unbounded by source step | Observed 3.0–5.5s; reserve regardless |

Known **active allowances** subtotal 690+90+90+300+190+660+3162.2+40+420
= 5642.2s (94m02), before still-unbounded phases, termination, cleanup/seal/upload.
With stated cleanup ~97m02. This expanded subtotal is not an exact total max;
one cannot promise bounded completion under the current implementation.
Even the simpler core runtime+compile+boot+four handshakes+decode subtotal
4670s (77m50) exceeds configured 60m. Never shorten genuine UI, recorder,
cleanup or exact decoder gates to force 60m.

## Provider and proposed fit method

Official, current GitHub docs:
- [Standard runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners):
  xcode-27 is a listed standard macOS ARM64/M1 3CPU/7GB public runner; standard
  public-repository runner use is free. No login/purchase/xlarge needed here.
- [Actions limits](https://docs.github.com/en/actions/reference/limits):
  all GitHub-hosted job execution limit is six hours, not 60m. Mac demand can
  lengthen allocation. No provider guarantee for this particular run.
- [Workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax):
  job timeout is separately configurable, still bounded by provider limit.

A future **new** exact-parent activation can retain free xcode-27 and the
single same-session test. First add bounded coarse phase start/end status
and elapsed-only telemetry (no raw content), review actual platform behavior,
bound previously unbounded commands, then choose a new full budget by
admission calculation rather than blind timeout inflation. 150–180 minute
candidate envelope is within documented provider limit, not yet an activated
recommendation. Illustrative only: 180m outer − setup margin 5m − upload 5m
− three stop reserves 1m each − verified cleanup 4m − seal 4m = 159m active.
Subtract known active subtotal 94m02 leaves about 64m58 for reviewed
previously unbounded phases. Do not invent build/Metal/install maxima; if
reviewed sum does not fit, choose another permitted envelope or re-architect
non-UI prerequisites while preserving single native session.

Use dormant native-deadline-draft and pending exact adapter contract to
enforce absolute monotonic deadlines, phase admission requiring full existing
allowance, explicit nested process-group ownership, bounded cancellation,
independently confirmed exact UUID cleanup, then strict original gate and
ciphertext-only sealed receipt. Keep upload as separately observable step,
shared serial native group and current recipient. Hard provider kill may
still prevent cleanup/seal/upload. Failure/absence of artifact remains
unknown for native UI, not proof of product failure. No change/push here.
