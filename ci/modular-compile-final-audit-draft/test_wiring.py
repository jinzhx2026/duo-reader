"""Exact source/shallow tests and generated plist/scope adversarial checks."""
import argparse, importlib.util, os, plistlib, subprocess as sp, sys, tempfile
from pathlib import Path
import yaml
import build_wiring as b
ROOT=Path.cwd()
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def reject(label,fn):
    try:fn()
    except (RuntimeError,ValueError,OSError):return
    raise AssertionError("accepted "+label)
def main():
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--wired",type=Path,required=True);a=p.parse_args()
    wf=(a.wired/b.NEW).read_text()
    assert 'runner_account=$(/usr/bin/id -un)' in wf and 'USER="$runner_account" LOGNAME="$runner_account"' in wf
    assert "FOLLOWUP_FINAL_SCOPE_AND_APP_COMPILE_ONLY OK" in wf and "PRIOR_APP_COMPILE_RUN 51969047516" in wf
    assert "limit=16<<20" in wf and b.DIR+"/compile.py --ref" in wf
    sys.path.insert(0,str(ROOT/b.OLD));t=load("old_gate_tests",ROOT/b.OLD/"test_wiring.py")
    class Proxy:NEW=b.NEW;MESSAGE=b.MESSAGE;DIR=b.OLD
    t.b=Proxy;t.main()
    with tempfile.TemporaryDirectory() as tmp:
        repo=Path(tmp)/"repo";sp.run(["git","clone","--shared","--no-checkout",str(ROOT),str(repo)],check=True,stdout=sp.DEVNULL)
        sp.run(["git","-C",str(repo),"checkout","--detach",a.parent],check=True,stdout=sp.DEVNULL)
        sp.run(["python3","-I","-B",b.OLD+"/gate.py","prepare","--ref",a.parent],cwd=repo,check=True)
        os.chdir(repo);sys.path.insert(0,str(repo/b.OLD));audit=load("generated_audit",repo/b.DIR/"audit.py")
        project=yaml.safe_load((repo/"project.yml").read_text())
        assert audit.PROPERTIES=={project["targets"][target]["info"]["path"]:project["targets"][target]["info"]["properties"] for target in ("DuoReader","BookShare")}
        for path,expected in audit.EXPECTED.items():(repo/path).write_bytes(plistlib.dumps(expected))
        xproj=repo/"DuoReader.xcodeproj";xproj.mkdir()
        pbx=xproj/"project.pbxproj";pbx.write_text("INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = \"Config/Share.plist\";\n")
        # Positive exact output and same-byte post-build binding.
        first=audit.verify(repo,a.parent);audit.verify(repo,a.parent,first)
        extra=repo/"Config"/"Unexpected.plist";extra.write_text("extra")
        reject("extra generated path",lambda:audit.verify(repo,a.parent));extra.unlink()
        p=repo/"Config"/"Reader.plist";raw=p.read_bytes();p.unlink()
        reject("missing generated path",lambda:audit.verify(repo,a.parent));p.symlink_to("Share.plist")
        reject("symlink",lambda:audit.verify(repo,a.parent));p.unlink();p.write_bytes(raw)
        evil=dict(audit.EXPECTED["Config/Reader.plist"]);evil["NSLocationDefaultAccuracyReduced"]=1;p.write_bytes(plistlib.dumps(evil))
        reject("bool/int semantic substitution",lambda:audit.verify(repo,a.parent));p.write_bytes(raw)
        evil=dict(audit.EXPECTED["Config/Reader.plist"]);evil["extra"]="x";p.write_bytes(plistlib.dumps(evil))
        reject("unknown plist key",lambda:audit.verify(repo,a.parent));p.write_bytes(raw)
        p.write_bytes(raw.replace(b"<dict>",b"<dict><key>CFBundleDisplayName</key><string>bad</string>",1))
        reject("duplicate plist key",lambda:audit.verify(repo,a.parent));p.write_bytes(raw)
        p.write_bytes(raw.replace(b"<dict>",b"<dict>\n",1));reject("changed generation bytes",lambda:audit.verify(repo,a.parent,first));p.write_bytes(raw)
        pbx.write_text("INFOPLIST_FILE = Config/Reader.plist;");reject("missing generated build ref",lambda:audit.verify(repo,a.parent));pbx.write_text("INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;")
        candidate=repo/"DuoReader/ChapterSuggestions.swift";candidate.write_bytes(candidate.read_bytes()+b"\n// drift")
        reject("candidate drift",lambda:audit.verify(repo,a.parent))
    print("PASS exact project properties and generated scope synthetic positives/negatives; no native claim")
if __name__=="__main__":main()
