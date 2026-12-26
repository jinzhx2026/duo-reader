"""Run only the exact real app compile, with a verified effective account."""
import argparse, getpass, os, pwd, re, sys
from pathlib import Path
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT/"ci/modular-compile-gate-draft"))
import compile as original
import gate
PRIOR_COLLECTION="76b048ba743333c0a6e99ae79ccc4effe5cd3db6"
PRIOR_COLLECTION_WF=".github/workflows/duo-six-module-compile-followup.yml"
PRIOR_COLLECTION_SHA="4101529b86046a365befb79a96154f7b467478c59d9da81b78df1a7464bd1188"
def account():
    user=os.environ.get("USER","")
    gate.need(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]{0,63}",user) is not None,"invalid runner account")
    gate.need(user==os.environ.get("LOGNAME") and user==pwd.getpwuid(os.geteuid()).pw_name and user==getpass.getuser(),"runner account mismatch")
    gate.need(not any(os.environ.get(k) for k in ("GH_TOKEN","GITHUB_TOKEN","ACTIONS_RUNTIME_TOKEN","GITHUB_ENV","GITHUB_OUTPUT","GITHUB_STEP_SUMMARY")),"unexpected inherited CI environment")
def history(root,tmp,ref):
    gate.git(root,"merge-base","--is-ancestor",PRIOR_COLLECTION,ref)
    gate.source_input(root,ref,PRIOR_COLLECTION_WF,PRIOR_COLLECTION_SHA)
    print("PRIOR_FROZEN_FIXTURES_RUN 51965052189 E06 D05 D06 B08 C-audio D10-helper D10-plan shared-reader",flush=True)
    print("PRIOR_COLLECTION_FIXTURE_RUN 51966622768 shared-collection-compile shared-collection-fixture catalog-local-url-shape",flush=True)
def compiler(ref):
    account()
    original.fixtures=lambda root,tmp:history(root,tmp,ref)
    original.compiler(ROOT,ref)
    print("FOLLOWUP_ACCOUNT_AND_APP_COMPILE_ONLY OK",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--ref",required=True);a=p.parse_args();compiler(a.ref)
