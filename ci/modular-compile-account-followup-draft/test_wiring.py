"""Offline source/one-path/shallow and effective-account isolation checks."""
import argparse,importlib.util,os,subprocess as sp,sys
from pathlib import Path
import build_wiring as b
ROOT=Path.cwd()
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--wired",type=Path,required=True);a=p.parse_args()
    wf=(a.wired/b.NEW).read_text()
    assert 'runner_account=$(/usr/bin/id -un)' in wf and 'USER="$runner_account" LOGNAME="$runner_account"' in wf
    assert "FOLLOWUP_ACCOUNT_AND_APP_COMPILE_ONLY OK" in wf and "PRIOR_COLLECTION_FIXTURE_RUN 51966622768" in wf
    assert 'env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account"' in wf
    assert "limit=16<<20" in wf and "compile.log" in wf
    assert b.DIR+"/compile.py --ref" in wf and b.OLD+"/compile.py --ref" not in wf
    # Run historical adversarial shallow/workflow/source test against new path.
    sys.path.insert(0,str(ROOT/b.OLD))
    t=load("old_gate_tests",ROOT/b.OLD/"test_wiring.py")
    class Proxy:NEW=b.NEW;MESSAGE=b.MESSAGE;DIR=b.OLD
    t.b=Proxy;t.main()
    c=load("account_compile",ROOT/b.DIR/"compile.py")
    account=sp.check_output(["/usr/bin/id","-un"],text=True).strip()
    env={"USER":account,"LOGNAME":account,"PATH":os.environ["PATH"]}
    child="import runpy; runpy.run_path("+repr(str(ROOT/b.DIR/"compile.py"))+")['account']()"
    sp.run([sys.executable,"-I","-B","-c",child],env=env,check=True)
    for bad in ("",account+"!",account+"different"):
        assert sp.run([sys.executable,"-I","-B","-c",child],env=dict(env,USER=bad),stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode!=0
    assert sp.run([sys.executable,"-I","-B","-c",child],env=dict(env,GITHUB_TOKEN="negative-fixture"),stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode!=0
    # Verify the exact real generation command remains unchanged; no Mac run.
    g=load("actual_generator",ROOT/"ci/compile_inner_ticks.py")
    calls=[];g.run=lambda *cmd,**kw:calls.append(cmd)
    g.generate()
    assert calls==[("../xcodegen-dist/xcodegen/bin/xcodegen","generate","--spec","project.yml")]
    print("PASS effective account isolation, exact generation command and historical shallow/source checks; no native claim")
if __name__=="__main__":main()
