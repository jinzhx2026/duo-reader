# D10 V6 actual callback stream workflow (dormant)

New diagnostic route only, not a claim of native acceptance. Actual V5
activation `f3203e5861106c1a91ec063e1dbfe47be0bc0e5a` run 51990787645
proved real Files TXT ingress, generated input scope and build, then failed
at inherited unified-log query timeout before full archive/recover. Original
sample gate was not passed. V6 changes only separate versioned lifecycle and
receipt sources; no old source/receipt or formal product edits. Exact public
five-file source freeze `a011625c439ed46f4de59482897aef401bc02391`, tree
`eeacf1423794a4d2a05d0ca025d60dc36ef6b0ad`.

Save these three files in `ci/archive-live-workflow-v6-draft/`, then regenerate
against an exact current public development parent containing both folders.

    python3 -I -B ci/archive-live-workflow-v6-draft/generate.py --repo . --parent "$PARENT" > /tmp/d10-v6.yml
    python3 -I -B ci/archive-live-workflow-v6-draft/test_wiring.py . "$PARENT" -q

Sole activation path `.github/workflows/duo-d10-archive-live-callback-v6.yml`;
exact commit message `Verify actual D10 Files archive recover live callback stream v6 [duo-d10-archive-live-callback-v6]`.
After producing a one-path ordinary child, verify exact parent, trigger, mode,
scope and bytes:

    python3 -I -B ci/archive-live-workflow-v6-draft/generate.py --repo . --parent "$PARENT" --verify-head "$ACTIVATION"

No activation/push from this draft. Keep one free shared native group only.
Old actual V5 YAML exact SHA `5ef4a8cd66cd87b35656e194edfa9cb9f74b89102844dcbf4f9af34afd239f07`;
all 146 historical pretoolchain tests and old three CLEAN checks byte-identical,
new 9 callback-stream tests plus CLEAN. Historical input pins, actual activation
ancestry, new exact source freeze and all five V6 files pinned. Bounded depth256
also explicitly binds earliest formal product ancestor. Public regression
stdout is fixed labels, script paths, times, exit status only; raw stdout and
stderr suppressed. Canonical aliased TMPDIR preserved.

Native tail retains exact xcode-27 / Xcode27.3 / iOS27.3, original donor and
archive route, generated audit, cleanup, original sample gate, verified age
release, same public recipient, no raw upload or secret use. Only native
wrapper changes to V6 and unique transfer/status/artifact names. Reuse exact
already pinned V5 `cipher_sha.py` for stable ciphertext SHA. Wrapper statuses:
0 valid structural native-positive pending independent visual review, 1 valid
encrypted failure, 2/error no valid transfer. The distinct D10-ARCHIVE-6
receiver must validate exact callback stream report against actual packed
state; failure raw callback ndjson/stderr are bounded private fail-only,
never public log nor artifact. This is not a D09 receipt and cannot relabel
any old actual failure. Actual Mac stream header/flush/schema and original
recording remain unverified until new native run; no optical or full product
claim from local test pass.
