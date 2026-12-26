# Dormant exact-parent actual Files Share / Open With workflow generator

Generate only one requested workflow in a disposable review checkout:
run python3 -I -B ci/share-workflow-draft/generate_share_workflow.py
with --repo, --parent (full actual reviewed commit) and --route share or
open. stdout is the workflow; no push or dispatch. Verify the exact
one-workflow child before activation with --verify-head. Generator rejects
drift of relevant integrated source and all pinned support trees, wrong
commit identity, extra files or mode changes. After any intentional relevant
change, independently re-review and re-pin; do not bypass checks.

Share and association Open With use separate actual UI cases, current
public v3 receipt recipient and ciphertext-only allowed artifact, common
one-Mac concurrency. The generator is not active workflow configuration.
Original native tests and device/runtime gates are unchanged. Five
adversarial offline workflow tests plus two YAML/Bash previews passed,
no native compile or run. Keep generator tests out of native discovery.

Offline regression invocation from repository root (requires PyYAML):
python3 -B ci/share-workflow-draft/test_generate_share_workflow.py "$(pwd -P)" -q
