"""Source-only reviewed outer-body substitutions; NOT a runnable activation generator."""
from pathlib import Path
import hashlib
OLD_SHA="79385299467a7a20b28152cdbcda6eb56cb2e0ba8260f0041d70ec20fab49625"
PREFIX="ci/pdf-deadline-coordinator-draft"
def replace(s,a,b):
    if s.count(a)!=1:raise RuntimeError("exact workflow anchor drift")
    return s.replace(a,b,1)
def transform(raw):
    if hashlib.sha256(raw).hexdigest()!=OLD_SHA:raise RuntimeError("exact prior workflow required")
    s=raw.decode()
    s=replace(s,"    timeout-minutes: 60","    timeout-minutes: 180")
    s=replace(s,"          phase=INPUTS\n",
        "          setup_start=$(python3 -I -B -c 'import time; print(time.monotonic())')\n          phase=INPUTS\n")
    s=replace(s,"            GIT_TERMINAL_PROMPT=0 python3 -I -B ci/pdf-dual-picker-draft/root_ready.py run-disposable --precompiled 3>&- || result=fail",
        '            GIT_TERMINAL_PROMPT=0 D09_PDF_SETUP_MONOTONIC="$setup_start" python3 -I -B '+PREFIX+'/coordinator.py run-disposable 3>&- || result=fail')
    # Only after existing historical binder succeeds; existing encrypted
    # failure/pass and unchanged seal stay in the outer workflow.
    s=replace(s,"          PY_PDF_PICKER_PROOF\n          fi\n",
         "          PY_PDF_PICKER_PROOF\n          fi\n"
         '          if [[ "$result" == pass ]]; then\n'
         "            python3 -I -B "+PREFIX+"/evidence.py 3>&- || result=fail\n          fi\n")
    if s.split("phase=SEAL",1)[1]!=raw.decode().split("phase=SEAL",1)[1]:
        raise RuntimeError("historical seal drift")
    # Deliberately leave old event parent/trigger/path/ledger pins unchanged.
    # A separate exact-parent one-workflow generator must bind all new files
    # and tests, replace activation guard, and run real shallow verification.
    return s.encode()
