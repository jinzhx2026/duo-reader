"""Read-only actual imported original/AX contract. Not a Mac runner/receipt sender."""
import argparse,ast,hashlib,importlib.util,json,math,os,re,subprocess as sp,sys,types
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd();HERE=Path(__file__).resolve().parent
A06="ci/a06-owned-cold-native-draft/native.py"
D09="ci/d09/d09.py"
PINS={A06:"b1cc1ef734aad85faf5d85c2f56667a73719079dcbc96fc2cda8b7be216eb8f4",D09:"af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22"}
LABEL="落潮时分，白鹭停在石桥尽头。"
CASE="DuoReaderUITests/A03OwnedRTLTests/testActualFilesOwnedRTLToolbar"
CALLBACK="Library/Application Support/a06-files-observed"
TOOLS=("owned-close","listen-now","owned-reading-appearance","收起")
AX=("owned-tools",*TOOLS,"owned-tools","owned-tools",*TOOLS,"owned-tools")
STAGES=("owned-rtl-read","owned-rtl-viewport","owned-rtl-original-visible","owned-rtl-margin","owned-rtl-expanded","owned-rtl-tool-union","owned-rtl-collapsed","owned-rtl-margin","owned-rtl-original-visible","owned-rtl-margin","owned-rtl-tool-union","owned-rtl-close","owned-rtl-return-stage","owned-rtl-inventory","owned-rtl-reopen","owned-rtl-viewport","owned-rtl-original-visible","owned-rtl-margin","owned-rtl-reopened-original")
TOKEN_PLAN=(
    "stage:owned-rtl-read","stage:owned-rtl-viewport","anchor","stage:owned-rtl-original-visible",
    "ax:owned-tools","stage:owned-rtl-margin","stage:owned-rtl-expanded",
    *("ax:"+x for x in TOOLS),"stage:owned-rtl-tool-union","stage:owned-rtl-collapsed",
    "ax:owned-tools","stage:owned-rtl-margin","anchor","stage:owned-rtl-original-visible",
    "ax:owned-tools","stage:owned-rtl-margin",*("ax:"+x for x in TOOLS),"stage:owned-rtl-tool-union",
    "stage:owned-rtl-close","stage:owned-rtl-return-stage","stage:owned-rtl-inventory","stage:owned-rtl-reopen",
    "stage:owned-rtl-viewport","anchor","stage:owned-rtl-original-visible",
    "ax:owned-tools","stage:owned-rtl-margin","stage:owned-rtl-reopened-original","storage")
STORAGE={"archive_bytes":True,"archive_single":True,"catalog":True,"no_pending":True,"durable_single_callback":True}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def input_at(root,ref,p):
    path=root/p;raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+p],timeout=30)
    need(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1 and sha(raw)==sha(path.read_bytes())==PINS[p],"exact actual storage source drift "+p)
    return raw
def storage_functions(root,ref):
    raw=input_at(root,ref,D09);spec=importlib.util.spec_from_file_location("a03_owned_d09",root/D09);d09=importlib.util.module_from_spec(spec);spec.loader.exec_module(d09)
    prior=input_at(root,ref,A06)
    tree=ast.parse(prior);names=("read_container","storage","initial_checks")
    selected=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    need({n.name for n in selected}==set(names),"exact A06 storage functions")
    scope=dict(d09=d09,need=d09.require,os=os,re=re,sp=sp,Path=Path,BUNDLE="com.jin.duoreader",DIGEST=d09.DIGEST,EXPECTED=d09.EXPECTED,NAME="OrbitHarbor",src=types.SimpleNamespace(PREFERENCE_CALLBACK=CALLBACK))
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(root/A06),"exec"),scope)
    return d09,scope
def collect(root,ref,out):
    # Only actual selected imported bytes/catalog/callback in the exact
    # simulator container. No A06 appearance, process or anchor claim.
    d09,s=storage_functions(root,ref);data=s["read_container"]()
    first=s["storage"](data);checks=s["initial_checks"](data)
    need(first==STORAGE and s["read_container"]()==data and s["storage"](data)==first and s["initial_checks"](data)==checks,"actual imported storage changed")
    dest=Path(out)/"checks.json"
    with dest.open("x") as f:json.dump(checks,f,sort_keys=True)
    print("A03_OWNED_STORAGE",json.dumps(first,sort_keys=True),flush=True)
# XCTest prints CGRect as (x, y, width, height). Unsupported future
# syntax fails closed; no path/label guess or coordinate activation.
NUM=r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
RECT=r"\(("+NUM+r"),\s*("+NUM+r"),\s*("+NUM+r"),\s*("+NUM+r")\)"
def rects(line,prefix):
    m=re.fullmatch(re.escape(prefix)+r" (.+?) "+RECT+r" "+RECT,line)
    need(m is not None,"unsupported actual AX record syntax")
    nums=tuple(float(x) for x in m.groups()[1:])
    need(all(math.isfinite(x) for x in nums),"nonfinite AX record")
    return m[1],nums[:4],nums[4:]
def contained(r,v,controls):
    x,y,w,h=r;vx,vy,vw,vh=v
    need(abs(vw-400)<=1 and abs(vh-360)<=1 and w>0 and h>0 and x>=vx-1 and y>=vy-1 and x+w<=vx+vw+1 and y+h<=vy+vh+1,"actual AX frame outside unscaled fixture")
    if controls:need(w>=43.9 and h>=43.9 and x>=vx+129 and x+w<=vx+401,"actual control outside physical RTL safe region")
def union_center(rows):
    view=rows[0][2];need(all(v==view for _,_,v in rows),"actual toolbar viewport drift")
    frames=[r for _,r,_ in rows]
    for i,(x,y,w,h) in enumerate(frames):
        for a,b,c,d in frames[:i]:
            need(not(max(x+.5,a+.5)<min(x+w-.5,a+c-.5) and max(y+.5,b+.5)<min(y+h-.5,b+d-.5)),"overlapping actual owned AX targets")
    center=(min(x for x,y,w,h in frames)+max(x+w for x,y,w,h in frames))/2
    need(abs(center-view[0]-265)<=2,"actual expanded controls not centered in RTL region")
def validate_log(log):
    need(type(log) is str and len(log)<=8<<20,"bounded actual log")
    tokens=[];stages=[];times=[]
    for line in log.splitlines():
        if line.startswith("D09 owned-rtl-"):
            match=re.fullmatch(r"D09 (owned-rtl-[\w-]+) ("+NUM+r")",line)
            need(match is not None,"unsupported actual stage syntax")
            stamp=float(match[2]);need(math.isfinite(stamp) and stamp>=0 and (not times or stamp>=times[-1]),"actual stage time order")
            stages.append(match[1]);times.append(stamp);tokens.append("stage:"+match[1])
        elif line.startswith("A03_OWNED_AX "):tokens.append("ax:"+rects(line,"A03_OWNED_AX")[0])
        elif line.startswith("A03_OWNED_ANCHOR "):tokens.append("anchor")
        elif line.startswith("A03_OWNED_STORAGE "):tokens.append("storage")
    need(tuple(stages)==STAGES and tuple(tokens)==TOKEN_PLAN,"missing/duplicate/reordered actual owned RTL stage/AX/anchor evidence")
    ax=[rects(x,"A03_OWNED_AX") for x in log.splitlines() if x.startswith("A03_OWNED_AX ")]
    need(tuple(n for n,_,_ in ax)==AX,"missing/duplicate/reordered actual owned AX controls")
    for n,r,v in ax:
        contained(r,v,True)
        if n=="owned-tools":need(abs(r[2]-88)<=1 and abs(r[3]-44)<=1 and abs(r[0]+r[2]/2-v[0]-265)<=2,"actual collapsed control geometry")
    for rows in (ax[1:5],ax[7:11]):union_center(rows)
    anchors=[rects(x,"A03_OWNED_ANCHOR") for x in log.splitlines() if x.startswith("A03_OWNED_ANCHOR ")]
    need(len(anchors)==3 and all(n==LABEL for n,_,_ in anchors),"exact actual original first anchors")
    for _,r,v in anchors:contained(r,v,False)
    first=anchors[0][1][1]-anchors[0][2][1]
    need(all(abs(r[1]-v[1]-first)<=2 for _,r,v in anchors),"actual visible first source anchor changed")
    stored=[x.removeprefix("A03_OWNED_STORAGE ") for x in log.splitlines() if x.startswith("A03_OWNED_STORAGE ")]
    need(len(stored)==1 and stored[0]==json.dumps(STORAGE,sort_keys=True),"actual exact original storage observation missing")
    return dict(scope="synthetic-geometry-actual-import-visible-first-anchor",controls=len(ax),anchors=len(anchors),storage=STORAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("collect","log-check"));p.add_argument("--ref",required=True);p.add_argument("--proof",type=Path,default=Path("citation-proof"));a=p.parse_args()
    if a.mode=="collect":collect(ROOT,a.ref,a.proof)
    else:
        d09,_=storage_functions(ROOT,a.ref);log=d09.evidence_file(a.proof/"run.log",8<<20).decode()
        print("A03_OWNED_RTL_LOG_CHECK",json.dumps(validate_log(log),sort_keys=True))
