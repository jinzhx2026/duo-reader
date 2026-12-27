# D04 exact extracted purge Apple-host execution and private receipt (dormant)

Fixture freeze450ee51a9513b314f5f258800f0358cf60280361/tree239cb636f9f2a19ff8f0fb4e44faec27d2b7fb37. Exact extracted Swift helper and purge body shared by actual36 and D10 patched sources, exact region d24849fcfe65fe859a1f9536d5959c952e70cf711d8b3ead2a20e82046c88d89, generated source ae38e2d52f017c70cff3d432e58c4557f5a463d33ffd614b938954d638e94eda. Pinned fixture, template, source preparation, all four exact tracked files. Only actual source extraction preparation (not prior source suite or old host tests).

Uses exact frozen F02/F03 V2 invoke.py toolchain predicates and constants from 768fd688631335f88d94c93edb14aa2e116ff529/treef8fc51bbe168398ff8458357111fd77a73e197ee, source e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d. This is a source reuse, not a claim V2 actually passed. No V2 fixture, benchmark, full app, simulator or product tests executed. Fixed selected DEVELOPER_DIR with exact Xcode27.3/27C47, actual developer realpath canonical or exact observed Release_Candidate only, matching exact MacOSX27.3.sdk root and version27.3, actual Apple Swift arm64, actual /usr/bin/id -u nonzero matching sender euid. No arbitrary SDK alias or alternate provider.

One actual new host binary only, Swift5 -Onone -parse-as-library selected Mac SDK, exact single generated PurgeHarness.swift. Exact stage hash before/after compile/run, actual compiler exit and lipo arm64, binary hash before/after run, exact one stdout marker D04_EXTRACTED_PURGE_REAL_LEAF_SYNTHETIC_ROLLBACK_OK. Supplies fresh private TMPDIR during child execution and requires that supplied directory empty afterward; does not independently instrument Foundation temporary-root identity. Fixture itself creates only a fresh UUID temporary root, no Documents or real preference calls. Actual nonroot permission case cannot be skipped. Real Darwin/Swift leaf behavior plus actual extracted purge control flow against in-memory manifest/key probes, not real CollectionStore storage, durability, crash or hostile parent-path race coverage. Exact A/B synthetic bytes and selected A keys protected per fixture.

Bounded toolchain30s each/source180s/compile300s/arch30s/run120s; total cooperative900s. Existing exact bounded owned-child collector, per stream 1MiB, private 16KiB tails with full/tail byte/hash facts. No hard guarantee against runner loss or unrelated filesystem stall. No timing/benchmark claim.

Private canonical schema D04-EXTRACTED-PURGE-HOST-1, exact run/activation commit. Complete only ordered actual toolchain/source/compile/run/validate-result, actual marker and binary identity, explicit syntheticManifestAndKeys=true and actualProductDurability=false. Blocked only ordered prefix and blocker, no complete result; canonical outer fallback status blocked, phaseLedger=[], blocker=UnexpectedInvocationExit. Private receiver self-binds exact tracked own modules at activation, authenticates official ZIP/cipher hashes and sole diagnostics.age with trusted age, replays exact source, toolchain root/version, nonroot uid, phase order, actual exit, private temp cleanup and marker/binary facts. Cap1MiB plaintext. No raw logs or keys returned publicly, blocked red. Diagnostic private temp emptiness is not a proof of actual app cleanup.

Source-only local (no Swift/age):
    umask 077
    python3 -B test_execution.py /complete/local/repo -q

Future authorized outer:
    python3 -I -B ci/d04-purge-leaf-host-execution-draft/invoke.py --repo "$PWD" --scratch "$PRIVATE" --out "$PRIVATE/report.json" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA"

Private receipt:
    python3 -I -B ci/d04-purge-leaf-host-execution-draft/receipt.py ZIP --zip-sha OFFICIAL_ZIP_SHA --cipher-sha SENDER_SHA --run RUN --commit EXACT_ACTIVATION --repo CHECKOUT --identity PRIVATE_IDENTITY --age TRUSTED_AGE --status complete-or-blocked

Use literal complete or blocked matching actual public status. No real user data/deletion, actual app/preferences, native activation, push or paid work by author.
