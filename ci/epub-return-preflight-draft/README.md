# Disposable EPUB stage-readiness and decoder-preflight follow-up

Run 51932303080 had actual 1/1 iPhone17 iOS27.3 XCTest, real import callback,
original bytes/catalog, nonzero persisted and restored anchor, actual normal
inventory tap and no-scroll paragraph 15. It remains a failed complete
receipt: Swift decoder compilation timed out at 120 seconds after UI; no native pts. Independent raw audit also found one duplicate original encoded PTS (tick 97412 at 1/600) in the second HEVC clip. Both failure conditions remain; the compile-first draft addresses only the technical compiler timing, not original recorder timestamp quality.

Sanitized timing comparison: management AX target reported enabled 0468.194,
before jacket seated 0469.615 and inner controls enabled 0472.610. Outer
navigation host and inner controls gate are independent. Both actual
management frames were valid. Later exact adjacent shelf controls were
observed and original hit/tap succeeded. This supports only a stage-aware
test synchronization hypothesis; existence/enabled/frame alone does not
establish control readiness. The heavy observer may itself affect timing;
no proof of a product defect's root cause or its resolution. Prior native
51890596795 and 51894122248 invalid-hit results remain real failures.

This draft uses the exact already-reviewed isolated EPUB restoration
candidate, ordinary passive import/anchor markers, no independent
D09ReturnAX observer, no AX launch flag, no app geometry or tree observer,
no structural shelf or other product candidate. The copied XCTest alone
adds a single bounded stage assertion after normal close, before existing
normal ready()/isHittable and tap. It requires the actual close and final
reader ink removed, foreground app, unique actual imported title in a
volume-* button and hall-levels and management button, those controls
enabled, valid management frame within the app. No inventory overlay. Uses
one shared original 60-second existence budget followed by unchanged
15-second isHittable condition and normal tap; no new sleeps, coordinates,
extra attempts, hard-coded frame or skipped paragraph assertion.
If adjacent controls never restore or original isHittable/tap still fails,
fail the native test. This is not a workaround that pretends a failed
system tap succeeded; it is a stricter native case synchronization.
Success will not establish VoiceOver/physical finger or the prior AX
root cause. Consider product candidates only conditional on further data.

The exact EPUB HEVC-prepared Swift decoder SHA is
8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5,
identical to the existing cancellation decoder preflight. Reuse its
pinned compile, source/toolchain/binary binding and same executable.
One bounded 300s xcrun swiftc -O compile before simulator creation/app
build, private fresh executable, unchanged 420s decode of original videos
after actual UI completes. No replacement compiler, retiming, deduplication,
old binary, old video, or old receipt promotion. The EPUB-specific verify
requires exactly one compile before real entry, original spine/order/
close/new stage/reopen sequence, exact second actual paragraph 15 and
restored state, same bound executable after that, and the original EPUB
validator plus mandatory generic exact EPUB original encoded ledger.
The generic strict gate runs once in this wrapper before external seal;
a new exact activation should not duplicate it externally.

Copy only preflight.py, test_preflight.py and this README into dormant
ci/epub-return-preflight-draft in a non-activation commit. review-test.swift
and review-runner.sh are review-only deterministic output copies, NOT
additional product/test files or repository inputs. Shared original
ci/epub-d09/run.sh and ci/epub-d09/EPUBRootTests.swift remain unchanged.
For a new exact disposable native workflow after all gates/clean checkout:

    python3 -I -B -m unittest discover -s ci/epub-return-preflight-draft -v
    python3 -I -B ci/epub-return-preflight-draft/preflight.py run-disposable

The native workflow must additionally preserve historical preflight/toolchain,
input pins, first-attempt/serial/exact-parent/one workflow gate, strict
original gate and unchanged encryption. Pin this new draft, existing
cancellation helper/test, shared runner/test and all existing EPUB support.
Do not use the historical observer workflow to activate this altered test.

Offline: 4 new tests pass (actual original disposable prepare, exact output
hashes, old assertions/normal tap/coordinates unchanged, one-stage budget,
Bash and decoder binding/order adversarial fixtures) + 6 existing decoder
preflight tests pass. Review Swift test output SHA
9cc47ed5e9b15e4e256e4baf7744b1a8ab11b17b73cf8a4c80f4ad14feca26ef;
runner SHA bd1d389b4786447ab03892a37301b226e744570087ef9acad03cccd8ffab17c3.
No actual Mac compile/UI or private media access performed.
