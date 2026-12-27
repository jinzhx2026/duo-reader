"""Exact independent E01 + E06 PersonalShelf source composition; no native/merge."""
import argparse,hashlib,importlib.util,json,os,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/e01-e06-personalshelf-integration-draft"
BASE="ci/combined36-purge-filelist-draft/run.py"
E01="ci/e01-imported-36-compile-draft/run.py"
E06="ci/e06-chapter-37-compile-draft/run.py"
CORRECTED="ci/e06-chapter-host-dependency-draft/run.py"
P01="ci/e01-imported-admission-draft/imported-annotation-admission.patch"
P06="ci/e06-chapter-snapshot-provenance-draft/chapter-snapshot.patch"
SHELF="DuoReader/PersonalShelf.swift";HELPER="DuoReader/ChapterSnapshotProvenance.swift"
BOUNDARY=b"// Begin visible reading\n"
SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
FREEZES={
 ACTUAL:"6d0a2ebc1246d6cae466db487b587b5fe17bb7c0",
 "50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33":"9a074e6d3187614e04182fbf417898f619e39bc9",
 "60809a1d722c8ac40fde4351e8fe1af5db111162":"4567d0affdafec0701dbf2c38fd0c3587386112a",
 "4684cd2a7122c6645ff08d50972e7b9168a79f4e":"c04b3af57a4716087ab9f4cc39eca9bba4aea5cd",
 "75afccbcf3c34518a845a7911b86097cb147c7d1":"3c51ef6a57be20feabbcba241f3c4dc1b1589d6c",
 "f37a9432078a6ac77e05f75cf5f9d5380f5e9a04":"efdfeda0ff7b8e5dbc6c93e4e1a07265dc808e40",
}
PACKAGES={
 "ci/e01-imported-admission-draft":"50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33",
 "ci/e06-chapter-snapshot-provenance-draft":"60809a1d722c8ac40fde4351e8fe1af5db111162",
 "ci/e01-imported-36-compile-draft":"4684cd2a7122c6645ff08d50972e7b9168a79f4e",
 "ci/e06-chapter-37-compile-draft":"75afccbcf3c34518a845a7911b86097cb147c7d1",
 "ci/e06-chapter-host-dependency-draft":"f37a9432078a6ac77e05f75cf5f9d5380f5e9a04",
}
PINS={
 BASE:(ACTUAL,"727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75"),
 E01:(PACKAGES["ci/e01-imported-36-compile-draft"],"ec1bb472191a0aa2381484336980e79facfb95a3ccdde99589327cd5d7514194"),
 E06:(PACKAGES["ci/e06-chapter-37-compile-draft"],"baa3ff10ca47b8f828773287efc5c8559be0c5065e8f87fe7330fd387ba3024c"),
 CORRECTED:(PACKAGES["ci/e06-chapter-host-dependency-draft"],"4d78ebbe64ae54284a8464ffedd6bd1e4cff9302020d6e76eefb9cd8cc1673ad"),
 P01:(PACKAGES["ci/e01-imported-admission-draft"],"216f7b373ef4f7255f938b2d77244ccf9f61ecbec961995eee066c9a8f19209c"),
 P06:(PACKAGES["ci/e06-chapter-snapshot-provenance-draft"],"2d9fb7920f0474c911cf5b655b05f3ce8afc4ff4cb7d1210bec2be1dcdcee00d"),
}
PRE="088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059"
POST01="cc95beb50d4a8920b8b46ad1a87b35c787f139db599c168a6a00ced71c70cbcc"
POST06="07e4a1a14886eef10530fd3a55aa1d1faba287a242fdf038b7f57200bab4b2f8"
POST="53d208bbe85929ad1572a2c0387c4c14c0cda4df57a0b04a27c609b3267131b6"
HELPER_SHA="8726f42a9b9b771f98666673e3a1638a0979a214f9efb880967deb5ad9220983"
MAP36="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
MAP01="937767ef92eda580b85a4d20223908a761a27b4fdca38a7bc12a1e752eff761b"
MAP06="c0bf450514700006fe9cddfbcd65bfe47892ad376084c9fa8196b51a14e40d66"
MAP37="e3f634f2f2825e505e84fe20f743098cc573ea62ba90ad22104da056eef7da46"
EXTRACT01="e16baa2f2fe52c5ba9dcb9587483f1a2e4b521a1129894d4f847d9ac4395874f"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def hashes(m):return {n:sha(b) for n,b in m.items()}
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=120)
def regular(p):
    st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1,"exact regular candidate bytes")
    return p.read_bytes()
def pin(root,ref,p):
    freeze,h=PINS[p];raw=regular(root/p)
    need(sha(raw)==h and git(root,"ls-tree",ref,"--",p).startswith(b"100644 blob ") and git(root,"show",ref+":"+p)==raw==git(root,"show",freeze+":"+p),"exact committed frozen input "+p)
    return raw
def module(root,ref,p,name):
    pin(root,ref,p);spec=importlib.util.spec_from_file_location(name,root/p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def source_pins(root,ref):
    need(Path.cwd().resolve()==root and re.fullmatch("[0-9a-f]{40}",ref) and git(root,"rev-parse","HEAD").decode().strip()==ref and sp.run(["git","-C",str(root),"symbolic-ref","-q","HEAD"],capture_output=True).returncode==1,"exact detached ref")
    for freeze,h in FREEZES.items():
        git(root,"merge-base","--is-ancestor",freeze,ref)
        need(git(root,"rev-parse",freeze+"^{tree}").decode().strip()==h,"exact official freeze")
    for folder,freeze in PACKAGES.items():
        need(git(root,"ls-tree","-r",ref,"--",folder)==git(root,"ls-tree","-r",freeze,"--",folder),"unchanged independent package "+folder)
        for row in git(root,"ls-tree","-r",ref,"--",folder).decode().splitlines():
            mode,filename=row.split("\t",1);need(mode.startswith("100644 blob ") and regular(root/filename)==git(root,"show",ref+":"+filename),"exact package live bytes "+filename)
    for p in PINS:pin(root,ref,p)
def split(raw):
    need(raw.count(BOUNDARY)==1,"unique old/new boundary")
    a,b=raw.split(BOUNDARY,1);return a,BOUNDARY+b
def compose_regions(base,e01,e06,combined):
    bpre,bsuf=split(base);epre,esuf=split(e01);cpre,csuf=split(e06)
    need(bpre==epre and bsuf==csuf and epre!=cpre and esuf!=csuf and combined==cpre+esuf,"exact disjoint regions: snapshot prefix + annotation suffix")
    return cpre+esuf
def path_inventory(tree):
    return {str(p.relative_to(tree)) for p in tree.rglob("*") if p.is_file() or p.is_symlink()}
def apply_private_patch(tree,path,reverse=False):
    # This temporary tree is confined below a 0700 tempfile directory.
    # git apply honors the caller's umask for newly created files; use
    # reviewed source modes only for this subprocess and restore immediately.
    old=os.umask(0o022)
    try:
        args=("apply","--reverse","--whitespace=error") if reverse else ("apply","--whitespace=error")
        git(tree,*args,str(path))
    finally:os.umask(old)
def apply_orders(root,ref,base,e01,e06,helper):
    need(sha(base)==PRE and sha(e01)==POST01 and sha(e06)==POST06 and sha(helper)==HELPER_SHA,"exact known separate postimages")
    patches={P01:pin(root,ref,P01),P06:pin(root,ref,P06)}
    need(patches[P06].count(b"new file mode 100644\n")==1 and b"new file mode" not in patches[P01],"exact reviewed new helper mode")
    after=[]
    with tempfile.TemporaryDirectory(prefix="e01-e06-coexist-") as td:
        work=Path(td).resolve()
        for i,order in enumerate(((P01,P06),(P06,P01))):
            tree=work/("tree"+str(i));f=tree/SHELF;f.parent.mkdir(parents=True);f.write_bytes(base);f.chmod(0o644)
            previous=[]
            for name in order:
                p=work/"candidate.patch";p.write_bytes(patches[name])
                scope={x.split(b"\t",2)[2].decode() for x in git(tree,"apply","--numstat","-z",str(p)).split(b"\0") if x}
                need(scope==({SHELF} if name==P01 else {SHELF,HELPER}),"unchanged independent patch path inventory")
                previous.append((regular(f),regular(tree/HELPER) if (tree/HELPER).exists() else None))
                git(tree,"apply","--check","--whitespace=error",str(p));apply_private_patch(tree,p)
                if len(previous)==1:need(regular(f)==(e01 if name==P01 else e06),"first exact independently reviewed postimage")
            combined=regular(f);need(sha(combined)==POST and regular(tree/HELPER)==helper and path_inventory(tree)=={SHELF,HELPER},"exact combined two-path bytes")
            need(all(stat.S_IMODE((tree/n).stat().st_mode)==0o644 for n in (SHELF,HELPER)),"exact combined file modes")
            compose_regions(base,e01,e06,combined);after.append(combined)
            for name,(before_shelf,before_helper) in zip(reversed(order),reversed(previous)):
                p.write_bytes(patches[name]);git(tree,"apply","--reverse","--check",str(p));apply_private_patch(tree,p,reverse=True)
                need(regular(f)==before_shelf and (regular(tree/HELPER) if (tree/HELPER).exists() else None)==before_helper,"exact independent reversible delta")
            need(regular(f)==base and path_inventory(tree)=={SHELF},"exact original baseline reversal")
    need(after[0]==after[1],"both original patch orders exactly commute")
    return after[0]
def extract_check(root,ref,final,e1,e6,corrected,g,extractor_01,extractor_06):
    combined=final[SHELF]
    begin=BOUNDARY;end=b"// End visible reading\n"
    need(combined.count(begin)==combined.count(end)==1,"unique actual E01 extract anchors")
    result=b"import Foundation\n\n"+combined.split(begin,1)[1].split(end,1)[0]
    need(result==extractor_01.extract_bytes(e1[SHELF]) and sha(result)==EXTRACT01,"same actual E01 pure VisibleReading bytes")
    # Local isolated module only. Preserve all historical PINS in committed
    # source; its exact full-shelf input changes here, not any extracted bytes.
    need(extractor_06.PINS[SHELF]==POST06 and len(extractor_06.PINS)==7,"exact old E06 extractor contract")
    pins={**extractor_06.PINS,SHELF:POST}
    expected={**e6.EXTRACTS,Path(corrected.LAYOUT).name:corrected.LAYOUT_SHA}
    need(len(expected)==8 and final[corrected.LAYOUT] is not None and sha(final[corrected.LAYOUT])==corrected.LAYOUT_SHA,"actual corrected ReaderLayout dependency")
    with tempfile.TemporaryDirectory(prefix="compose-host-extract-") as t:
        tree=Path(t).resolve()
        for n,h in {**pins,corrected.LAYOUT:corrected.LAYOUT_SHA}.items():
            raw=final[n] if n in final else g.source_input(root,ref,n,h)
            need(sha(raw)==h,"exact merged host dependency "+n)
            path=tree/n;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        old_pins=extractor_06.PINS
        try:
            extractor_06.PINS=pins;values=extractor_06.render(tree)
        finally:extractor_06.PINS=old_pins
        values[Path(corrected.LAYOUT).name]=regular(tree/corrected.LAYOUT)
        need(hashes(values)==expected and extractor_06.PINS[SHELF]==POST06,"all eight corrected E06 host source bytes unchanged")
    return dict(e01=EXTRACT01,e06=expected)
def load(root,ref):
    source_pins(root,ref)
    b=module(root,ref,BASE,"compose_base")
    a=module(root,ref,E01,"compose_e01")
    e=module(root,ref,E06,"compose_e06")
    c=module(root,ref,CORRECTED,"compose_e06_host_dependency")
    _,_,_,_,old,base,_,prior,g,_,filelists=b.load(root,ref)
    _,_,_,one,map01,_,_,_,extractor01=a.load(root,ref)
    _,_,_,six,_,map06,_,_,_,extractor06=e.load(root,ref)
    need(len(prior)==36 and mapsha(prior)==MAP36 and prior[SHELF]==PRE and mapsha(map01)==MAP01 and mapsha(map06)==MAP06,"actual prior and independent source maps")
    expected={**prior,SHELF:POST,HELPER:HELPER_SHA}
    need(len(expected)==37 and mapsha(expected)==MAP37,"exact merged37 source map")
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=base.reconstruct(rr,rf)
            init01,f01=one.reconstruct(rr,rf)
            init06,f06=six.reconstruct(rr,rf)
            need(initial==init01 and init06=={**initial,HELPER:None} and hashes(final)==prior and hashes(f01)==map01 and hashes(f06)==map06,"exact original and standalone source maps")
            need({n for n in f01 if f01[n]!=final[n]}=={SHELF} and {n for n in f06 if n not in final or f06[n]!=final[n]}=={SHELF,HELPER},"only two independent source deltas")
            combined=apply_orders(rr,rf,final[SHELF],f01[SHELF],f06[SHELF],f06[HELPER])
            final={**final,SHELF:combined,HELPER:f06[HELPER]}
            need(hashes(final)==expected,"exact full merged37, prior other 35 unchanged")
            extract_check(rr,rf,final,f01,e,c,g,extractor01,extractor06)
            return {**initial,HELPER:None},final
    return old,Overlay(),g,expected,filelists
def report(ref,expected):
    need(mapsha(expected)==MAP37,"exact merged report")
    return dict(version="E01-E06-PERSONALSHELF-COMPOSITION-1",ref=ref,actualBaseline=ACTUAL,previousMap=MAP36,e01Map=MAP01,e06Map=MAP06,combinedMap=MAP37,paths=37,changed={SHELF:POST,HELPER:HELPER_SHA},sourceOnly=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","verify"));p.add_argument("--ref",required=True);a=p.parse_args()
    root=Path.cwd().resolve();old,follow,g,expected,_=load(root,a.ref)
    if a.mode=="check":follow.reconstruct(root,a.ref)
    elif a.mode=="prepare":old.prepare(root,a.ref,follow,g)
    else:old.verify_prepared(root,a.ref,follow,g)
    print("E01_E06_PERSONALSHELF_COMPOSITION_SOURCE_ONLY",a.mode,json.dumps(report(a.ref,expected),sort_keys=True),flush=True)
if __name__=="__main__":main()
