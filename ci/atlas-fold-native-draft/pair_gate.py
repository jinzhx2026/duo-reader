"""Draft gate for explicit AtlasFold case endpoints and original paired media.

No recorder, native execution, sealing or authentication. Future host must
supply real independently collected XCResult/AX device metadata and actual native
decoder rows. Synthetic inputs are only offline tests, never acceptance.
"""
import hashlib,json,math,os,re,stat,sys,uuid
from pathlib import Path
CASE="DuoReaderUITests/AtlasFoldTests/testAtlasFoldRoundTrip"
KIND="atlas-fold-native-v1"
PHASES=("outer-ready","outer-before","inner-before","atlas-before-fold","outer-after-fold",
        "inner-after-reexpand","atlas-reopened","inner-final","inner-post-record")
MODES=("cover","cover","spread","atlas","cover","spread","atlas","spread","spread")
REQUESTS=("unfold","fold","reexpand")
TEXT1="雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。"
TEXT2="雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。"
CLIPS=("atlas-fold-inner","atlas-fold-cover")
SIZES={CLIPS[0]:[2007,2853],CLIPS[1]:[1398,2034]}
# Proposed explicit receipt inventory, intentionally not registered with the
# live verifier/sealer and never reuse the Files Duo transition receipt kind.
PROPOSED_MEMBERS=tuple(x+".mp4" for x in CLIPS)+("run.log","toolchain.txt","phone.json","displays.txt",
    "clips.jsonl","summary.json","pts.txt","media.json","cover-attachment.json","cleanup.json")+tuple(
        "atlas-fold-"+p+".json" for p in PHASES)+tuple("atlas-fold-"+p+"-request.json" for p in REQUESTS)
def need(v,msg):
    if not v:raise RuntimeError(msg)
def number(x):
    need(type(x) in (int,float) and math.isfinite(x),"invalid numeric evidence")
    return float(x)
def near(x,y,tol):need(abs(number(x)-y)<=tol,"measurement mismatch")
def unique(pairs):
    result={}
    for k,v in pairs:
        need(k not in result,"duplicate JSON/feedback key");result[k]=v
    return result
def safe(p,limit):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(fd)
        need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,"unsafe evidence")
        b=f.read(limit+1);z=os.fstat(fd)
        need(len(b)==a.st_size==z.st_size and a.st_mtime_ns==z.st_mtime_ns and a.st_ctime_ns==z.st_ctime_ns,"changed evidence")
        return b
def obj(p):return json.loads(safe(p,8192),object_pairs_hook=unique)
def rect(x):
    need(type(x)==list and len(x)==4,"invalid measured frame")
    a,b,w,h=map(number,x)
    need(w>0 and h>0,"empty frame")
    return a,b,w,h
def contained(frame,bounds):
    x,y,w,h=rect(frame);a,b,v,z=bounds
    need(x>=a and y>=b and x+w<=a+v and y+h<=b+z,"frame outside expected pane")
def endpoint(row,mode):
    need(set(row)=={"epoch","nativeRadians","viewport","appFrame","pages","pageFrames","ink","panel","toolsHidden"},"wrong endpoint schema")
    opened=mode!="cover";atlas=mode=="atlas";spread=mode=="spread"
    width,height=(951,669) if opened else (466,678)
    near(row["nativeRadians"],math.pi if opened else 0,.05)
    fields=unique([t.split("=",1) for t in row["viewport"].split()])
    required={"source":"api","status":"open" if opened else "closed","size":f"{width}x{height}",
              "axis":"vertical" if opened else "none","mode":"atlas" if atlas else "book",
              "anchor":"2","pages":"1,2" if spread else "2","tools":"horizontal"}
    need(all(fields.get(k)==v for k,v in required.items()),"wrong actual endpoint")
    near(float(fields["deg"]),180 if opened else 0,5);near(float(fields["seam"]),475.5 if opened else 0,0)
    _,_,aw,ah=rect(row["appFrame"])
    if opened:near(min(aw,ah),669,1);near(max(aw,ah),951,1)
    else:near(aw,466,1);near(ah,678,1)
    expected=["page-1","page-2"] if spread else ["page-2"]
    need(row["pages"]==expected and [x.get("id") for x in row["pageFrames"]]==expected,"missing or duplicate page")
    right=(475.5,0,475.5,669) if opened else (0,0,466,678)
    left=(0,0,475.5,669)
    for page in row["pageFrames"]:
        need(set(page)=={"id","frame"},"page frame schema")
        contained(page["frame"],left if page["id"]=="page-1" else right)
    ink=[("ink-0-0",TEXT1,left),("ink-1-0",TEXT2,right)] if spread else [("ink-1-0",TEXT2,right)]
    need(len(row["ink"])==len(ink),"missing or duplicate exact ink")
    for actual,(name,text,pane) in zip(row["ink"],ink):
        need(set(actual)=={"id","text","frame"} and actual["id"]==name and actual["text"]==text,"same-sentence failure")
        contained(actual["frame"],pane)
    need(row["toolsHidden"] is True,"controls not collapsed")
    if atlas:
        p=row["panel"];need(isinstance(p,dict) and set(p)=={"title","titleFrame","closeFrame"} and p["title"]=="知识星图","Atlas not visibly open")
        contained(p["titleFrame"],left);contained(p["closeFrame"],left)
    else:need(row["panel"] is None,"Atlas unexpectedly visible")
    return number(row["epoch"])
def verify_endpoints(folder,log):
    folder=Path(folder)
    samples={}
    for phase,mode in zip(PHASES,MODES):
        rows=obj(folder/("atlas-fold-"+phase+".json"))
        need(isinstance(rows,list) and len(rows)==2,"need two consecutive endpoint samples")
        t=[endpoint(row,mode) for row in rows];need(t[0]<t[1],"stale endpoint")
        samples[phase]=t
    requests={}
    for name,(before,after,mode,prior) in zip(REQUESTS,((0,math.pi,"cover","outer-before"),(math.pi,0,"atlas","atlas-before-fold"),(0,math.pi,"cover","outer-after-fold"))):
        row=obj(folder/("atlas-fold-"+name+"-request.json"))
        need(set(row)=={"epoch","fromRadians","toRadians","source"},"wrong native request schema")
        near(row["fromRadians"],before,.05);near(row["toRadians"],after,.05)
        t=number(row["epoch"]);source=endpoint(row["source"],mode)
        need(samples[prior][-1]<=source<=t and t-source<=1,"stale immediate source state before actual hinge request")
        near(row["source"]["nativeRadians"],before,.05)
        requests[name]=t
    def marks(name,count=1):
        values=re.findall(r"(?m)^\s*ATLAS_FOLD "+re.escape(name)+r" ([0-9]+(?:\.[0-9]+)?)\s*$",log)
        need(len(values)==count,"missing or duplicate mark "+name)
        return [number(float(v)) for v in values]
    def one(name):return marks(name)[0]
    atlas_taps=marks("tap-compare-atlas",2)
    a,b,c,d,e,f,g,h,i=[samples[p] for p in PHASES]
    chain=[one("page-turn"),*a,one("outer-ready"),one("capture-start"),*b,one("outer-before"),
           requests["unfold"],one("unfold-request"),one("unfold-returned"),*c,one("inner-before"),atlas_taps[0],
           *d,one("atlas-before-fold"),requests["fold"],one("fold-request"),one("fold-returned"),*e,one("outer-after-fold"),
           requests["reexpand"],one("reexpand-request"),one("reexpand-returned"),*f,one("inner-after-reexpand"),atlas_taps[1],
           *g,one("atlas-reopened"),one("tap-atlas-close"),*h,one("inner-final"),one("capture-end"),*i,one("inner-post-record")]
    need(all(x<=y for x,y in zip(chain,chain[1:])),"native actions or panel state out of order")
    # Stable observation is not evidence of frames. Media checks below require
    # actual sampled rows in the two active panel windows.
    return {"pageTurn":one("page-turn"),"firstRequest":requests["unfold"],"lastInner":h[-1],
            "captureStart":one("capture-start"),"captureEnd":one("capture-end"),
            "postEnd":i[-1],"samples":samples,"requests":requests}
def movie_digest(p):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(fd)
        need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=1024**3,"unsafe original movie")
        h=hashlib.sha256();n=0
        for part in iter(lambda:f.read(1<<20),b""):
            n+=len(part);need(n<=a.st_size,"movie grew");h.update(part)
        b=os.fstat(fd)
        need(n==a.st_size==b.st_size and a.st_mtime_ns==b.st_mtime_ns and a.st_ctime_ns==b.st_ctime_ns,"movie changed")
        return h.hexdigest(),n
def decoder_rows(folder):
    lines=safe(Path(folder)/"pts.txt",32<<20).decode().splitlines()
    spans={};current=None;rows=[]
    for line in lines:
        v=line.split()
        if v and v[0]=="DECODED":
            need(len(v)==5 and v[1]==current and v[2]==str(len(rows)) and v[3]=="maxGap" and len(rows)>1,"bad native decoder summary")
            gap=max(b-a for a,b in zip(rows,rows[1:]))
            need(math.isclose(number(float(v[4])),gap,abs_tol=1e-6),"decoder gap mismatch")
            need(-.01<=rows[0]<=1,"unknown native PTS origin")
            spans[current]=rows;current=None;rows=[]
        else:
            need(len(v)==3 and v[0] in CLIPS and v[0] not in spans,"unexpected native row")
            if current is None:current=v[0]
            need(v[0]==current and v[1]==str(len(rows)),"wrong native frame sequence")
            p=number(float(v[2]));need(not rows or p>rows[-1],"non-increasing native PTS");rows.append(p)
    need(current is None and list(spans)==list(CLIPS),"missing or duplicate native original decode")
    return spans
def verify_originals(folder):
    # The actual one-video-per-panel originals and every native AVFoundation
    # output row are required. Do not sort, repair, dedupe or substitute native
    # rows, and never derive a decoded row from the encoded table.
    sys.path.insert(0,str(Path("ci").resolve()))
    import original_sample_table as raw
    folder=Path(folder);spans=decoder_rows(folder)
    need({p.name for p in folder.glob("*.mp4")}=={n+".mp4" for n in CLIPS},"unexpected or missing original video")
    media=obj(folder/"media.json")
    need(set(media)==set(CLIPS),"missing native decoder media")
    for name in CLIPS:
        p=folder/(name+".mp4");digest,n=movie_digest(p)
        row=media[name]
        need(set(row)=={"width","height","trackStart","trackDuration","assetDuration"}
             and [row["width"],row["height"]]==SIZES[name],"wrong native decoder dimensions")
        need(abs(number(row["trackStart"]))<=1 and number(row["trackDuration"])>0
             and number(row["assetDuration"])>=number(row["trackDuration"])-.1,"invalid native track timeline")
        need(abs((spans[name][-1]-spans[name][0])-number(row["trackDuration"]))<=1,"incomplete native decode span")
        raw.verify(p,spans[name],SIZES[name],hevc=name==CLIPS[0])
        need(movie_digest(p)==(digest,n),"changed original during sample-table verification")
    return spans
def active_samples(rows,earliest,latest,start,end):
    # Conservative active-panel interval, based on actual observed samples
    # and separate launch/ready bounds. No assumed optical synchronization.
    count=sum(earliest+p-rows[0]>=start and latest+p-rows[0]<=end for p in rows)
    need(count>=2,"missing frames in observed active-panel interval")
    return count
def verify_windows(endpoints,spans,*,inner_request,inner_ready,inner_release,inner_result,inner_stop,
                   cover_start,test_started,test_finished):
    a,b,c,d,e=map(number,(inner_request,inner_ready,inner_release,inner_result,inner_stop))
    cover,start,finish=map(number,(cover_start,test_started,test_finished))
    s=endpoints["samples"];r=endpoints["requests"]
    need(start<=cover<=endpoints["pageTurn"] and a<=b<=c<=s["outer-before"][0]
         and b<=endpoints["captureStart"]<=s["outer-before"][0]
         and r["unfold"]<=r["fold"]<=r["reexpand"]<=endpoints["lastInner"]<=d<=e<=endpoints["captureEnd"]<=endpoints["postEnd"]<=finish,
         "capture timing does not contain actual actions")
    inner,outer=[spans[n] for n in CLIPS]
    inner_span=inner[-1]-inner[0];outer_span=outer[-1]-outer[0]
    need(b<=r["unfold"] and endpoints["lastInner"]<=a+inner_span<=finish+2,
         "inner original does not cover all actual hinge operations")
    need(cover<=endpoints["pageTurn"] and endpoints["lastInner"]<=cover+outer_span<=finish+2,
         "cover original does not cover actual page turn and hinge operations")
    active_samples(outer,cover,cover,s["outer-before"][-1],r["unfold"])
    active_samples(inner,a,b,s["atlas-before-fold"][-1],r["fold"])
    active_samples(outer,cover,cover,s["outer-after-fold"][-1],r["reexpand"])
    active_samples(inner,a,b,s["inner-after-reexpand"][-1],s["atlas-reopened"][0])
    active_samples(inner,a,b,s["atlas-reopened"][-1],s["inner-final"][0])
    active_samples(inner,a,b,s["inner-final"][-1],d)
    return "endpoint/sample windows checked; actual identity/attachment/cleanup and visual review still required"
if __name__=="__main__":
    raise SystemExit("Draft component; no pass/seal CLI until paired recorder identity is wired and reviewed.")
