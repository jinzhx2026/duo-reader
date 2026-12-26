"""Verify exact isolated two-file Atlas frame-window correction in a disposable clone."""
import argparse, hashlib, subprocess as sp, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ANCHOR="c436042af0d5649382435d63daa04d217c3b4b9c"
DIR="ci/atlas-fold-native-draft"
PATCH_SHA="0f833140f1ad13debf44a74a53ba7a46d78b21c367696ebfa69c249e083effa3"
PRE={DIR+"/pair_gate.py":"c0c45c3c8089ac3abca9732e5ce6dfa94a95c2c26844b65e8c40c3b5b837ede0",DIR+"/test_candidate.py":"e25af858ce40fd2543a637789757db19db88da06c8ad7b4bd1b2101b9c8ba09d"}
POST={DIR+"/pair_gate.py":"b54c93dcf8db735df855201cb37015ba01da397af105601cc618ffe3d8d5f549",DIR+"/test_candidate.py":"e0c058fbeff4a6fb3c6889fbc4b57b38fe934f84f8d76c52826d3afd336a2f5d"}
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def git(r,*a):return sp.check_output(["git","--no-replace-objects","-C",str(r),*a],timeout=60)
def sha(b):return hashlib.sha256(b).hexdigest()
def run(repo,ref):
    check(sha((HERE/"window.patch").read_bytes())==PATCH_SHA,"exact patch")
    check(git(repo,"rev-parse",ref).decode().strip()==ref,"exact ref")
    git(repo,"merge-base","--is-ancestor",ANCHOR,ref)
    check(git(repo,"ls-tree","-r",ANCHOR,"--",DIR)==git(repo,"ls-tree","-r",ref,"--",DIR),"old immutable package drift")
    with tempfile.TemporaryDirectory(prefix="atlas-window-offline-") as tmp:
        root=Path(tmp)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(repo),str(root)],check=True,timeout=90)
        git(root,"checkout","-q","--detach",ref)
        check(not git(root,"status","--short","--untracked-files=all"),"disposable checkout not clean")
        for n,h in PRE.items():check(sha((root/n).read_bytes())==h,"exact preimage "+n)
        git(root,"apply","--check","--whitespace=error",str(HERE/"window.patch"))
        git(root,"apply","--whitespace=error",str(HERE/"window.patch"))
        check(set(git(root,"diff","--name-only").decode().splitlines())==set(POST),"exact patch scope")
        for n,h in POST.items():check(sha((root/n).read_bytes())==h,"exact postimage "+n)
        git(root,"diff","--check")
        sp.run(["python3","-I","-B","-c","import runpy,sys;sys.path.insert(0,'ci/atlas-fold-native-draft');sys.argv=['test_candidate.py','.', '-q'];runpy.run_path('ci/atlas-fold-native-draft/test_candidate.py',run_name='__main__')"],cwd=root,check=True,timeout=180)
    print("ATLAS_FOLD_WINDOW_EXACT_OFFLINE_ONLY_OK")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("ref");a=p.parse_args();run(a.repo.resolve(),a.ref)
