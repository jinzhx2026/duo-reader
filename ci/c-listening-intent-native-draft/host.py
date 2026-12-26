"""Actual passive C ledger and original EPUB storage checker; no audio or device action."""
import argparse,ast,base64,hashlib,importlib.util,json,math,os,re,subprocess as sp,sys,uuid
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd();D09="ci/d09/d09.py";A06="ci/a06-owned-cold-native-draft/native.py";EPUB="ci/epub-d09/build_fixture.py"
PINS={D09:"af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22",A06:"b1cc1ef734aad85faf5d85c2f56667a73719079dcbc96fc2cda8b7be216eb8f4",EPUB:"dcdae80bf1058bdafcefed1f9888f700b6af956276eea5d04ec2cf30d9c39567"}
DIGEST="c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a"
FIELDS={"seq","epoch","kind","owner","request","index","offset","length","digest"}
ACTIONS=("entry-action","pause-action","resume-action","direct-close","entry-action","settings-open","settings-return")
SPEECH={"open-owned","authorize","system-before","system-after","range","finish","interline-wait"}
STORAGE={"archive_bytes":True,"archive_single":True,"catalog":True,"no_pending":True,"durable_single_callback":True}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(rows):
    d={}
    for k,v in rows:need(k not in d,"duplicate actual ledger key");d[k]=v
    return d
def exact(root,ref,p):
    file=root/p;raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+p],timeout=30)
    need(file.is_file() and not file.is_symlink() and file.stat().st_nlink==1 and sha(file.read_bytes())==sha(raw)==PINS[p],"exact source observer input drift "+p)
    return raw
def module(root,ref,p,name):
    exact(root,ref,p);spec=importlib.util.spec_from_file_location(name,root/p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def fixture(root,ref):
    m=module(root,ref,EPUB,"c_existing_epub")
    raw=m.build();need(len(raw)==5481 and sha(raw)==DIGEST,"exact existing real donor original")
    paragraph=m.PARAGRAPHS[0];sentences=tuple(x+"。" for x in paragraph.split("。") if x)
    need(len(sentences)==3 and "".join(sentences)==paragraph and all(len(x.encode("utf-16-le"))//2==len(x) for x in sentences),"exact self-authored first paragraph sentence boundaries")
    return raw,sentences
def valid_id(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}",value) is not None and str(uuid.UUID(value))==value
def validate_trace(raw,sentences):
    need(type(raw) is bytes and 0<len(raw)<=256<<10 and raw.endswith(b"\n"),"bounded complete actual trace")
    rows=[json.loads(line,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite trace"))) for line in raw.splitlines()]
    need(0<len(rows)<512,"actual diagnostic count bound/overflow")
    requests={};events=[];times=[];actions=[];settled=[]
    for i,r in enumerate(rows,1):
        need(type(r) is dict and set(r)==FIELDS and type(r["seq"]) is int and r["seq"]==i,"exact actual callback ledger schema/order")
        t=r["epoch"];need(type(t) in (int,float) and math.isfinite(t) and t>0 and (not times or t>=times[-1]),"actual diagnostic time order");times.append(t)
        k,o,q,j,a,b,h=(r[x] for x in ("kind","owner","request","index","offset","length","digest"))
        need(type(k) is str and type(o) is str and type(q) is str and all(type(x) is int for x in (j,a,b)) and type(h) is str and (not o or valid_id(o)) and (not q or valid_id(q)),"actual callback field types")
        if k in ACTIONS:
            need(valid_id(o) and not q and (j,a,b)==(-1,-1,-1) and h=="","actual user action identity")
            actions.append((i,k,o));events.append((i,k,o,q));continue
        if k=="open-owned":
            need(valid_id(o) and valid_id(q) and q not in requests and 0<=j<len(sentences) and 0<=a<len(sentences[j]) and b==len(sentences[j]) and h==sha(sentences[j].encode()),"actual imported source request identity/range")
            requests[q]=dict(owner=o,index=j,start=a,source=sentences[j],kind="speech",cancelled=False,authorized=False,before=False,after=False,finished=False,ranges=[])
        elif k=="interline-wait":
            need(valid_id(o) and valid_id(q) and q not in requests and 0<=j<len(sentences) and (a,b)==(-1,-1) and h=="","actual interline wait")
            requests[q]=dict(owner=o,index=j,start=0,kind="wait",cancelled=False)
        elif k in ("authorize","system-before","system-after","range","finish","cancel","request-error"):
            need(q in requests,"unknown actual request")
            v=requests[q];owner=v["owner"]
            if k=="cancel":
                need(not o and (j,a,b)==(-1,-1,-1) and h=="" and not v["cancelled"] and not v.get("finished",False),"duplicate/invalid request cancellation")
                v["cancelled"]=True
            else:
                need(v["kind"]=="speech" and not v["cancelled"] and not v["finished"],"old/cancelled request continued")
                if k=="authorize":
                    need(not v["authorized"] and not o and (j,a,b)==(-1,-1,-1) and h=="","actual authorized system request drift");v["authorized"]=True
                elif k in ("system-before","system-after"):
                    need(not o and (j,a,b)==(-1,-1,-1) and h==sha(v["source"][v["start"]:].encode()) and v["authorized"],"actual system submit content/intent")
                    if k=="system-before":need(not v["before"],"duplicate actual system call");v["before"]=True
                    else:need(v["before"] and not v["after"],"missing/duplicate actual system call return");v["after"]=True
                elif k=="range":
                    need(o==owner and j==v["index"] and v["after"] and h=="" and v["start"]<=a and 0<b and a+b<=len(v["source"]),"actual accepted source range")
                    need(not v["ranges"] or a>=v["ranges"][-1][0],"reordered actual accepted range")
                    v["ranges"].append((a,b))
                elif k=="finish":
                    need(o==owner and j==v["index"] and v["after"] and (a,b)==(-1,-1) and h=="","actual finish order");v["finished"]=True
                else:raise RuntimeError("actual system voice error; no fallback success inferred")
            o=owner
        elif k=="stop-settled":
            need(valid_id(o) and j>=0 and a>=0 and b==-1 and h=="" and (not q or q in requests and requests[q]["owner"]==o and requests[q]["cancelled"]),"actual stop settled identity")
            if q:
                v=requests[q];need(j==v["index"] and a<len(sentences[j]),"actual settled source index/offset")
                expected_offset=(v["ranges"][-1][0] if v.get("ranges") else v["start"])
                need(a==expected_offset,"actual settled offset differs from accepted range")
            settled.append((i,o,j,a,q))
        else:raise RuntimeError("unexpected actual C event")
        events.append((i,k,o,q))
    need(tuple(k for _,k,_ in actions)==ACTIONS,"missing/duplicate/reordered actual user intent")
    first=actions[0][2];second=actions[4][2]
    need(first!=second and all(o==first for _,_,o in actions[:4]) and all(o==second for _,_,o in actions[4:]),"actual same-process new lamp owner")
    # All actual three authorized intervals must have a real system call
    # return and accepted range from the same request, not UI status labels.
    for u,v in ((0,1),(2,3),(4,5)):
        begin,end=actions[u][0],actions[v][0];owner=actions[u][2]
        calls={q for pos,k,o,q in events if begin<pos<end and k=="system-after" and o==owner}
        accepted={q for pos,k,o,q in events if begin<pos<end and k=="range" and o==owner}
        need(bool(calls&accepted),"no actual system request+range within explicit intent")
    allowed=((actions[0][0],actions[1][0],first),(actions[2][0],actions[3][0],first),(actions[4][0],actions[5][0],second))
    need(all(any(start<i<end and o==owner for start,end,owner in allowed) for i,k,o,q in events if k in SPEECH),"speech activity outside explicit authorized intent interval")
    for a,b in ((1,2),(3,4),(5,6)):
        need(any(actions[a][0]<pos<actions[b][0] and owner==actions[a][2] and bool(q) for pos,owner,j,off,q in settled),"missing actual active request cancellation after user action")
    need(any(i>actions[-1][0] and o==second for i,o,j,a,q in settled),"missing stop after actual settings return")
    # Exact actual pause->resume same line/source offset, as observed
    # after synchronous stop. No physical sound or nonzero-book anchor.
    pa=[r for r in settled if actions[1][0]<r[0]<actions[2][0] and r[1]==first]
    first_open=next((r for r in rows if actions[2][0]<r["seq"]<actions[3][0] and r["kind"]=="open-owned" and r["owner"]==first),None)
    need(pa and first_open is not None and (first_open["index"],first_open["offset"])==(pa[-1][2],pa[-1][3]),"actual paused source offset not preserved on explicit resume")
    need(all(r["owner"] in (first,second) for r in requests.values()),"unexpected other actual listening owner")
    return dict(scope="real-local-EPUB-system-intent-callback-only",owners=2,acceptedIntentIntervals=3,requests=len(requests),ranges=sum(len(v.get("ranges",[])) for v in requests.values()),traceSHA256=sha(raw),physicalAudio=False,nonzeroAnchor=False)
def storage(data,expected,d09):
    root=data/"Library/Application Support/Collection";need(root.is_dir() and not root.is_symlink(),"actual collection root")
    path=root/(DIGEST+".epub");need(d09.evidence_file(path,len(expected))==expected,"exact actual original EPUB")
    need([x.name for x in root.iterdir() if x.suffix.lower() in (".txt",".epub",".pdf",".docx")]==[path.name],"unexpected/duplicate actual original")
    catalog=d09.read_json(root/"index.json");rows=catalog["volumes"]
    need(type(rows) is list and len(rows)==1 and catalog.get("removed") in (None,[]) and all(rows[0].get(k)==v for k,v in dict(id=DIGEST,title="潮汐回声",author="合成校验",source=None,file=path.name).items()),"exact actual EPUB catalog")
    incoming=root/"Incoming";need(d09.absent(incoming) or incoming.is_dir() and not incoming.is_symlink() and not any(incoming.iterdir()),"actual pending import")
    need(d09.evidence_file(data/"Library/Application Support/c-intent-files-observed",64)==b"single-match","durable actual unique selection")
    lifecycle={k:d09.lifecycle_marker(data/"tmp"/("d09-"+k),k=="selected") for k in ("handoff","created","cancelled","dismissed","selected")}
    if not d09.absent(data/"tmp/d09-cancelled"):lifecycle["cancelled"]=True
    checks=dict(callback=d09.evidence_file(data/"tmp/d09-selected",64)==b"single-match",byte_match=True,catalog=True,lifecycle=lifecycle)
    d09.successful_checks(checks)
    return checks
def collect(root,ref,out):
    d09=module(root,ref,D09,"c_d09_actual");raw=exact(root,ref,A06);nodes=[x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name=="read_container"];need(len(nodes)==1,"exact actual phone container predicate")
    ns=dict(d09=d09,need=d09.require,os=os,re=re,sp=sp,Path=Path,BUNDLE="com.jin.duoreader")
    exec(compile(ast.Module(body=nodes,type_ignores=[]),"actual_container","exec"),ns)
    expected,sentences=fixture(root,ref);data=ns["read_container"]();path=data/"tmp/c-intent-observed.jsonl"
    before=d09.evidence_file(path,256<<10);detail=validate_trace(before,sentences);checks=storage(data,expected,d09)
    need(data==ns["read_container"]() and before==d09.evidence_file(path,256<<10) and checks==storage(data,expected,d09),"actual callback/storage changed during collection")
    with (Path(out)/"checks.json").open("x") as f:json.dump(checks,f,sort_keys=True)
    # Future private encrypted log only for independent full replay. No raw
    # audio, text or provider response; ledger has request IDs/hashes/ranges.
    print("C_INTENT_STORAGE",json.dumps(STORAGE,sort_keys=True),flush=True)
    print("C_INTENT_TRACE",base64.b64encode(before).decode("ascii"),flush=True)
    print("C_INTENT_TRACE_CHECK",json.dumps(detail,sort_keys=True),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--ref",required=True);p.add_argument("--proof",type=Path,default=Path("citation-proof"));a=p.parse_args();collect(ROOT,a.ref,a.proof)
