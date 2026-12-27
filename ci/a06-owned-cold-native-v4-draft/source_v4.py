"""V4 exact prior native33 + one product precision row + one real-user XCTest."""
import argparse,hashlib,json,stat,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
CI=Path(__file__).resolve().parents[1]
DIR="ci/a06-owned-cold-native-v4-draft"
V3="ci/a06-owned-cold-native-v3-draft"
PRECISION="ci/a06-precision-step-draft"
PRODUCT="DuoReader/LampSettings.swift"
EXPERIMENT="a06-owned-real-files-cold-v4"
FIXTURE="bb7c311ec3802db2247591185076cfa48eea06b11109b75404d06b281e9c7f10"
PRE="5da9baea3de96b7fffbec278d5d47ddeabfba6224f9ac9b2503ddd3e0e84d0ce"
POST="e5198ef70aea4133968a1df469faf0996f57fcf2eeffc541795c4222bfc24136"
FINAL_MAP="7147dcfa60f09ad9fb394a9dadbd259d72ce7a5c64270c2c93da28f58616456f"
HOST_SHA="3b469806dab648e5838fd005f1215c12eadeb3413038274de14fd315b61950be"
FAILED="4895befbd3d3bcb4fd5e54b7b62023e3ce47f5b8"
FAILED_TREE="91dbd2a7b5ec5eb8adb5b24f3ece640f31878544"
FAILED_WORKFLOW=".github/workflows/duo-a06-owned-real-files-cold-v3.yml"
FAILED_SHA="a9a8baa16715c47254fe462285823b513e144a0b21279ce59c853fa1b9c234ff"
FREEZE="b086349f3e96e3dce4c37b755276005bcc203709"
FREEZE_TREE="57f4bf4343c9619867e2bb10cc1c93218286a6dd"
PINS={
 V3+"/source_v3.py":"ab9ed213987f5fcccf70c065ebac9c684464bb37a02baf26fe87738c2dd44ec0",
 V3+"/v3.py":"a8d00d73970f4680abad642f712d8e85b4e58075493e110492d81423eba724e0",
 V3+"/run.sh":"64806dae7ea7aa21d20aa82a255fe19e022b02d08ffe451353b4dc3bd2fb385a",
 V3+"/OwnedReadingAppearanceColdTests.swift":"c581d8f075d928143babb3bfc99b7b33e2e77fba75e3472b14617bf86ef3256b",
 PRECISION+"/manifest.json":"b4863e5d5f0e54054f214fbf38cc081feeed0180dbf46c45c8818a56adb6672f",
 PRECISION+"/precision.patch":"09c11dc798a5d10302ceb7cd3dc9fca65a46ee5fc513b14932fe8bc57a5879dd",
 PRECISION+"/Fixture.swift.in":"c58bd9dc159ffe78e9f7cd75d794de9d093484cbd113317542d1cdf1aa3f5ec3",
 DIR+"/OwnedReadingAppearanceColdTests.swift":FIXTURE,
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(x):return sha(json.dumps(x,sort_keys=True,separators=(",",":")).encode())
def regular(p,h):
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(p.read_bytes())==h,"exact V4 support "+p.name)
    return p.read_bytes()
for p,h in PINS.items():regular(CI.parent/p,h)
sys.path.insert(0,str(CI/"a06-owned-cold-native-v3-draft"))
import source_v3 as src3
legacy=src3.legacy
M=src3.M
NEW={**src3.NEW,PRODUCT:POST,legacy.TEST_PATH:FIXTURE}
pm=json.loads(regular(CI.parent/(PRECISION+"/manifest.json"),PINS[PRECISION+"/manifest.json"]))
need(len(NEW)==33 and mapsha(NEW)==FINAL_MAP and src3.NEW[PRODUCT]==pm["oldMap"][PRODUCT]==PRE and pm["newMap"][PRODUCT]==POST,"exact distinct native33 (not combined36) scope")
def patch_product(g,before,patch):
    need(sha(before)==PRE and sha(patch)==pm["patchSHA"],"exact native LampSettings/precision patch identity")
    with tempfile.TemporaryDirectory(prefix="a06-v4-precision-") as t:
        work=Path(t);tree=work/"tree";f=tree/PRODUCT;f.parent.mkdir(parents=True);f.write_bytes(before);f.chmod(0o644)
        pf=work/"precision.patch";pf.write_bytes(patch)
        scope={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(pf)).split(b"\0") if x}
        need(scope=={PRODUCT},"exact one product delta")
        g.git(tree,"apply","--check","--whitespace=error",str(pf));g.git(tree,"apply","--whitespace=error",str(pf))
        after=g.regular(f);need(stat.S_IMODE(f.lstat().st_mode)==0o644 and sha(after)==POST,"exact precision postimage")
        need({str(x.relative_to(tree)) for x in tree.rglob("*") if x.is_file() or x.is_symlink()}==scope,"exact patch files")
        g.git(tree,"apply","--reverse","--check",str(pf));g.git(tree,"apply","--reverse",str(pf));need(g.regular(f)==before,"exact reversible precision delta")
        return after
def reconstruct(root,ref,prepared=False):
    old,g,first,m,initial,final,capture=src3.reconstruct(root,ref,prepared)
    for commit,tree in ((FAILED,FAILED_TREE),(FREEZE,FREEZE_TREE)):
        g.git(root,"merge-base","--is-ancestor",commit,ref)
        need(g.git(root,"show","-s","--format=%T",commit).decode().strip()==tree,"exact V4 frozen input tree")
    need(sha(g.blob(root,FAILED,FAILED_WORKFLOW))==FAILED_SHA,"actual V3 failed workflow identity")
    g.source_input(root,ref,FAILED_WORKFLOW,FAILED_SHA)
    need(g.git(root,"ls-tree","-r",ref,"--",PRECISION)==g.git(root,"ls-tree","-r",FREEZE,"--",PRECISION),"exact precision source package")
    for p,h in PINS.items():
        g.source_input(root,ref,p,h)
        if p.startswith(PRECISION+"/"):need(sha(g.blob(root,FREEZE,p))==h,"exact frozen precision bytes")
    before=dict(final);need(len(before)==33 and {n:sha(b) for n,b in before.items()}==src3.NEW,"exact prior V3 native source")
    final[PRODUCT]=patch_product(g,before[PRODUCT],g.source_input(root,ref,PRECISION+"/precision.patch",pm["patchSHA"]))
    final[legacy.TEST_PATH]=g.source_input(root,ref,DIR+"/OwnedReadingAppearanceColdTests.swift",FIXTURE)
    need({n for n,b in final.items() if before[n]!=b}=={PRODUCT,legacy.TEST_PATH} and {n:sha(b) for n,b in final.items()}==NEW,"exact same native33 only precision product and XCTest delta")
    return old,g,first,m,initial,final,capture
def host_source(root,ref,final,g,out):
    before=g.regular(root/PRODUCT);need(before==final[PRODUCT] and sha(before)==POST,"actual prepared precision source")
    text=before.decode();prefix="private enum PaperBrightnessPrecision {";suffix="struct ReaderServiceDesk: View {"
    need(text.count(prefix)==text.count(suffix)==1,"exact helper boundaries")
    helper=text[text.index(prefix):text.index(suffix)]
    need(sha(helper.encode())==pm["helperSHA"],"exact actual product helper")
    template=g.source_input(root,ref,PRECISION+"/Fixture.swift.in",PINS[PRECISION+"/Fixture.swift.in"]).decode()
    need(template.count("@@HELPER@@")==1,"exact reviewed pure fixture")
    raw=template.replace("@@HELPER@@",helper.rstrip()).encode();need(sha(raw)==HOST_SHA,"exact extracted native precision fixture")
    target=out.resolve();need(root.resolve()!=target and root.resolve() not in target.parents,"fixture outside checkout")
    with target.open("xb") as f:f.write(raw)
    print("A06_PRECISION_HOST_SOURCE",HOST_SHA,flush=True)
def prepare(root,ref):
    old,g,_,m,initial,final,capture=reconstruct(root,ref)
    class NativeOverlay:
        def reconstruct(self,rr,rf):return initial,final
    old.prepare(root,ref,NativeOverlay(),g)
    for n,b in capture.items():
        need(sha(g.regular(root/n))==m["pins"][n],"capture preimage drift");(root/n).write_bytes(b)
    print("A06_SOURCE_PREPARED",EXPERIMENT,FIXTURE,flush=True)
def verify_generated(root,ref,prior_hashes=None):
    _,g,first,_,initial,final,capture=reconstruct(root,ref,True)
    for n,b in capture.items():need(g.regular(root/n)==b,"prepared capture drift")
    class Proxy:
        def __getattr__(self,k):return getattr(g,k)
        def reconstruct(self,rr,rf):return initial,final
    first.audit.gate=Proxy()
    return first.audit.verify(root,ref,prior_hashes)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","host-source","audit-before","audit-after"));p.add_argument("--ref",required=True);p.add_argument("--out",type=Path);a=p.parse_args();root=Path.cwd()
    if a.mode=="host-source":
        need(a.out is not None,"fresh external fixture path")
        _,g,_,_,_,final,_=reconstruct(root,a.ref,True);host_source(root,a.ref,final,g,a.out)
    elif a.mode=="prepare":
        need(a.out is None,"one mode");prepare(root,a.ref)
    else:
        need(a.out is None,"one mode")
        path=root/"citation-proof/a06-generated.json"
        prior=json.loads(path.read_text()) if a.mode=="audit-after" else None
        result=verify_generated(root,a.ref,prior)
        if a.mode=="audit-before":
            with path.open("x") as stream:json.dump(result,stream,sort_keys=True)
        print("A06_GENERATED_SCOPE",a.mode,flush=True)
