"""Reuse prior real shallow test, plus exact corrected host extraction check."""
import argparse,importlib.util,os,subprocess as sp,sys,tempfile
from pathlib import Path
import build_wiring as b
ROOT=Path.cwd()
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--wired",type=Path,required=True);a=p.parse_args()
    wf=(a.wired/b.NEW).read_text()
    assert "FOLLOWUP_COLLECTION_AND_APP_COMPILE_ONLY OK" in wf and "PRIOR_FROZEN_FIXTURES_RUN 51965052189" in wf
    assert b.DIR+"/compile.py --ref" in wf and b.OLD+"/compile.py --ref" not in wf
    # Historical tester uses b.NEW/MESSAGE/DIR; its prepare/check paths remain old.
    sys.path.insert(0,str(ROOT/b.OLD))
    t=load("old_gate_tests",ROOT/b.OLD/"test_wiring.py")
    class Proxy:NEW=b.NEW;MESSAGE=b.MESSAGE;DIR=b.OLD
    t.b=Proxy;t.main()
    with tempfile.TemporaryDirectory() as tmp:
        # Test extraction in real checkout after exact disposable preparation.
        path=Path(tmp);repo=path/"repo";sp.run(["git","clone","--shared","--no-checkout",str(ROOT),str(repo)],check=True,stdout=sp.DEVNULL)
        sp.run(["git","-C",str(repo),"checkout","--detach",a.parent],check=True,stdout=sp.DEVNULL)
        sp.run(["python3","-I","-B",b.OLD+"/gate.py","prepare","--ref",a.parent],cwd=repo,check=True)
        os.chdir(repo);sys.path.insert(0,str(repo/b.OLD))
        c=load("collection_followup",repo/b.DIR/"compile.py")
        ex=path/"extract";ex.mkdir();c.extracts(repo,a.parent,ex)
        assert "enum VolumeSnapshot: Sendable {}" in (ex/"Book.swift").read_text()
        assert "func capture" not in (ex/"Book.swift").read_text()
        assert "class DownloadProof" not in (ex/"Index.swift").read_text()
        urls="\n".join(["https://ws-export.wmcloud.org/?x="+str(i) for i in range(3)]+["https://github.com/a","https://eloquentjavascript.net/b","https://do1.dr-chuck.com/c"])
        c.verify_urls(urls)
        try:c.verify_urls(urls.replace("https://github.com","https://unexpected.invalid"))
        except RuntimeError:pass
        else:raise AssertionError("unexpected catalog host accepted")
        f=repo/"DuoReader/CollectionStore.swift";f.write_text(f.read_text().replace("struct HallRack {","struct HallRack {\n// preparedSnapshot",1))
        try:c.extracts(repo,a.parent,ex)
        except RuntimeError:pass
        else:raise AssertionError("snapshot reference accepted")
    print("PASS pinned temporary uninhabited snapshot extraction and URL negatives; no Swift/native claim")
if __name__=="__main__":main()
