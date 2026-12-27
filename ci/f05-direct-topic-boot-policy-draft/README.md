# F05 direct seeded pre-phone phase diagnosis and same-UUID boot readiness

Actual F05-DIRECT-1 run 52035007041 failed before actual phone/record/UI:
authenticated lifecycle-incomplete TimeoutExpired, precompiled decoder,
build/generated/binary pins present, only created lifecycle event,
same UUID cleanup confirmed. This establishes the failure boundary,
not bootstatus specifically. Original F05 lifecycle had a compound
unmarked pre-phone block: inventory, boot90, bootstatus240, postboot
inventory, listapps60, install120, model/runtime/container preflight,
display/phone. No product/UI or original media conclusion.

Exact actual failed activation ebebb89d2495f2d0f2f57829ce53d0ff07421347 /
051ab94fa0d78640dbf092d0119c18e27d5c61d5; old receiver source SHA
11b0e7007f98233e49a9e259403d37a1598e3a03546248b5d1b8b467d0f4f649;
old native runner SHA
276a22617a045f906acc5cb35b56e01d96710016314e4a5637884c45fde63ec4;
actual derived old lifecycle SHA b08065aba938ed2b084875cfa75757e57e5b406261404a1988d0972bd20c8628.
Derived F05 lifecycle SHA
121a5e3810c85526f4c15c0b56a591c01c1cb4790a3ef81deab91dc6a3a1752a,
replaces exactly that postbuild/pre-phone block only and preserves all
three live locals native/display/phone for later structural gate. All other build,
case, nine checkpoint, seeded state, actual decoder, original strict
gate, same UUID cleanup and lifecycle event sequence unchanged.

Private fsynced 0600 bounded canonical JSONL `prephone-phases.jsonl`
(policy F05-DIRECT-PREPHONE-1): same owned fresh UUID, expected case/name,
each fixed begin/end, limit if directly bounded, wall/monotonic duration,
observed timeout or actual exit code, and owned status group outcome.
No raw command/argv/stdout/stderr or exception message. Stage labels:
inventory-preboot / boot-command / bootstatus / optional bootstatus-retry /
inventory-postboot / listapps-fresh / install / native-init /
native-preflight / display-enumerate / display-panel / phone-publish /
ready. Composite native-init/preflight retain existing exact inner
commands and 20-second waits, report their top-level stage rather than
invent a subcommand identity. No enlarged install, inventory, listapps,
native or UI wait; no new device/reboot/erase or other retry.

The exact previously reviewed EPUB owned status helper is reused,
pinned source and freeze 4684cd2a7122c6645ff08d50972e7b9168a79f4e /
c04b3af57a4716087ab9f4cc39eca9bba4aea5cd. Only upon actual initial boot
success, first same-UUID 240s real bootstatus timeout and owned process
group killed/reaped/confirmed absent, one further actual same-UUID
bootstatus -b 180s. Timeout during cleanup/reap is not eligible;
nonzero, cancellation, unconfirmed group, second timeout or any
other phase error stops. No fallback to Booted/list alone. Direct first
success also valid and marked no retry. Exact old subsequent model,
runtime, data root, app/binary, fixture absence and integrated display
checks remain required. No hard provider/scheduling deadline guarantee.

Independent `verify(raw,life,phone,positive=True)` requires actual
canonical ordered complete phase journal, same created phone UUID/name,
direct/eligible retry rules, measured times, and ready before actual
record request. Red prefix replay `positive=False` classifies only
the last observed terminal/incomplete phase, or pre-phone complete if
ready observed before a later failure, no semantic/UI success. Partial
prefix of successful stages does not invent failure in the next one.
Missing journal means no new phase evidence (possible pre-build
failure); do not relabel old failure or supply a synthetic marker.
Future distinct new receipt must allow raw phase journal in its
failure inventory and make it mandatory on positive; independently
replay and bind correct source, raw journal and phone identity;
old V1 success/failure must stay distinct. This source package by itself
does not produce any receipt or activate a native workflow.

Offline exact source and synthetic phase tests:
    python3 -B ci/f05-direct-topic-boot-policy-draft/test_policy.py . <exact-ref> -v
Tests include exact actual old/new lifecycle source, unchanged prefix/
suffix, actual previously pinned helper's isolated ordinary sleep
timeout/process-group cleanup, mocked direct and same-UUID 240→180
case, actual phase-report generation and independent replay, exact red
phase distinctions and negative retry admission/forged/wrong UUID/
timing/partial markers. No real simulator commands, actual artifact,
private identity, push or native activation.
