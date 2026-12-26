"""Only allowlisted native diagnostic evidence enters existing D09 streaming sealer."""
import json,math,re,sys
from pathlib import Path
import harness as h
ALLOWED=("01-provenance.mp4","run.log","toolchain.txt","phone.json","displays.txt","clips.jsonl","stages.jsonl","summary.json","pts.txt","cleanup.json","recorder.log")
def unique(pairs):
    d={}
    for k,v in pairs:
        h.need(k not in d,"duplicate JSON");d[k]=v
    return d
def obj(out,n):return json.loads(h.safe(out/n,2<<20),object_pairs_hook=unique)
def rows(out,n):return [json.loads(x,object_pairs_hook=unique) for x in h.safe(out/n,2<<20).splitlines()]
def epo(v):return type(v) in (float,int) and math.isfinite(v) and v>0
def validate(out):
    h.need(h.safe(out/"toolchain.txt",1024).decode().splitlines()==["Xcode 27.3","Build version 27C47","27.3"],"toolchain")
    phone=obj(out,"phone.json")
    h.need(all(phone.get(k)==v for k,v in dict(runtime=h.RUNTIME,ios="27.3",model="iPhone18,3",kind=h.DEVICE_TYPE,state="Booted",case=h.CASE).items()),"device/case")
    sys.path.insert(0,str(Path("ci").resolve()));import record_phone_layout as ph
    import original_sample_table as raw_table
    h.need(ph.panel(h.safe(out/"displays.txt",65536).decode())==(phone["display"],phone["pixels"]),"display")
    c=rows(out,"clips.jsonl");h.need([x.get("phase") for x in c]==["request","ready","released","result","stop","original"] and all(x.get("clip")=="01-provenance" and epo(x.get("epoch")) for x in c),"record phases")
    times=[x["epoch"] for x in c];h.need(times==sorted(times) and times[0]<times[-1],"record order")
    h.need(c[0].get("codec")=="hevc" and c[0].get("display")==phone["display"] and c[4].get("alive") is True and c[4].get("completed") is True and c[4].get("exit")==0,"record status")
    digest,n=h.digest_movie(out/"01-provenance.mp4");h.need(digest==c[5].get("sha256") and n==c[5].get("size"),"original video digest")
    h.need("Recording started" in h.safe(out/"recorder.log",4<<20).decode(errors="replace"),"recorder readiness")
    s=rows(out,"stages.jsonl");h.need([x.get("stage") for x in s]==list(h.STAGES),"stage order")
    h.need(all(set(x)=={"stage","epoch","digest","length","record_sha","paragraph","same_progress"} for x in s),"stage schema")
    t=[x["epoch"] for x in s];h.need(all(epo(x) for x in t) and t==sorted(t) and times[2]<=t[0]<=t[-1]<=times[3],"stage outside capture")
    h.need([x["digest"] for x in s]==[h.ORIGINAL,h.ORIGINAL,h.ALTERED,h.ALTERED,h.ORIGINAL,h.ORIGINAL] and all(x["length"]==34090 and x["same_progress"] is True for x in s),"source/progress")
    progress={(x["record_sha"],x["paragraph"]) for x in s}
    h.need(len(progress)==1 and all(isinstance(a,str) and re.fullmatch(r"[0-9a-f]{64}",a) and type(b) is int and 0<=b<11 for a,b in progress),"progress changed")
    q=obj(out,"summary.json");h.need(q.get("result")=="Passed" and all(type(q.get(k,0)) is int and q.get(k,0)==v for k,v in dict(totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0).items()) and "failedTests" in q,"XCTest")
    q=obj(out,"cleanup.json");h.need(q.get("cleanupConfirmed") is True and not ({"shutdown","delete","cleanupVerify"} & set(q.get("missing",{}))),"cleanup")
    log=h.safe(out/"run.log",16<<20).decode(errors="replace");cursor=0
    for m in ["provenance-capture-start","docx-all-11","provenance-baseline","provenance-original","provenance-positive","provenance-tamper","provenance-stale-hit","provenance-unavailable","provenance-rejected","provenance-restore","provenance-retry","provenance-recovered-hit","provenance-original","provenance-restored"]:
        marker="D09 "+m+" ";p=log.find(marker,cursor);h.need(p>=0,"missing or unordered "+m);cursor=p+len(marker)
    lines=h.safe(out/"pts.txt",32<<20).decode().splitlines();h.need(len(lines)>2,"frames missing")
    first=last=None;gap=0.;stamps=[]
    for i,row in enumerate(lines[:-1]):
        v=row.split();h.need(len(v)==3 and v[:2]==["01-provenance",str(i)],"frame order")
        t=float(v[2]);h.need(math.isfinite(t) and (last is None or t>last),"PTS")
        if first is None:first=t
        if last is not None:gap=max(gap,t-last)
        last=t;stamps.append(t)
    v=lines[-1].split();h.need(len(v)==7 and v[:4]==["DECODED","01-provenance",str(len(lines)-1),"maxGap"] and v[-2:]==["codec","hevc"] and math.isclose(float(v[4]),gap,abs_tol=1e-6),"HEVC decoder")
    h.need(last-first>0 and last-first>=times[3]-times[2]-5,"capture shorter than UI stages")
    # AVFoundation may silently omit duplicate encoded PTS. Bind every
    # actual decoder row to the untouched original sample table instead.
    # Do not rewrite, normalize, sort or deduplicate native timestamps.
    raw_table.verify(out/"01-provenance.mp4",stamps,phone["pixels"],hevc=True)
    h.need(h.digest_movie(out/"01-provenance.mp4")==(digest,n),"original video changed during sample validation")
def seal(out,result,run,commit,stream):
    h.need(re.fullmatch(r"[0-9]+",run) and re.fullmatch(r"[0-9a-f]{40}",commit),"run identity")
    if result=="pass":validate(out)
    sys.path.insert(0,str(Path("ci/d09").resolve()))
    import seal as original
    original.ALLOWED=ALLOWED
    original.pack(out,stream,result,run,commit)
if __name__=="__main__":
    out=Path("docx-provenance-proof")
    if sys.argv[1:]==["validate"]:validate(out)
    elif len(sys.argv)==5 and sys.argv[1]=="seal":seal(out,*sys.argv[2:],sys.stdout.buffer)
    else:raise SystemExit(2)
