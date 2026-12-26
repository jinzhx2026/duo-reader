"""Combined36 D04 consumer source-only successor; no compiler/native action."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
MANIFEST_SHA="0c0812a39a485ea7e118cf9a19c05710c9e89532547535857789db70eab0b27e"
PRODUCT="DuoReader/LibraryView.swift"
DIAGNOSTIC="DuoReaderUITests/D04RemovalFocusUITests.swift"
def need(ok,why):
    if not ok:raise RuntimeError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest():
    raw=Path(__file__).with_name("manifest.json").read_bytes();need(sha(raw)==MANIFEST_SHA,"exact successor manifest drift")
    m=json.loads(raw);p=m["previous_combined35"];s=m["step"]
    need(m["version"]=="combined36-d04-consumer-source-only-v1" and len(p["initial"])==len(p["final"])==35 and len(m["initial"])==len(m["final"])==36,"exact successor source scope")
    need(s["id"]=="D04-selected-rack-consumer" and s["overlap"]=={} and set(s["pre"])==set(s["post"])=={PRODUCT} and PRODUCT not in p["final"],"exact independent consumer path")
    need(m["initial"]=={**p["initial"],**s["pre"]} and m["final"]=={**p["final"],**s["post"]},"prior exact 35 postimages must remain unchanged")
    need(m["new_host_checks"]==[] and m["diagnostic_fixture_included"] is False and DIAGNOSTIC not in m["final"],"no diagnostic or new host fixture")
    return m
def load(root,ref):
    root=Path(root).resolve();need(re.fullmatch(r"[0-9a-f]{40}",ref) is not None,"exact commit")
    m=manifest();p=m["previous_combined35"];s=m["step"];oldpath=root/p["checker"]
    raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+p["checker"]],timeout=30)
    need(oldpath.is_file() and not oldpath.is_symlink() and oldpath.stat().st_nlink==1 and sha(raw)==sha(oldpath.read_bytes())==p["checker_sha"],"combined35 checker drift")
    spec=importlib.util.spec_from_file_location("combined35_predecessor",oldpath);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
    third,prior,old,previous,combined,g,first=base.load(root,ref)
    g.git(root,"merge-base","--is-ancestor",m["frozen"],ref)
    need(g.git(root,"show","-s","--format=%T",m["frozen"]).decode().strip()==m["frozen_tree"],"frozen consumer source tree")
    for path,want in ((p["checker"],p["checker_sha"]),(p["manifest"],p["manifest_sha"]),(s["path"],s["sha256"])):
        g.source_input(root,ref,path,want)
        need(sha(g.blob(root,m["frozen"],path))==want,"frozen successor input drift "+path)
    need(combined["initial"]==p["initial"] and combined["final"]==p["final"],"exact predecessor manifest maps")
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=previous.reconstruct(rr,rf,fixture_bytes=False)
            need(initial==p["initial"] and {n:sha(v) for n,v in final.items()}==p["final"],"exact combined35 source")
            need(PRODUCT not in final and DIAGNOSTIC not in final,"consumer overlap or diagnostic path")
            original=g.blob(rr,m["base"],PRODUCT)
            need(sha(original)==s["pre"][PRODUCT] and g.blob(rr,rf,PRODUCT)==original,"formal consumer preimage")
            need(g.blob(rr,rf,DIAGNOSTIC,True) is None,"new diagnostic must be absent")
            patch=g.source_input(rr,rf,s["path"],s["sha256"])
            with tempfile.TemporaryDirectory(prefix="combined36-consumer-source-") as t:
                work=Path(t);tree=work/"tree";tree.mkdir();pf=work/"consumer.patch";pf.write_bytes(patch)
                path=tree/PRODUCT;path.parent.mkdir();path.write_bytes(original);path.chmod(0o644)
                names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(pf)).split(b"\0") if x}
                need(names=={PRODUCT},"one exact consumer product path")
                g.git(tree,"apply","--check","--whitespace=error",str(pf));g.git(tree,"apply","--whitespace=error",str(pf))
                after=g.regular(path);need(sha(after)==s["post"][PRODUCT] and stat.S_IMODE(path.lstat().st_mode)==0o644,"exact consumer postimage")
                g.git(tree,"apply","--reverse","--check",str(pf));g.git(tree,"apply","--reverse",str(pf))
                need(g.regular(path)==original,"consumer patch not exactly reversible")
                g.git(tree,"apply","--whitespace=error",str(pf));need(g.regular(path)==after,"consumer reapplication drift")
                need({str(f.relative_to(tree)) for f in tree.rglob("*") if f.is_file() or f.is_symlink()}=={PRODUCT},"exact consumer output scope")
            initial[PRODUCT]=s["pre"][PRODUCT];final[PRODUCT]=after
            need(initial==m["initial"] and {n:sha(v) for n,v in final.items()}==m["final"],"exact 36 postimages and unchanged previous 35")
            return initial,final
    return old,Overlay(),m,g
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("check","prepare","verify"));p.add_argument("--ref",required=True);a=p.parse_args()
    root=Path.cwd();old,follow,m,g=load(root,a.ref)
    if a.mode=="check":follow.reconstruct(root,a.ref);print("COMBINED36_D04_CONSUMER_SOURCE_ONLY_CHECK OK",flush=True)
    elif a.mode=="prepare":old.prepare(root,a.ref,follow,g);print("COMBINED36_D04_CONSUMER_SOURCE_ONLY_PREPARED OK",flush=True)
    else:old.verify_prepared(root,a.ref,follow,g);print("COMBINED36_D04_CONSUMER_SOURCE_ONLY_VERIFIED OK",flush=True)
