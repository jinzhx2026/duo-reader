# Dormant D10-ARCHIVE-3 one-time structural native workflow

Exact baseline 95ec3533440d8fd68b6b02a990a85b24d90d3f36; review ancestor b3ad938dc1978f110277209fa1833790e3e6681b. Separate workflow/version. Old D10-ARCHIVE-2 generator, wrapper, lifecycle, product/source trees and structural receiver unchanged. Exact old template SHA and old source pins validated; new v3 structural source, review patch and both fixtures pinned. V3 wrapper loads only exact unchanged lifecycle and exact v3 sender with explicit version/kind/case/recipient/failure-only allowlist, no fallback to v2. Status 0 = encrypted structural-native-pass only (visual pending), status 1 = valid encrypted fail only, status 2 = no valid transfer (unexpected/partial ciphertext deleted). No private identity, actual age/native invocation here.

After root commits exact source folders, generate from exact latest parent:
    python3 -B ci/archive-live-workflow-v3-draft/generate.py --repo . --parent <exact40hex>
Emit stdout only. Separate future activation adds exactly .github/workflows/duo-d10-archive-live-structural-v3.yml with message:
    Verify actual D10 Files archive recover structural evidence v3 [duo-d10-archive-live-structural-v3]
Verify with --verify-head <exact-activation-sha>. Old inactive workflow path must remain absent; v3 path already present rejects. New artifact d10-archive-live-structural-v3-RUNID, unique v3 scratch/transfer/fail marker. Existing single free xcode-27 lease, exact attempt=1, depth256, 120m, original native lifecycle/strict one-case/cleanup/sample metadata, age public recipient and ciphertext transfer. Old and v3 offline suites before native. No extra native job/provider timing claim.

Receiver MUST authenticate ciphertext/ZIP and route exact v3 structural.py replay_plain at exact run commit; never invoke v2 parser on v3 receipt or relabel old receipt. Failure-only raw partial state not accepted as completed state. Real tree shape still unknown; unknown shape fails closed; optical review separate. No UI pass, no source push/activation.

Offline test_wiring.py creates isolated source-only commit then exact one-workflow activation in local clone and checks actual depth256 shallow clone, pins/ancestry and v3 source fixtures; no actual CI or encryptor. Wrapper cases use mocked synthetic header only, not actual ciphertext/receipt.
