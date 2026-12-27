"""Source-only exact B02 37 plus one malformed movie resource and native test."""
import argparse,hashlib,importlib.util,json,os,stat,struct,subprocess as sp
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD="ci/b02-canopy-37-compile-draft/run.py"
OLD_REF="3ad69e3740e5b8a511213b250d434ad4452cbe85";OLD_TREE="54d830f19e7c8b46cd4fd9cd2c3bcecace4b534f"
ACTUAL="922ce6d263fb3f6fbbc8596d92365a7570ec26f7";ACTUAL_TREE="b9942e0fde48b382f1dd550fdc5bb9f7a66c34bc"
REF="74054ba123160bc1132542816987e404f70f0665";TREE="406410481e846c01c624e2fc45b054bad5300c98"
ASSET="DuoReader/Genesis.mp4";ASSET_SHA="351a09948bf9865acb613033ca6da0cf7d187419b26a0d287a6a1894c871924e"
FIXTURE="DuoReaderUITests/B02RealCanopyFailureUITests.swift";FIXTURE_SHA="bfbab703322c37c070680405718fc77092339f88d02d777b908c66cd77e8e5bf"
REST="DuoReader/Assets.xcassets/CanopyRest.imageset/CanopyRest.png";REST_SHA="1d36c17473221c17727a46d2e666d9875c3f72d6d65234119a91ef737a12473f"
BOOK="DuoReader/Assets.xcassets/BookCanopy.imageset/BookCanopy.png";BOOK_SHA="30a95150d6aa9356debbc6e1699afe25e5b04391f20001f026f254790fa0e82e"
BAD=struct.pack(">I4s4sI4s4s",24,b"ftyp",b"isom",0x200,b"isom",b"mp41")+struct.pack(">I4s",128,b"moov")
BAD_SHA="013c358de5807708bcb827084659b8d5de05c222e73350256ca41aabf1ecae0c"
B02_MAP="da4efb7f098d76759eea331bfc64f43439801eac5ffdd7959d2d901143b1d524"
B02_POST="36c22612419ed867089b042d3ece7b4892f36d850487d67966f5ef4c848057fb"
NATIVE_MAP="b22900c87a8575838ade077df0c985a71a20ac372f5161ed07a843d509c173c0"
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=180)
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def load(root,ref):
 root=Path(root).resolve();need(git(root,"rev-parse","HEAD").decode().strip()==ref,"exact checked-out ref")
 for r,t in ((OLD_REF,OLD_TREE),(ACTUAL,ACTUAL_TREE),(REF,TREE)):
  git(root,"merge-base","--is-ancestor",r,ref);need(git(root,"rev-parse",r+"^{tree}").decode().strip()==t,"exact historical source/actual tree")
 path=root/OLD;raw=path.read_bytes()
 need(path.is_file() and path.resolve()==path and path.stat().st_nlink==1 and raw==git(root,"show",ref+":"+OLD)==git(root,"show",OLD_REF+":"+OLD),"exact original B02 runner")
 actual_runner="ci/combined39-e06-b02-f05-a08-compile-draft/run.py"
 actual_raw=git(root,"show",ACTUAL+":"+actual_runner)
 need(sha(actual_raw)=="82943130b6f1fd8da91910c52c52d6f53389c9c72ab448ab15353aa055e76951" and B02_POST.encode() in actual_raw,"exact previously actual compiled B02 candidate identity")
 folder=OLD.rsplit("/",1)[0]
 need(git(root,"ls-tree","-r",ref,"--",folder)==git(root,"ls-tree","-r",OLD_REF,"--",folder),"exact old runner package")
 spec=importlib.util.spec_from_file_location("b02_native_prior",path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 base,prior,old,follow,prior_map,g,first,filelist,extractor=m.load(root,ref)
 need(len(prior_map)==37 and mapsha(prior_map)==B02_MAP and prior_map[m.PRODUCT]==B02_POST,"exact previously actual compiled B02 product source")
 for p,h in ((ASSET,ASSET_SHA),(REST,REST_SHA),(BOOK,BOOK_SHA)):
  need(sha(g.blob(root,ref,p))==sha(g.blob(root,REF,p))==h,"exact original source asset "+p)
 fixture=(HERE/Path(FIXTURE).name).read_bytes();need(sha(fixture)==FIXTURE_SHA and sha(BAD)==BAD_SHA and not g.blob(root,ref,FIXTURE,True),"exact isolated new fixture")
 class NativeOverlay:
  def reconstruct(self,rr,rf,fixture_bytes=False):
   initial,final=follow.reconstruct(rr,rf)
   need(len(initial)==len(final)==37 and mapsha({p:sha(b) for p,b in final.items()})==B02_MAP and ASSET not in final and FIXTURE not in final,"exact predecessor B02 map")
   need(sha(g.blob(rr,rf,ASSET))==ASSET_SHA and not g.blob(rr,rf,FIXTURE,True),"exact fault input preimage")
   output={**final,ASSET:BAD,FIXTURE:fixture}
   need(mapsha({p:sha(b) for p,b in output.items()})==NATIVE_MAP,"exact native-test 39 audited map")
   return {**initial,ASSET:ASSET_SHA,FIXTURE:None},output
 return old,follow,g,NativeOverlay()
def check(root,ref):
 old,follow,g,overlay=load(root,ref);initial,final=overlay.reconstruct(root,ref)
 hashes={p:sha(b) for p,b in final.items()}
 need(len(initial)==len(final)==39 and sum(n.startswith("DuoReader/") and n.endswith(".swift") for n in final)==36 and sum(n.startswith("DuoReaderUITests/") for n in final)==2,"exact 36App Swift +2XCT + one movie resource")
 print("B02_REAL_CANOPY_FAILURE_SOURCE_ONLY_OK",mapsha(hashes),flush=True)
 return hashes
def prepare(root,ref):
 old,follow,g,overlay=load(root,ref)
 # Existing proven scope checks still apply to all37 before adding the
 # explicit native-only fault resource and UI fixture. Only disposable clone.
 old.prepare(root,ref,follow,g)
 old.verify_prepared(root,ref,follow,g)
 need(sha(g.regular(root/ASSET))==ASSET_SHA and not os.path.lexists(root/FIXTURE),"exact resource/fixture input")
 (root/ASSET).write_bytes(BAD);(root/ASSET).chmod(0o644)
 with (root/FIXTURE).open("xb") as f:f.write((HERE/Path(FIXTURE).name).read_bytes())
 (root/FIXTURE).chmod(0o644)
 old.verify_prepared(root,ref,overlay,g)
 print("B02_REAL_CANOPY_FAILURE_PREPARED_OK",flush=True)
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare"));p.add_argument("--ref",required=True);a=p.parse_args()
 os.umask(0o077);root=Path.cwd()
 if a.mode=="check":check(root,a.ref)
 else:prepare(root,a.ref)
