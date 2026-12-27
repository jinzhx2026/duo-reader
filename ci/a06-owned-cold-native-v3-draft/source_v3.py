"""Exact V1/V2 source preparation with only the reviewed feedback XCTest replaced."""
import argparse,hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
CI=Path(__file__).resolve().parents[1]
DIR="ci/a06-owned-cold-native-v3-draft"
OLD="ci/a06-owned-cold-native-draft"
EXPERIMENT="a06-owned-real-files-cold-v3"
FIXTURE="c581d8f075d928143babb3bfc99b7b33e2e77fba75e3472b14617bf86ef3256b"
HELPER="1c05502264fe9576fb1f6d817f23e6ea951500eab9c32a0ca9064b015cb0d0e5"
FINAL_MAP="905ab85319181feb6540b097a3021da36d02780f34c58d4c1c50f5c6baafb125"
FAILED="1ff317b94f95b86d3de131d162b1b682451848d7"
FAILED_TREE="6e2e558621f3eb3786dd5e50d9a4499084e6ca59"
FAILED_WORKFLOW=".github/workflows/duo-a06-owned-real-files-cold-v2.yml"
FAILED_SHA="fef7b79245534771e1290cb42003dd4f8eee9b39d66a3802d803bb17a50e51f6"
PINS={
 OLD+"/source.py":"094ceb811d5030a6ec314759fb395e96054c5aec451126511013919676374da5",
 OLD+"/native.py":"b1cc1ef734aad85faf5d85c2f56667a73719079dcbc96fc2cda8b7be216eb8f4",
 OLD+"/manifest.json":"38ec05ec4bd1f45340d3b8631633eb93b22a77fe8c0b315ffce0b06d5dbcb58b",
 OLD+"/OwnedReadingAppearanceColdTests.swift":"966f35890c70c2c0e5177de361b86840515fdb3c03f4b5d63d9857b54f95cff2",
 "ci/a06-owned-cold-native-v2-draft/v2.py":"62ad8c09d08d40b73a285568ecb9488710589ee6955c8d4d64761604bbb5d170",
 "ci/a06-owned-cold-native-v2-draft/run.sh":"b87df612f206840dbbb0722a49c2ac92612252750f56c9ad76f4b32c3ca8ff07",
 DIR+"/OwnedReadingAppearanceColdTests.swift":FIXTURE,
 DIR+"/OwnedBrightnessFeedback.swift":HELPER,
 DIR+"/OwnedBrightnessFeedbackChecks.swift":"5e8c8494b0dbaeead2495d06fa591da1974d6988b35355cdd2a9fb131001a3b3",
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(x):return sha(json.dumps(x,sort_keys=True,separators=(",",":")).encode())
def regular(p,h):
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(p.read_bytes())==h,"exact V3 support "+p.name)
    return p.read_bytes()
for p,h in PINS.items():regular(CI.parent/p,h)
sys.path.insert(0,str(CI/"a06-owned-cold-native-draft"))
import source as legacy
M=json.loads(regular(CI.parent/(OLD+"/manifest.json"),PINS[OLD+"/manifest.json"]))
NEW={**M["final"],legacy.TEST_PATH:FIXTURE}
need(len(NEW)==33 and mapsha(NEW)==FINAL_MAP,"exact V3 changed-source map")
def reconstruct(root,ref,prepared=False):
    prior,old,base,g,first,m=legacy.load(root,ref,prepared=prepared)
    g.git(root,"merge-base","--is-ancestor",FAILED,ref)
    need(g.git(root,"show","-s","--format=%T",FAILED).decode().strip()==FAILED_TREE and sha(g.blob(root,FAILED,FAILED_WORKFLOW))==FAILED_SHA,"actual V2 failed workflow identity")
    g.source_input(root,ref,FAILED_WORKFLOW,FAILED_SHA)
    for p,h in PINS.items():g.source_input(root,ref,p,h)
    original=g.source_input(root,ref,OLD+"/OwnedReadingAppearanceColdTests.swift",m["fixture_sha"])
    initial,final,capture,_,_=legacy.reconstruct(root,ref,base,g,original,m)
    fixture=g.source_input(root,ref,DIR+"/OwnedReadingAppearanceColdTests.swift",FIXTURE)
    need(final[legacy.TEST_PATH]==original and len(final)==33,"exact old XCTest preimage")
    final[legacy.TEST_PATH]=fixture
    need({n:sha(b) for n,b in final.items()}==NEW,"exact 31 product + 2 observer/test scope")
    return old,g,first,m,initial,final,capture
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
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","audit-before","audit-after"));p.add_argument("--ref",required=True);a=p.parse_args();root=Path.cwd()
    if a.mode=="prepare":prepare(root,a.ref)
    else:
        path=root/"citation-proof/a06-generated.json"
        prior=json.loads(path.read_text()) if a.mode=="audit-after" else None
        result=verify_generated(root,a.ref,prior)
        if a.mode=="audit-before":
            with path.open("x") as stream:json.dump(result,stream,sort_keys=True)
        print("A06_GENERATED_SCOPE",a.mode,flush=True)
