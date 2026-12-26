# Dormant cancellation decoder preflight

Authenticated failed run 51921129014 established 1/1 actual native UI test,
true first and second delegate cancellations (second highlight → Deselect All →
Cancel), and no selected/import/storage change. It then failed because the
existing xcrun swiftc decoder compilation exceeded its 120-second timeout.
No native pts file exists. That old receipt stays failed and is not promoted.

This candidate changes only the timing of compilation in the next **fresh**
disposable native invocation. It first applies the already reviewed isolated
cancellation patch and exact postimage gate. Then it adapts the exact existing
D09 bash runner in the throwaway checkout: immediately after the existing
HEVC decoder preparation and Xcode toolchain check, but before simulator
creation or app build, compile the same byte-exact prepared Swift source
with the same xcrun swiftc -O command and one bounded 300-second attempt.
No compiler substitution or fallback. Timeout stops the compiler process
group and fails before new native recording begins. A fresh private temp
folder holds the executable and digest binding; there is no reused binary.

After the unchanged actual UI, callback/storage, recorder and native case
flow succeeds, run that same bound binary once at the original 420-second
decode timeout writing the untouched decoder stdout to a newly exclusively
created pts.txt. Verify source, toolchain and binary before/after decode;
require one compile-before-UI and decode-after-true-return log sequence.
The existing cancellation validator and generic strict original encoded
sample/decoded PTS ledger gate remain mandatory, before sealing. No edits,
resampling, sorting of native output, dropping duplicates, old receipt reuse,
or synthetic success. Only the existing ciphertext allowlist may transfer.

From a verified clean detached disposable checkout with these dormant files,
the exact combined product and prior cancellation package:

    python3 -I -B -m unittest discover -s ci/cancel-decoder-preflight-draft -v
    bash ci/cancel-decoder-preflight-draft/run.sh --combined-hevc-disposable

The calling exact-parent native workflow must pin these new files, all prior
inputs, the original unmodified shared D09 runner and the current v3
recipient; use the same serial native group and known bounded fetch depth.
No formal product or existing shared harness source is committed with this
draft. Linux verification tests the exact textual transformation, digest
and sequence gates, bounded command and failure handling only. Real Mac
compilation, fresh actual UI and strict original frame validation remain
pending and may still fail on native raw PTS quality.
