"""Exact revised A02 same36 product + one midpoint XCTest and passive observer only."""
import argparse,hashlib,importlib.util,json,re,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/a02-midpoint-ui-draft";SOURCE="ci/a02-first-hint-persistence-draft"
FREEZE="37f6f1cc5aa9b64b36d424a9ac968fb81e977ea4";TREE="b129a27b6e386da3472de7ca1e7ee1a78b8724b1"
CASE="DuoReaderUITests/A02MidpointHintUITests/testPhoneHintMidpointTerminateAndColdSeenSuppression"
UI="DuoReaderUITests/A02MidpointHintUITests.swift";UI_SOURCE=DIR+"/A02MidpointHintUITests.swift";PAPER="DuoReader/PaperTools.swift"
MAP36="cd3c8fb3484e096e80addd13103289b5bbcc73d54b1e420d736c4d55f809d5f7";MAP37="01850105601c6eb6ab49f45fad0b51fdd12bfb6c1b6872d8553d9912cc69f3fc"
PRE="c41520a086601fdf4e093d54c8b34255c8a84765ac4bb23a0135482bd3d5f9ed";PRODUCT_POST="eda15c4ff424950f7c1de4e32a7ba389d2ca416d7fafac31af51864be0be18a0";OBS_POST="4a6a67c47ad84d75a57d464448f6abdc88a4d98a25bad9f316b619c494131c36"
PATCH=SOURCE+"/a02-first-hint-after36.patch";OBS=DIR+"/midpoint-observer.patch"
PINS={
 SOURCE+"/prepare.py":"94b40af1309eb368aab0360427870caf4b53b37d70475a73822cc612a739041e",
 SOURCE+"/README.md":"b0151cb87c00a9b84400247c16ded450de6d4f6eed81b1c594d7d9b70a62be48",
 SOURCE+"/PaperHintChecks.swift":"f50408bd4b2f0f85868ab27d4ad58822e1b854e3a1a48b620504dd7b47dbef56",
 SOURCE+"/test_source.py":"19f7f2b096a9f4bae3302976846d2879e2627c9a38c8af5da0ea7387a13668ac",
 PATCH:"975a819c816df3dd28e5392292b2057afbffea00d1ecb28af1edec6f3218c3bf",
 OBS:"e393880112655a95b61a16419c7a98e47504b08e03adf365fdc506cee738cdae",
 UI_SOURCE:"96e2c2f3af84fd80b4b7f66b3151d1bab97a0a539b8502061fc7df2abc5b843f",
 "ci/a02-first-hint-draft/A02FirstHintUITests.swift":"af1030e2bf3a3f96a1ed1b75a49a8e7f004f0711f3a7956efd8f23f78c6cbab0",
 "ci/a02-first-hint-draft/first-hint-observer.patch":"f32bbffe1c55f9564ac133098fe44fb2950c980bd79228b1e6cdb7a598d2db03",
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=90)
def pin(root,ref,name):
    file=root/name;raw=file.read_bytes()
    need(file.resolve()==file and file.is_file() and not file.is_symlink() and file.stat().st_nlink==1 and sha(raw)==PINS[name] and git(root,"ls-tree",ref,"--",name).startswith(b"100644 blob ") and git(root,"show",ref+":"+name)==raw,"exact source "+name)
    if name not in (OBS,UI_SOURCE):need(git(root,"show",FREEZE+":"+name)==raw,"frozen A02 input "+name)
    return raw
def load(root,ref):
    root=Path(root).resolve()
    need(root==Path.cwd().resolve() and re.fullmatch("[0-9a-f]{40}",ref) and git(root,"rev-parse","HEAD").decode().strip()==ref,"exact checkout/ref")
    git(root,"merge-base","--is-ancestor",FREEZE,ref);need(git(root,"rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"exact A02 source freeze")
    need(git(root,"ls-tree","-r",ref,"--",SOURCE)==git(root,"ls-tree","-r",FREEZE,"--",SOURCE),"exact A02 source package")
    for n in PINS:pin(root,ref,n)
    p=root/(SOURCE+"/prepare.py");spec=importlib.util.spec_from_file_location("a02_midpoint_base",p);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
    _,old,follow,g,initial,final,expected=a.reconstruct(root,ref)
    need(len(expected)==36 and mapsha(expected)==MAP36 and expected[PAPER]==PRODUCT_POST and sha(final[PAPER])==PRE and g.blob(root,ref,UI,True) is None,"exact revised prior36")
    finalmap={**expected,PAPER:OBS_POST,UI:PINS[UI_SOURCE]}
    need(len(finalmap)==37 and mapsha(finalmap)==MAP37,"exact diagnostic37")
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=follow.reconstruct(rr,rf)
            need(len(initial)==len(final)==36 and sha(final[PAPER])==PRE,"exact prior36")
            before=final[PAPER]
            with tempfile.TemporaryDirectory(prefix="a02-midpoint-source-") as t:
                work=Path(t);tree=work/"tree";path=tree/PAPER;path.parent.mkdir(parents=True);path.write_bytes(before);path.chmod(0o644)
                for name,want in ((PATCH,PRODUCT_POST),(OBS,OBS_POST)):
                    patch=work/"candidate.patch";patch.write_bytes(pin(rr,rf,name))
                    scope={x.split(b"\t",2)[2].decode() for x in git(tree,"apply","--numstat","-z",str(patch)).split(b"\0") if x}
                    need(scope=={PAPER},"one PaperTools patch")
                    preimage=path.read_bytes();git(tree,"apply","--check","--whitespace=error",str(patch));git(tree,"apply","--whitespace=error",str(patch))
                    postimage=path.read_bytes();need(sha(postimage)==want,"exact ordered PaperTools postimage")
                    git(tree,"apply","--reverse","--check",str(patch));git(tree,"apply","--reverse",str(patch));need(path.read_bytes()==preimage,"exact reversible product or observer patch")
                    git(tree,"apply","--whitespace=error",str(patch));need(path.read_bytes()==postimage,"exact reapplication")
                need({str(p.relative_to(tree)) for p in tree.rglob("*") if p.is_file() or p.is_symlink()}=={PAPER},"no extra source output")
                final[PAPER]=path.read_bytes()
            initial[UI]=None;final[UI]=pin(rr,rf,UI_SOURCE)
            need(len(initial)==len(final)==37 and {n:sha(b) for n,b in final.items()}==finalmap,"all37 exact source")
            return initial,final
    return old,Overlay(),g,finalmap
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","verify"));p.add_argument("--ref",required=True);a=p.parse_args()
    root=Path.cwd().resolve();old,follow,g,m=load(root,a.ref)
    if a.mode=="check":follow.reconstruct(root,a.ref)
    elif a.mode=="prepare":old.prepare(root,a.ref,follow,g)
    else:old.verify_prepared(root,a.ref,follow,g)
    print("A02_MIDPOINT_SOURCE_ONLY",a.mode,mapsha(m),flush=True)
