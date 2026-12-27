# A03 normal-launch distinct private receipt and bounded native prerequisites

Exact sender freeze 81d506984b426e250ade17b8f66009670529dbd4 /
tree528742d346cf43c781a65ebe6810df1d4b8b15e4. No formal merge or prior
synthetic A03 route. One normal default launch, exact one native UI
case, one original HEVC recording only, five read-only sample Data
checkpoints. Normal structural receipt A03-NORMAL-1 (kind
ordinary-phone-normal-anchor-original-structural). Visual review and
formal integration remain separate.

Source setup uses exact active Xcode27.3/27C47 + simulator SDK27.3
on ARM64; exact full runtime inventory version27.3/build24C64, one
official platform download only if exact unavailable/missing; exact
Metal V5 derived missing-component classifier, including observed
repeated stderr prefix, one bounded official Metal component install
only on verified known missing pattern and actual re-probe ready.
Exact reviewed XcodeGen2.46.0 distribution source & ZIP digest and
actual version. Each raw setup command row is bounded and independently
replayed on success; setup failure is separately retained privately.
No generic error retry, platform downgrade, or guessed runtime.

One private sender streams exact allowlisted evidence directly from
the reviewed native gate through the existing pinned bounded pipe to
the approved recipient's age encryption. Strict canonical tar bounds
and independently verified SHA256 for each exact member, 500MiB
aggregate raw, 512MiB ciphertext cap, one ciphertext, no plaintext
archive on disk. No full preferences, app container, unrelated
originals, xcresult or build-tree archive. The unmodified original
is streamed, not decoded/reencoded by receipt. Structural positive
requires lifecycle.evaluate + complete strict allowlist + setup replay,
and another independent semantic replay after streaming. Actual failure
cannot be promoted, even if partial evidence later looks sufficient.
Failure-only packet retains allowlisted safe available diagnostics
prioritized ahead of the large original; omitted/missing members listed.
Nonregular, link, unsafe, extra, oversized or modified files never
become accepted proof. The separate authenticated receiver must use
the exact run/commit and replay positive source, compiler, original,
and checkpoint gates; fail stays fail, no semantic or optical claim.

Source tests:
    umask 077
    env -u PYTHONPATH python3 -B ci/a03-normal-receipt-draft/test_receipt.py "$PWD" "$(git rev-parse HEAD)" -q
Optional ephemeral synthetic AGE roundtrip (CI only with the exact
official pinned age/keygen binary, no real recipient identity key):
    A03_TEST_AGE=/path/to/age A03_TEST_AGE_KEYGEN=/path/to/age-keygen python3 -B ci/a03-normal-receipt-draft/test_receipt.py "$PWD" "$(git rev-parse HEAD)" -q

Future explicit one serial CI invocation (no activation in this package):
    python3 -B ci/a03-normal-receipt-draft/run.py --repo "$PWD" --scratch "$PRIVATE" --cipher "$TRANSFER/object.age" --age "$AGE" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA"
Exit 0 source-bound structural, 1 encrypted actual failure, 2 no
artifact. Only ciphertext upload, original visual review pending.
