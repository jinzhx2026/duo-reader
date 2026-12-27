"""Replay the real XCTest semantic markers; no native/optical claim from synthetic fixtures."""
import json, math, re
SEQ=(
    ("D09","export"),("D09","save-root"),("D09","save"),
    ("D09","inventory-dismissed"),("D09","reader-root"),("D09","reader-select"),
    ("D09","reader-returned"),("D09","inventory-restored"),("D09","read"),
    ("E01_GEOMETRY","before-long-press"),("D09","e01-long-press-tools"),
    ("D09","e01-long-press-no-editor"),("D09","e01-overlay-double-tap-no-editor"),
    ("E01_GEOMETRY","before-scroll"),("E01_GEOMETRY","after-scroll"),("D09","e01-scroll-no-editor"),
    ("E01_GEOMETRY","before-note"),("D09","e01-exact-note-open"),
    ("D09","e01-note-type"),("D09","e01-note-save"),("E01_GEOMETRY","before-reopen"),
    ("D09","e01-exact-note-reopened"),("D09","e01-note-close"),
    ("E01_GEOMETRY","returned"),("D09","e01-note-returned"),
)
KEYS=set(SEQ)
STAGES={s for kind,s in SEQ if kind=="E01_GEOMETRY"}
def need(ok,msg):
    if not ok: raise ValueError(msg)
def number(n):
    return type(n) in (int,float) and math.isfinite(n)
def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,"duplicate marker field");d[k]=v
    return d
def rect(r):
    need(isinstance(r,list) and len(r)==4 and all(number(x) and abs(x)<10000 for x in r) and r[2]>0 and r[3]>0,"rectangle")
    return r
def intersect(a,b):
    x=max(a[0],b[0]);y=max(a[1],b[1])
    return (x,y,max(0,min(a[0]+a[2],b[0]+b[2])-x),max(0,min(a[1]+a[3],b[1]+b[3])-y))
def contains(a,p,margin=0):
    return a[0]+margin<=p[0]<a[0]+a[2]-margin and a[1]+margin<=p[1]<a[1]+a[3]-margin
def geometry(row):
    need(set(row)=={"stage","epoch","viewport","earlier","target","point","index","earlierIndex"} and row["stage"] in STAGES,"geometry schema")
    need(type(row["index"]) is int and row["index"]==1 and type(row["earlierIndex"]) is int and row["earlierIndex"]==0,"exact distinct rows")
    vp=rect(row["viewport"]);a=rect(row["earlier"]);b=rect(row["target"]);p=row["point"]
    need(isinstance(p,list) and len(p)==2 and all(number(x) for x in p),"actual tap coordinate")
    av,bv=intersect(vp,a),intersect(vp,b)
    need(av[3]>=32 and bv[3]>=64 and bv[2]>=44 and a[1]+a[3]<=b[1]+1,"two actual source rows, visible not sliver")
    need(contains(bv,p,12) and not contains(a,p),"actual point in target intersection and outside earlier")
    need(number(row["epoch"]) and row["epoch"]>0,"time")
    center_inside=contains(vp,[b[0]+b[2]/2,b[1]+b[3]/2])
    return dict(viewport=vp,earlier=a,target=b,point=p,axCenterInViewport=center_inside)
def evaluate(log):
    if isinstance(log,bytes):log=log.decode("utf8","strict")
    need(isinstance(log,str) and len(log.encode())<=16<<20,"bounded log")
    rows=[]; last=0.; results={}
    for line in log.splitlines():
        if line.startswith("E01_GEOMETRY "):
            row=json.loads(line[len("E01_GEOMETRY "):],object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
            item=("E01_GEOMETRY",row.get("stage"))
            need(item in KEYS and row["stage"] not in results,"unknown/duplicate geometry")
            results[row["stage"]]=geometry(row);t=row["epoch"]
        else:
            m=re.fullmatch(r"D09 ([a-z0-9-]+) ([0-9]+(?:\.[0-9]+)?)",line)
            if not m:continue
            item=("D09",m[1]);t=float(m[2])
            if item not in KEYS:continue
        need(number(t) and t>last,"strict marker chronology")
        last=t;rows.append(item)
    need(tuple(rows)==SEQ,"exact real Files + distinct UI marker sequence")
    movement=results["before-scroll"]["target"][1]-results["after-scroll"]["target"][1]
    need(movement>12,"actual upward scroll geometry displacement")
    return dict(scope="actual-imported-long-row-only",exactIndex=1,visibleEarlierIndex=0,
                scrollMovement=movement,geometry=results,actualActiveScrollCallback=False,
                fixedOrContinuous=False,offscreenCenterNotClaimed=True,
                coldReopen=False,physicalDevice=False,visualReview="pending")

def verify_state(fixture,original,catalog_bytes,prefs_bytes):
    """Independent raw final source/note gate; no read position or dwell claim."""
    import hashlib,plistlib
    digest="25e87b878c2a87206fc5c27d4664045024deb091ae908033b3601b4531fcfdd7"
    need(type(fixture) is bytes and hashlib.sha256(fixture).hexdigest()==digest and original==fixture,"exact original file bytes")
    lines=fixture.decode("utf8","strict").splitlines()
    need([len(x) for x in lines]==[105,340,180],"three source rows")
    need(type(catalog_bytes) is bytes and 0<len(catalog_bytes)<=2<<20 and type(prefs_bytes) is bytes and 0<len(prefs_bytes)<=4<<20,"bounded raw state")
    def decode(b):return json.loads(b,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
    catalog=decode(catalog_bytes)
    rows=catalog.get("volumes")
    need(isinstance(rows,list) and len(rows)==1 and catalog.get("removed") in (None,[]),"fresh single catalog row")
    row=rows[0]
    need(type(row) is dict and all(row.get(k)==v for k,v in dict(id=digest,title="E01HarborLong",file=digest+".txt",source=None).items()),"exact title and stored original id")
    prefs=plistlib.loads(prefs_bytes)
    key="owned."+digest
    stored=prefs.get(key)
    need(type(stored) is bytes,"actual Codable reading record")
    record=decode(stored)
    need(type(record.get("paragraphCount")) is int and record["paragraphCount"]==3,"exact parsed row count")
    notes=record.get("annotations")
    need(type(notes) is dict and set(notes)=={"1"} and type(notes["1"]) is dict,"only actual tapped note, no adjacent")
    note=notes["1"]
    need(note.get("quote")==lines[1] and note.get("text")=="E01 exact second paragraph note" and note.get("important") is False and note.get("capturedRevision")=="import-1:"+digest,"exact long original quote and captured provenance")
    return dict(originalSHA256=digest,paragraphCount=3,noteIndex=1,quoteLength=340,revision=note["capturedRevision"])
