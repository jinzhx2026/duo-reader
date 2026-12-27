"""Dormant exact one-product-path precision control candidate on actual36."""
import argparse,hashlib,importlib.util,json,os,re,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/a06-precision-step-draft"
PRIOR="ci/combined36-purge-filelist-draft/run.py"
MANIFEST_SHA="b4863e5d5f0e54054f214fbf38cc081feeed0180dbf46c45c8818a56adb6672f"
TEMPLATE_SHA="c58bd9dc159ffe78e9f7cd75d794de9d093484cbd113317542d1cdf1aa3f5ec3"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=120)
def exact(root,ref,n,h):
    p=root/n
    need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,"reviewed source path")
    b=p.read_bytes();need(sha(b)==sha(git(root,"show",ref+":"+n))==h,"reviewed source drift "+n);return b
def load(root,ref):
    root=Path(root).resolve();old=Path.cwd()
    try:
        os.chdir(root)
        m=json.loads(exact(root,ref,DIR+"/manifest.json",MANIFEST_SHA))
        need(re.fullmatch("[0-9a-f]{40}",ref) and m["version"]=="A06-PAPER-BRIGHTNESS-PRECISION-1","exact source selection")
        git(root,"merge-base","--is-ancestor",m["anchor"],ref)
        need(git(root,"rev-parse",m["anchor"]+"^{tree}").decode().strip()==m["anchorTree"],"actual36 source anchor")
        n=m["product"]
        need(len(m["oldMap"])==len(m["newMap"])==36 and set(m["oldMap"])==set(m["newMap"]) and {p for p in m["oldMap"] if m["oldMap"][p]!=m["newMap"][p]}=={n},"exact same36 one path")
        need(mapsha(m["oldMap"])==m["oldMapSHA"] and mapsha(m["newMap"])==m["newMapSHA"],"exact maps")
        exact(root,ref,PRIOR,m["priorRunnerSHA"])
        s=importlib.util.spec_from_file_location("exact_previous36",root/PRIOR);prior=importlib.util.module_from_spec(s);s.loader.exec_module(prior)
        _,_,_,_,_,follow,_,priorMap,_,_,_=prior.load(root,ref)
        initial,final=follow.reconstruct(root,ref,fixture_bytes=False)
        need(priorMap==m["oldMap"] and {p:sha(v) for p,v in final.items()}==priorMap,"exact actual36 predecessor")
        before=final[n];patch=exact(root,ref,DIR+"/precision.patch",m["patchSHA"])
        with tempfile.TemporaryDirectory(prefix="a06-precision-") as td:
            tree=Path(td);f=tree/n;f.parent.mkdir();f.write_bytes(before);f.chmod(0o644);pf=tree/"patch";pf.write_bytes(patch)
            names={a.split(b"\t",2)[2].decode() for a in git(tree,"apply","--numstat","-z",str(pf)).split(b"\0") if a}
            need(names=={n},"exact one product patch")
            git(tree,"apply","--check","--whitespace=error",str(pf));git(tree,"apply","--whitespace=error",str(pf));after=f.read_bytes()
            git(tree,"apply","--reverse","--check",str(pf));git(tree,"apply","--reverse",str(pf));need(f.read_bytes()==before,"exact reversible candidate")
        final[n]=after
        need({p:sha(v) for p,v in final.items()}==m["newMap"],"all other35 unchanged")
        tx=after.decode();prefix="private enum PaperBrightnessPrecision {";suffix="struct ReaderServiceDesk: View {"
        need(tx.count(prefix)==tx.count(suffix)==1,"exact helper boundaries")
        helper=tx[tx.index(prefix):tx.index(suffix)]
        need(sha(helper.encode())==m["helperSHA"],"exact actual helper")
        def control(text):
            a='                    HStack { Label("纸面亮度"';b='                }\n            }'
            need(text.count(a)==1,"unique actual brightness row")
            i=text.index(a);return text[i:text.index(b,i)]
        oldControl=control(before.decode());newControl=control(tx)
        need(sha(oldControl.encode())==m["oldControlSHA"] and sha(newControl.encode())==m["newControlSHA"],"exact control boundaries")
        need(tx.replace(helper,"",1).replace(newControl,oldControl,1)==before.decode(),"only brightness helper and row changed")
        for value in ('desk-brightness-decrease','desk-brightness-increase','0.64...1, step: 0.01','accessibilityLabel("亮度")'):
            need(newControl.count(value)==1,"unique user control "+value)
        need(newControl.count(".frame(width: 44, height: 44)")==2 and newControl.count(".buttonStyle(.borderless)")==2,"two independent touch targets")
        template=exact(root,ref,DIR+"/Fixture.swift.in",TEMPLATE_SHA).decode();need(template.count("@@HELPER@@")==1,"actual pure helper slot")
        return m,initial,final,template.replace("@@HELPER@@",helper.rstrip()).encode()
    finally:os.chdir(old)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,default=Path.cwd());p.add_argument("--ref",required=True);p.add_argument("--out",type=Path);a=p.parse_args()
    m,_,_,source=load(a.repo,a.ref)
    if a.out:
        out=a.out.resolve();root=a.repo.resolve();need(root!=out and root not in out.parents,"fixture outside checkout")
        with out.open("xb") as f:f.write(source)
    print("A06_PRECISION_SOURCE_ONLY_OK",m["newMapSHA"],sha(source),flush=True)
