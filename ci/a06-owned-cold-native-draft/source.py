"""Exact source preparation for one real owned appearance Files/cold case."""
import hashlib,importlib.util,json,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/a06-owned-cold-native-draft"
PRIOR="ci/d07-directory-entry-followup/run.py"
PRIOR_SHA="a469bc7507ab4dc1b822cc4221fb40d6bee85beeb170b888495e7ea47c1a734e"
PATCH="ci/a06-owned-appearance-ordered-draft/owned-appearance-after-second-batch.patch"
TEST_PATH="DuoReaderUITests/OwnedReadingAppearanceTests.swift"
LIBRARY="DuoReader/LibraryView.swift";SHELF="DuoReader/PersonalShelf.swift"
PREFERENCE_CALLBACK="Library/Application Support/a06-files-observed"
CASE="DuoReaderUITests/OwnedReadingAppearanceTests/testRealFilesTXTSharedAppearanceCold"
EXPERIMENT="a06-owned-real-files-cold-v1"
MANIFEST_SHA="38ec05ec4bd1f45340d3b8631633eb93b22a77fe8c0b315ffce0b06d5dbcb58b"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def once(s,a,b):
    need(s.count(a)==1,"exact passive source anchor drift");return s.replace(a,b,1)
def instrument(final,fixture,library):
    final=dict(final);final[LIBRARY]=library
    def after(n,statement,name):
        text=final[n].decode();indent=statement[:len(statement)-len(statement.lstrip())]
        line='try? Data([1]).write(to: FileManager.default.temporaryDirectory.appendingPathComponent("d09-'+name+'"), options: .atomic)'
        final[n]=once(text,statement,statement+"\n"+indent+line).encode()
    after(LIBRARY,"                localPickerOpen = true","handoff")
    after(SHELF,"        picker.delegate = context.coordinator","created")
    after(SHELF,"            resolve(nil)","cancelled")
    after(LIBRARY,"            // Includes a swipe dismissal without a document-picker delegate call.","dismissed")
    old="                collection.receive(urls)"
    # Passive exact selection observation, including a durable duplicate
    # check, with no file access/open/receive added beyond the real callback.
    text=final[LIBRARY].decode()
    final[LIBRARY]=once(text,old,old+'''
                let matched = urls.count == 1 && urls[0].isFileURL && urls[0].lastPathComponent == "OrbitHarbor.txt"
                let marker = FileManager.default.temporaryDirectory.appendingPathComponent("d09-selected")
                try? Data((matched ? "single-match" : "other").utf8).write(to: marker, options: .atomic)
                let durable = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("a06-files-observed")
                let wasObserved = FileManager.default.fileExists(atPath: durable.path)
                try? Data((wasObserved ? "duplicate" : (matched ? "single-match" : "other")).utf8).write(to: durable, options: .atomic)''').encode()
    final[TEST_PATH]=fixture
    return final
def capture_sources(rec,dec):
    s=rec.decode();s=once(s,'event(name, "request", display=screen, runner=float(start.read_text()))','event(name, "request", display=screen, codec="hevc", runner=float(start.read_text()))')
    s=once(s,'"--codec=h264"','"--codec=hevc"')
    d=dec.decode();d=once(d,'["01-categories", "02-tools"]','["01-export", "02-import"]')
    d=once(d,"kCVPixelFormatType_32BGRA","kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange")
    return {'ci/record_shelf76.py':s.encode(),'ci/phone_decode.swift':d.encode()}
def load(root,ref,verify_manifest=True,prepared=False):
    root=Path(root).resolve()
    p=root/PRIOR
    raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+PRIOR],timeout=30)
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(p.read_bytes())==sha(raw)==PRIOR_SHA,"actual second source gate drift")
    spec=importlib.util.spec_from_file_location("a06_prior_second",p);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    old_prior,old,base,m,g,first=prior.load(root,ref)
    actual="f3452710e0748055f2738935a79a9ad3752800af"
    g.git(root,"merge-base","--is-ancestor",actual,ref)
    if verify_manifest:
        raw=(root/DIR/"manifest.json").read_bytes();need(sha(raw)==MANIFEST_SHA,"A06 manifest drift")
        manifest=json.loads(raw)
        g.source_input(root,ref,DIR+"/manifest.json",MANIFEST_SHA)
        g.git(root,"merge-base","--is-ancestor",manifest["source_anchor"],ref)
        for path,h in manifest["pins"].items():
            if prepared and path in manifest["capture_post"]:
                need(sha(g.blob(root,ref,path))==h and sha(g.regular(root/path))==manifest["capture_post"][path],"reviewed disposable capture drift")
            else:g.source_input(root,ref,path,h)
        original=g.blob(root,actual,manifest["actual_second_workflow"])
        need(sha(original)==manifest["actual_second_workflow_sha"],"actual second workflow drift")
        for path,h in manifest["historical84"].items():
            need(sha(g.blob(root,actual,path))==h,"historical input drift")
            g.source_input(root,ref,path,h)
    else:manifest=None
    return prior,old,base,g,first,manifest
def reconstruct(root,ref,base,g,fixture,manifest=None):
    initial,final=base.reconstruct(root,ref,fixture_bytes=False)
    need(len(initial)==len(final)==30,"actual final30 source")
    if manifest:need(initial==manifest["previous_initial"] and {n:sha(b) for n,b in final.items()}==manifest["previous_final"],"exact final30 predecessor")
    patch=g.blob(root,ref,PATCH);need(sha(patch)=="04465cb55a3c2b91d8ff6c7dc9d596477932931092afb4f334b0b2c38568c8c5","A06 ordered patch")
    with tempfile.TemporaryDirectory(prefix="a06-native-source-") as t:
        work=Path(t);tree=work/"tree";tree.mkdir();p=work/"a06.patch";p.write_bytes(patch)
        names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(p)).split(b"\0") if x}
        need(names=={"DuoReader/PersonalShelf.swift","DuoReader/LampSettings.swift","DuoReader/OwnedReadingAppearance.swift"},"A06 exact scope")
        pre={};post={}
        for n in names:
            dst=tree/n;dst.parent.mkdir(parents=True,exist_ok=True)
            if n in final:dst.write_bytes(final[n]);dst.chmod(0o644);pre[n]=sha(final[n])
            else:need(g.blob(root,ref,n,True) is None,"new A06 path present");initial[n]=None;pre[n]=None
        g.git(tree,"apply","--check","--whitespace=error",str(p));g.git(tree,"apply","--whitespace=error",str(p))
        for n in names:
            b=g.regular(tree/n);need(stat.S_IMODE((tree/n).lstat().st_mode)==0o644,"A06 source mode")
            final[n]=b;post[n]=sha(b)
    need(len(final)==31,"exact A06 product scope")
    if manifest:need(pre==manifest["a06_pre"] and post==manifest["a06_post"],"A06 ordered pins")
    library=g.blob(root,ref,LIBRARY);need(LIBRARY not in final and TEST_PATH not in final and g.blob(root,ref,TEST_PATH,True) is None,"observer/test scope")
    initial[LIBRARY]=sha(library);initial[TEST_PATH]=None
    final=instrument(final,fixture,library)
    need(len(initial)==len(final)==33,"exact observer/test scope")
    capture=capture_sources(g.blob(root,ref,"ci/record_shelf76.py"),g.blob(root,ref,"ci/phone_decode.swift"))
    if manifest:
        need(initial==manifest["initial"] and {n:sha(b) for n,b in final.items()}==manifest["final"],"final exact native source pins")
        need({n:sha(b) for n,b in capture.items()}==manifest["capture_post"],"capture source pins")
    return initial,final,capture,pre,post
def prepare(root,ref):
    prior,old,base,g,first,m=load(root,ref)
    fixture=g.source_input(root,ref,DIR+"/OwnedReadingAppearanceColdTests.swift",m["fixture_sha"])
    initial,final,capture,_,_=reconstruct(root,ref,base,g,fixture,m)
    class NativeOverlay:
        def reconstruct(self,rr,rf):return initial,final
    old.prepare(root,ref,NativeOverlay(),g)
    for n,b in capture.items():
        need(sha(g.regular(root/n))==m["pins"][n],"capture preimage drift");(root/n).write_bytes(b)
    print("A06_SOURCE_PREPARED",EXPERIMENT,m["fixture_sha"],flush=True)
def verify_generated(root,ref,prior_hashes=None):
    prior,old,base,g,first,m=load(root,ref,prepared=True)
    fixture=g.source_input(root,ref,DIR+"/OwnedReadingAppearanceColdTests.swift",m["fixture_sha"])
    initial,final,capture,_,_=reconstruct(root,ref,base,g,fixture,m)
    for n,b in capture.items():need(g.regular(root/n)==b,"prepared capture source drift")
    class Proxy:
        def __getattr__(self,key):return getattr(g,key)
        def reconstruct(self,rr,rf):return initial,final
    first.audit.gate=Proxy()
    return first.audit.verify(root,ref,prior_hashes)

if __name__=="__main__":
    import argparse
    a=argparse.ArgumentParser();a.add_argument("mode",choices=("prepare","audit-before","audit-after"));a.add_argument("--ref",required=True);args=a.parse_args()
    root=Path.cwd()
    if args.mode=="prepare":prepare(root,args.ref)
    else:
        path=root/"citation-proof/a06-generated.json"
        prior=json.loads(path.read_text()) if args.mode=="audit-after" else None
        result=verify_generated(root,args.ref,prior)
        if args.mode=="audit-before":
            with path.open("x") as stream:json.dump(result,stream,sort_keys=True)
        print("A06_GENERATED_SCOPE",args.mode,flush=True)
