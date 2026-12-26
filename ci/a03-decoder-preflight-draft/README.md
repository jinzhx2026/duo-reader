# Dormant A03 phone-only decoder preflight

Original A03 host compiled its Swift decoder after XCTest with 120-second
timeout. Actual EPUB had that timeout; existing reviewed cancellation/EPUB
preflight helper solved compiler-order exposure (not original encoded PTS).

Imports exact pinned helper and specializes only the SHA256 of the exact
A03 prepared source (01-ltr, 02-rtl, HEVC decoded NV12). Derives a temporary
runner from immutable A03 host run.sh, inserts compile after capture.prepare
and toolchain check but before creation of any simulator, same xcrun
swiftc -O arguments, one bounded 300-second compile, same 420-second decode,
exclusive pts output. Original capture, boot, normal test, cleanup, strict
original gate and receipt sources untouched. Executable, prepared source and
toolchain SHA match pre/post execution. Exact log ordering proves precompile
before new UUID, decoder execution after all four actual arms, strict
cleanup before binder, binder before original gate. No binary reuse.

Persist as ci/a03-decoder-preflight-draft. In a separately reviewed one-time
A03 workflow, pin this directory and ci/cancel-decoder-preflight-draft/decoder.py
and replace only native host invocation:
    python3 -I -B ci/a03-decoder-preflight-draft/preflight.py run-disposable
Fixed phone-only. Keep host/receipt pins and unchanged A03 sealer invocation;
add tests to pretoolchain. Compiler timeout fails before device creation,
and existing encrypted failure-diagnostic semantics apply.

Offline command:
    python3 -B ci/a03-decoder-preflight-draft/test_preflight.py . -v
Uses actual pinned b3ad938 source and actual capture.prepare in temporary
Git checkout; fake compiler and execution only, not actual Swift or UI.
