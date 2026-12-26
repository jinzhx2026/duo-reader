# Dormant exact-parent DOCX provenance workflow generator

This folder is a review draft only; it neither installs nor dispatches a workflow. Baseline db3348f9f28eca09e8e76bb3f675fce88012f8d1 pins the reviewed original-sample parser, private transport and integrated product, but intentionally has the pre-gate DOCX native tree. The generator requires the exact post-gate native tree 30acc0d24c0854f4c59587f58dc885022e113806 as a hardcoded reviewed input; a later commit must contain those exact bytes before activation. No dynamic source pin derivation. Keep the generator files under ci/docx-provenance-workflow-draft (not .github/workflows). No activation preview from the pre-gate baseline is valid; tests construct an isolated synthetic reviewed parent when the candidate source has not yet been committed. After root commits the exact reviewed source, generate against that actual parent.

When separately authorized to activate, from a disposable, clean review checkout:
```sh
parent="$(git rev-parse HEAD)"
python3 -I -B ci/docx-provenance-workflow-draft/generate_docx_workflow.py \
  --repo . --parent "$parent" > .github/workflows/duo-docx-provenance-native.yml
# Commit only that single 100644 workflow, with exact message:
# Verify exact DOCX provenance Files search tamper restore on iPhone 17 [duo-docx-provenance-native]
python3 -I -B ci/docx-provenance-workflow-draft/generate_docx_workflow.py \
  --repo . --parent "$parent" --verify-head "$(git rev-parse HEAD)"
```
Do not use the comment as authorization. Generator intentionally fails closed when any reviewed product/support tree, critical SHA, current public recipient, explicit receipt kind, or allowlist differs. Re-review and re-pin deliberately if any of those change. Job additionally requires exact repository, public visibility, branch, run attempt 1, exact event parent/message, exact direct commit parent, exact message, single workflow path, 100644 mode, immutable integrated source and pinned support trees/blobs. This workflow uses the shared Mac pool concurrency group with cancel-in-progress false; do not activate while a conflicting native job is running.

The job stages a temporary clean checkout, validates candidate source before instrumenting, checks toolchain/runtime and pinned age binary archive, invokes the reviewed private-run.sh exactly once with the current v3 public recipient. The exact committed original_sample_table.py blob and SHA-256 are pinned, together with the one-clip receipt adapter and decoder; the native validator must check every untouched original encoded sample against every decoded row before pass sealing. The wrapper runs real Files import and search/tamper/restore, original HEVC recording, full decode and receipt validation, then streams only ciphertext. Workflow uploads exactly object.age to a one-day artifact; failure retains a ciphertext diagnostic if sealing succeeded and still ends as failure. No raw xcresult or logs are uploaded. Independent recipient-side verification must use explicit docx-provenance kind, correct outer and inner hashes, run/commit, current private identity (never brought into CI), and authenticated manifest coverage. Existing duo-transition and d09 kinds are not substitutes.

Offline verification passed: 8 adversarial generator tests (new/retry, exact-parent, merge, scope, mode, bytes, support drift, receipt-kind/allowlist, YAML/Bash) plus actual clean isolated checkout preflight (26 host/stage tests, 15 receipt tests + 2 optional age tests skipped, 28 D09, 13 format tests; integrated and exact candidate SHA checks). No native compilation, simulator run, remote action or actual receipt decryption was performed. Search slice only; Atlas/dwell/archive/PDF/TXT/EPUB remain distinct gates.

Run offline generator tests from repository root (PyYAML):
```sh
python3 -B ci/docx-provenance-workflow-draft/test_generate_docx_workflow.py "$(pwd -P)" -q
```

Pre-commit offline tests may pass an explicit reviewed candidate directory: python3 -B test_generate_docx_workflow.py /absolute/repo --candidate-native /absolute/changed/native/files -q. This creates only a local test commit and verifies the fixed expected post-tree; it never supplies a dynamic pin. After source is committed omit that option.
