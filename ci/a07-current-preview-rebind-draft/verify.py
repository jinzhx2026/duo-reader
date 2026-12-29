#!/usr/bin/env python3
"""Read-only exact A07 current rebind; no source output or execution."""
import hashlib,json,re,sys
from pathlib import Path
root=Path(sys.argv[1]);here=Path(__file__).resolve().parent
R=json.loads((here/"recipe.json").read_bytes())
def need(x,m):
    if not x:raise ValueError(m)
def sha(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
raw={}
for p,h in R["pins"].items():
    s=(root/p).read_bytes().decode("utf-8","strict")
    need(sha(s)==h,"pin "+p);raw[p]=s
def edit(s,es,rev=False):
    for e in reversed(es) if rev else es:
        a,b=(e["before"],e["after"]) if isinstance(e,dict) else e
        if rev:a,b=b,a
        need(bool(a) and s.count(a)==1,"anchor "+a[:90])
        s=s.replace(a,b,1)
    return s
p=R["path"];base=raw[p];s=base;history=[]
M=json.loads(raw[R["prior_manifest"]])
for op in M["plans"][p]["ops"]:
    es=json.loads(raw[op["recipe"]])
    for k in op["ptr"]:es=es[k]
    need("slice" not in op and not op.get("rebindText"),"prior scope")
    out=edit(s,es)
    need(sha(out)==op["sha"] and edit(out,es,True)==s,"prior exact/inverse")
    history+=es;s=out
for name in R["prior_follow"]:
    f=next(f for f in json.loads(raw[name])["files"] if f["path"]==p)
    need(sha(s)==f["input_sha"],"prior input "+name)
    out=edit(s,f["edits"])
    need(sha(out)==f["output_sha"] and edit(out,f["edits"],True)==s,"prior output/inverse "+name)
    history+=f["edits"];s=out
need(sha(s)==R["input_sha"] and edit(s,history,True)==base,"prior full inverse")
patch=raw[R["old_patch"]]
marker="diff --git a/DuoReader/ReaderScreen.swift b/DuoReader/ReaderScreen.swift"
need(patch.count(marker)==1,"two path patch boundary")
helper_side,reader_side=patch.split(marker)
helper_hunks=re.split(r"^@@[^\n]*\n",helper_side,flags=re.M)
need(len(helper_hunks)==2 and "new file mode" in helper_hunks[0],"exact helper donor")
helper="".join(l[1:]+"\n" for l in helper_hunks[1].split("\n") if l.startswith("+"))
need(sha(helper)==R["helper"]["sha"] and not (root/R["helper"]["path"]).exists(),"helper not active/already exact donor")
hunks=[]
for h in re.split(r"^@@[^\n]*\n",reader_side,flags=re.M)[1:]:
    hunks.append({"before":"".join(l[1:]+"\n" for l in h.split("\n") if l[:1] in (" ","-")),
                  "after":"".join(l[1:]+"\n" for l in h.split("\n") if l[:1] in (" ","+"))})
need(len(hunks)==len(R["stages"])==5 and [s.count(e["before"]) for e in hunks]==R["raw_hunk_counts"],"exact five original hunk counts")
out=s;effective=[]
for i,(e,h) in enumerate(zip(hunks,R["stages"])):
    need(sha(e["before"])==h["old_before"] and sha(e["after"])==h["old_after"],"original hunk hash")
    if i==0:
        line=R["first_context_remove"]
        need(all(e[k].count(line)==1 for k in ("before","after")),"one identical old RTL context")
        e={k:v.replace(line,"",1) for k,v in e.items()}
    need(sha(e["before"])==h["before"] and sha(e["after"])==h["after"] and sha(out)==h["input"],"effective hunk/input")
    n=edit(out,[e])
    need(sha(n)==h["output"] and edit(n,[e],True)==out,"hunk exact/inverse")
    effective.append(e);out=n
need(sha(out)==R["output_sha"] and edit(out,effective,True)==s,"full A07 inverse")
for u in R["unchanged"]:
    def block(t):
        need(t.count(u["start"])==1 and t.count(u["end"])==1,"unique untouched block anchors")
        begin=t.index(u["start"]);end=t.index(u["end"])
        need(end>begin+len(u["start"]),"ordered untouched block anchors")
        return t[begin:end]
    need(block(s)==block(out) and sha(block(s))==u["sha"],"unrelated scope "+u["start"])
need("ProgressPreviewDisplay" not in s and "ProgressPreviewDisplay" in out,"known missing dependency")
print(f"{len(raw)} exact raw pins; 3 prior exact stages; 5 original/rebound hunk forward/inverse and full inverse; 5 untouched blocks; exact absent helper donor {sha(helper)}; output {sha(out)}")
print("SOURCE_ONLY_IN_MEMORY; no file output, Swift, native, test rerun or activation")
