"""Dormant exact E02 ordinary-phone build argument correction, no native on import."""
import hashlib,importlib.util,json,os,re,sys,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OLD="ci/e02-unscaled-phone-native-draft/adapter.py"
OLD_SHA="5f8518a9e236f1de46a2b6e2791c99e9d250f65ca8fd35e6133f91519860a1fc"
ACT="1662ee20e35bc03721dc27bbd06455ea302f0dda";TREE="6b2d9eebe3b0210b9f50828bc5d38387c64c10c6"
DIR="ci/e02-ordinary-build-ref-draft";VERSION="E02-CANVAS-ORDINARY-PHONE-2"
MARK="E02_BUILD_REF_UUID_BOUND "
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def module():
    p=ROOT/OLD;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(p.read_bytes())==OLD_SHA,"exact previous ordinary adapter source")
    spec=importlib.util.spec_from_file_location("e02_ordinary_exact_old",p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=module();original_freeze=old.verify_freeze
def freeze(ref):
    original_freeze(ref)
    g=old.a.git
    need(g("rev-parse","HEAD").decode().strip()==ref,"exact checked-out activation commit")
    need(g("rev-parse",ACT+"^{tree}").decode().strip()==TREE,"exact prior failed activation")
    g("merge-base","--is-ancestor",ACT,ref)
    need(g("show",ACT+":"+OLD)==g("show",ref+":"+OLD)==(ROOT/OLD).read_bytes(),"exact prior ordinary adapter bytes")
def bound(uid,ref,created,env):
    need(type(ref) is str and re.fullmatch(r"[0-9a-f]{40}",ref),"exact build activation ref")
    need(type(uid) is str and re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}",uid) and str(uuid.UUID(uid))==uid.lower() and env==uid,"exact fresh build UUID environment")
    need(created==dict(uuid=uid.lower(),runtime=old.a.h.RUNTIME,experiment=old.a.h.EXPERIMENT),"exact created device before build")
    return dict(commit=ref,uuid=uid.lower())
def build(uid):
    ref=old.a.git("rev-parse","HEAD").decode().strip();freeze(ref)
    created=json.loads(old.a.h.regular(old.a.OUT/"created.json"),object_pairs_hook=unique)
    value=bound(uid,ref,created,os.environ.get("PHONE_UDID"))
    print(MARK+json.dumps(value,sort_keys=True,separators=(",",":")),flush=True)
    old.a.build(uid)
def unique(pairs):
    result={}
    for k,v in pairs:need(k not in result,"duplicate proof field");result[k]=v
    return result
def shell(name):
    raw=old.derived_shell(name);a=OLD.encode();b=(DIR+"/adapter.py").encode()
    need(raw.count(a)==1,"exact previous adapter dispatch");return raw.replace(a,b)
def check_marker(root,ref):
    root=Path(root);rows=(root/"run.log").read_text().splitlines();created=json.loads((root/"created.json").read_bytes(),object_pairs_hook=unique)
    identity=bound(created["uuid"],ref,created,created["uuid"])
    marks=[i for i,x in enumerate(rows) if x.startswith(MARK)]
    start=[i for i,x in enumerate(rows) if x.startswith("E02_CREATED ")]
    end=[i for i,x in enumerate(rows) if x.startswith("E02 GENERATED BUILD OK ")]
    need(len(marks)==len(start)==len(end)==1 and start[0]<marks[0]<end[0] and json.loads(rows[marks[0]][len(MARK):],object_pairs_hook=unique)==identity,"exact build ref/UUID binding marker")
    return identity
def engine(ref,prepared):
    m=original_engine(ref,prepared);m.VERSION=VERSION;prev=m.native_binding
    def binding(root,mode):return dict(prev(root,mode),buildRefUUID=check_marker(root,ref))
    m.native_binding=binding;return m
original_engine=old.engine
def main():
    args=sys.argv[1:];need(bool(args),"exact adapter mode")
    if args[0]=="shell":need(len(args)==2,"exact shell args");sys.stdout.buffer.write(shell(args[1]));return
    if args[0]=="build":need(len(args)==2,"exact build args");old.configure_all();build(args[1]);return
    # Process-local exact old gate/receipt functions; only new evidence binding
    # and receipt version. Other normal native commands remain unchanged.
    old.engine=engine;old.VERSION=VERSION;old.verify_freeze=freeze
    old.main()
if __name__=="__main__":main()
