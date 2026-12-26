# Dormant exact-parent fresh cancellation with decoder preflight activation

Commit only the reviewed cancel-decoder-preflight-draft and this generator
directory in a [skip ci] commit. The formal app, previous cancellation
package and shared D09 committed harness stay unchanged. From the exact
intended clean parent commit:

    parent=$(git rev-parse HEAD)
    out=$(mktemp -d)
    python3 -B ci/cancel-decoder-workflow-draft/build_wiring.py --parent "$parent" --out "$out"
    python3 -B ci/cancel-decoder-workflow-draft/test_wiring.py --parent "$parent" --wired "$out"

After verified offline checks and authorized activation, copy only
.github/workflows/duo-cancel-decoder-preflight-d09.yml and commit with:

    Verify fresh double cancellation with precompiled exact HEVC decoder [duo-cancel-decoder-preflight]

Distinct single-workflow-only activation, exact parent/single commit parent,
public repository/branch and attempt 1, formal combined product tree and
all prior reviewed support/donor/fixture/hash pins. Uses the shared serial
free native xcode-27 group, bounded fetch depth 256 and explicit combined-base
ancestry gate. A real local shallow fetch at depth 256 runs the exact generated
pre-toolchain checks; depth 64 misses this fixed base. The offline tests also
apply the isolated cancellation patch and exact runner adaptation in a
throwaway checkout and verify the actual prepared HEVC decoder source hash.

This is a new fresh test, not a promotion of old failed evidence. Actual
highlight → Deselect All → Cancel and both genuine callbacks are still
required, with no Open or import. Same exact HEVC source is compiled once
before simulator creation; exact decoder/binary binding and ordered log
proof are required after real UI return and before strict original encoded
sample/PTS validation. No native sample repair or substitution. Only a passed
new native runner plus all strict gates can produce result=pass. Same approved
v3 recipient and unchanged D09-1 ciphertext allowlist, one artifact
d09-cancel-decoder-preflight-RUN_ID. No raw video, run log or XCResult is public.
Independent evidence review remains mandatory. No native or remote action is
performed by the generator.
