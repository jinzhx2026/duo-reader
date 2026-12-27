"""Exact E01 same36 source + one native UI diagnostic; separate donor generation."""
import argparse, hashlib, importlib.util, json, re, subprocess as sp, sys
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/e01-imported-ui-draft"
SOURCE="ci/e01-imported-36-compile-draft"
FREEZE="4684cd2a7122c6645ff08d50972e7b9168a79f4e"
TREE="c04b3af57a4716087ab9f4cc39eca9bba4aea5cd"
MAP36="937767ef92eda580b85a4d20223908a761a27b4fdca38a7bc12a1e752eff761b"
UI="DuoReaderUITests/E01ImportedAnnotationUITests.swift"
CASE="DuoReaderUITests/E01ImportedAnnotationUITests/testActualFilesLongParagraphExactDoubleTap"
DONOR="ci/d09/Donor/Courier.swift"
PROJECT="ci/d09/Donor/project.yml"
ROUTE="ci/a06-owned-cold-native-v3-draft/OwnedReadingAppearanceColdTests.swift"
FIXTURE=DIR+"/E01HarborLong.txt"
UI_SOURCE=DIR+"/E01ImportedAnnotationUITests.swift"
PINS={
    SOURCE+"/README.md":"409fc906b043be1dbf9e559c4be5ad8053d99dd2c397bca34d3953ca5501951e",
    SOURCE+"/run.py":"ec1bb472191a0aa2381484336980e79facfb95a3ccdde99589327cd5d7514194",
    SOURCE+"/test_run.py":"e659bd8e841809e070a5a7d3c7218a15a6f5aa3a330aba69cc7510d1c134a5be",
    DONOR:"e19ed3bee49633996e1e7336b91c725b6a6360ea4f271096a087dee42ff2d2d0",
    PROJECT:"eb5cb70cff8641a3cf0a106f1acd940ea0128990ed36f932211deaf00360d157",
    ROUTE:"c581d8f075d928143babb3bfc99b7b33e2e77fba75e3472b14617bf86ef3256b",
    FIXTURE:"25e87b878c2a87206fc5c27d4664045024deb091ae908033b3601b4531fcfdd7",
    UI_SOURCE:"98e80efbec8660813fdd2d140a143b677e1b1291a1d66905f27dc3d202ad1860",
}
OLD_PAYLOAD='private let payload = Data("落潮时分，白鹭停在石桥尽头。\\n木船绕过浅滩，驶向灯塔。\\n".utf8)'
OLD_NAME='private let filename = "OrbitHarbor.txt"'
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def mapsha(m): return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=90)
def read_pin(root,ref,path):
    p=root/path; data=p.read_bytes()
    need(p.is_file() and not p.is_symlink() and p.resolve()==p and p.stat().st_nlink==1 and sha(data)==PINS[path] and
         git(root,"ls-tree",ref,"--",path).startswith(b"100644 blob ") and git(root,"show",ref+":"+path)==data,"exact source "+path)
    if path not in (FIXTURE,UI_SOURCE):
        need(git(root,"show",FREEZE+":"+path)==data,"frozen source "+path)
    return data
def fixture(root,ref):
    raw=read_pin(root,ref,FIXTURE); text=raw.decode("utf-8")
    lines=text.splitlines()
    need([len(x) for x in lines]==[105,340,180] and all(x.strip()==x and any(c.isalnum() for c in x) for x in lines) and text=="\n".join(lines)+"\n","exact three no-split TXT paragraphs")
    ui=read_pin(root,ref,UI_SOURCE).decode("utf-8")
    found=re.search(r'    private let texts = \["([^"\n]+)",\n        "([^"\n]+)",\n        "([^"\n]+)"\]',ui)
    need(found is not None and list(found.groups())==lines,"exact UI fixture text")
    route=read_pin(root,ref,ROUTE).decode("utf-8")
    prefix=route[route.index("@MainActor\nfinal class"):route.index("    // Read the actual visible percent")]
    prefix="import XCTest\n\n"+prefix.replace("OwnedReadingAppearanceTests","E01ImportedAnnotationUITests").replace("OrbitHarbor","E01HarborLong")
    need(ui.startswith(prefix),"exact semantic Files donor/reader readiness reuse")
    return raw
def donor_bytes(root,ref):
    raw=fixture(root,ref); text=read_pin(root,ref,DONOR).decode("utf-8")
    need(text.count(OLD_PAYLOAD)==text.count(OLD_NAME)==1,"exact prior donor anchors")
    literal=json.dumps(raw.decode("utf-8"),ensure_ascii=False)
    result=text.replace(OLD_PAYLOAD,"private let payload = Data("+literal+".utf8)",1).replace(OLD_NAME,'private let filename = "E01HarborLong.txt"',1)
    need(result.count("E01HarborLong.txt")==1 and "OrbitHarbor.txt" not in result,"only fixture/name donor changes")
    return result.encode("utf-8"),read_pin(root,ref,PROJECT)
def load(root,ref):
    root=Path(root).resolve()
    need(root==Path.cwd().resolve() and git(root,"rev-parse","HEAD").decode().strip()==ref and re.fullmatch("[a-f0-9]{40}",ref),"exact checkout/ref")
    git(root,"merge-base","--is-ancestor",FREEZE,ref)
    need(git(root,"rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"exact E01 strict36 freeze")
    need(git(root,"ls-tree","-r",ref,"--",SOURCE)==git(root,"ls-tree","-r",FREEZE,"--",SOURCE),"frozen strict36 package")
    for path in PINS:read_pin(root,ref,path)
    fixture(root,ref); donor_bytes(root,ref)
    spec=importlib.util.spec_from_file_location("e01_strict36",root/(SOURCE+"/run.py"));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    base,prior,old,follow,map36,g,first,filelist,extractor=m.load(root,ref)
    need(len(map36)==36 and mapsha(map36)==MAP36 and g.blob(root,ref,UI,True) is None,"exact E01 same36 and new XCTest")
    finalmap={**map36,UI:PINS[UI_SOURCE]}
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=follow.reconstruct(rr,rf,fixture_bytes=fixture_bytes)
            need(len(initial)==len(final)==36 and {n:sha(b) for n,b in final.items()}==map36,"exact E01 same36")
            initial[UI]=None; final[UI]=read_pin(rr,rf,UI_SOURCE)
            need(len(initial)==len(final)==37 and {n:sha(b) for n,b in final.items()}==finalmap,"exact only one new XCTest")
            return initial,final
    return old,Overlay(),g,finalmap
def emit_donor(root,ref,out):
    load(root,ref)
    out=Path(out).resolve()
    need(out!=root and root not in out.parents and not out.exists(),"fresh separate donor folder")
    code,project=donor_bytes(root,ref)
    out.mkdir(mode=0o700)
    for n,b in (("Courier.swift",code),("project.yml",project)):
        with (out/n).open("xb") as f:f.write(b)
    print("E01_DONOR_SOURCE_ONLY",sha(code),sha(project),PINS[FIXTURE],flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","verify","donor"));p.add_argument("--ref",required=True);p.add_argument("--out",type=Path);a=p.parse_args()
    root=Path.cwd().resolve()
    if a.mode=="donor":
        need(a.out is not None,"fresh external donor directory required");emit_donor(root,a.ref,a.out);return
    need(a.out is None,"unexpected output")
    old,follow,g,finalmap=load(root,a.ref)
    if a.mode=="check":follow.reconstruct(root,a.ref)
    elif a.mode=="prepare":old.prepare(root,a.ref,follow,g)
    else:old.verify_prepared(root,a.ref,follow,g)
    print("E01_IMPORTED_UI_SOURCE_ONLY",a.mode,mapsha(finalmap),flush=True)
if __name__=="__main__":main()
