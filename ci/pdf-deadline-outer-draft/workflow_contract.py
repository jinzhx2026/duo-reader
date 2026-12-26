"""Body-only dormant outer transport substitutions; no activation generator."""
import hashlib
import importlib.util
from pathlib import Path

COORDINATOR_CONTRACT=Path("ci/pdf-deadline-coordinator-draft/workflow_contract.py")
CONTRACT_SHA="15d27cf8e38f34310b64b4eed0cadce3c40d8ccabaedb1a7d01ff81cbdd52325"
OUTER="ci/pdf-deadline-outer-draft/outer.py"

def require(ok,msg):
    if not ok:raise RuntimeError(msg)

def replace(s,a,b):
    require(s.count(a)==1,"exact outer workflow anchor drift")
    return s.replace(a,b,1)

def transform(root,raw,outer_sha):
    path=root/COORDINATOR_CONTRACT
    require(path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==CONTRACT_SHA,
            "reviewed coordinator body contract drift")
    spec=importlib.util.spec_from_file_location("reviewed_coordinator_contract",path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    s=m.transform(raw).decode()
    s=replace(s,"      github.repository == 'jinzhx2026/duo-reader' &&",
              "      success() && !cancelled() && github.repository == 'jinzhx2026/duo-reader' &&")
    start=s.index('          phase=NATIVE\n')
    end=s.index('          if [[ "$result" == pass ]]; then\n',start)
    original=s[start:end]
    require(original.count("coordinator.py run-disposable")==1,"unexpected native coordinator block")
    inner=original.split('          result=pass\n',1)[1]
    wrapped=('          phase=NATIVE\n          result=pass\n'
        '          if python3 -I -B '+OUTER+' init --setup "$setup_start" 3>&-; then\n'+
        "".join("  "+line for line in inner.splitlines(True))+
        '          else\n            result=fail\n          fi\n')
    s=s[:start]+wrapped+s[end:]
    start=s.index("          phase=SEAL\n")
    end=s.index("      - name: Transfer one ciphertext\n",start)
    original_seal=s[start:end]
    require("ci/d09/seal.py" in original_seal and '--recipient "$RECIPIENT"' in original_seal,"unexpected historical seal")
    new_seal=('          phase=SEAL\n'
        '          sealed=$(python3 -I -B '+OUTER+' seal --result "$result" --age ../age/age 3>&-)\n'
        '          [[ "$sealed" =~ ^SEALED\\ [a-f0-9]{64}$ ]] || exit 1\n'
        '          if [[ "$result" == fail ]]; then touch "$RUNNER_TEMP/d09-failed"; fi\n'
        '          printf "%s\\n" "$sealed" >&3\n'
        '          printf "SEAL OK\\n" >&3\n')
    guard=('      - name: Admit bounded ciphertext transfer\n'
        '        id: transfer_admit\n'
        "        if: ${{ success() && !cancelled() }}\n"
        '        timeout-minutes: 1\n'
        '        shell: bash\n'
        '        run: |\n'
        '          set +x\n          set -euo pipefail\n          umask 077\n'
        '          exec >/dev/null 2>&1\n'
        '          echo "'+outer_sha+'  $RUNNER_TEMP/d09-supervisor/outer.py" | shasum -a 256 -c -\n'
        '          python3 -I -B "$RUNNER_TEMP/d09-supervisor/outer.py" guard\n')
    s=s[:start]+new_seal+guard+s[end:]
    s=replace(s,'      - name: Transfer one ciphertext\n',
       '      - name: Transfer one ciphertext\n'
       '        id: transfer_ciphertext\n'
       "        if: ${{ success() && !cancelled() && steps.transfer_admit.outcome == 'success' && steps.transfer_admit.outputs.allowed == 'true' }}\n"
       '        timeout-minutes: 3\n')
    s=replace(s,'      - name: Preserve the native outcome\n        shell: bash\n        run: test ! -e "$RUNNER_TEMP/d09-failed"\n',
       '      - name: Preserve the native and transfer outcome\n'
       "        if: ${{ !cancelled() }}\n"
       '        env:\n'
       '          TRANSFER_OUTCOME: ${{ steps.transfer_ciphertext.outcome }}\n'
       "          TRANSFER_ARTIFACT_ID: ${{ steps.transfer_ciphertext.outputs['artifact-id'] }}\n"
       "          TRANSFER_ARTIFACT_DIGEST: ${{ steps.transfer_ciphertext.outputs['artifact-digest'] }}\n"
       '        shell: bash\n'
       '        run: |\n'
       '          set +x\n          set -euo pipefail\n'
       '          test "$TRANSFER_OUTCOME" = success\n'
       '          [[ "$TRANSFER_ARTIFACT_ID" =~ ^[1-9][0-9]*$ ]]\n'
       '          [[ "$TRANSFER_ARTIFACT_DIGEST" =~ ^[a-f0-9]{64}$ ]]\n'
       '          echo "'+outer_sha+'  $RUNNER_TEMP/d09-supervisor/outer.py" | shasum -a 256 -c - >/dev/null\n'
       '          python3 -I -B "$RUNNER_TEMP/d09-supervisor/outer.py" finalize >/dev/null 2>&1\n'
       '          test ! -e "$RUNNER_TEMP/d09-failed"\n')
    # Old path/message/parent/ledger still deliberately untouched. Need
    # separate exact-parent one-time trigger generation before activation.
    return s.encode()
