#!/usr/bin/env python3
"""Narrow read-only E07/listening delta over exact prior source manifest."""
import hashlib,json,re,sys
from pathlib import Path
root=Path(sys.argv[1])
D=json.loads((Path(__file__).resolve().parent/"manifest.json").read_bytes())
def need(x,m):
    if not x: raise ValueError(m)
def sha(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
raw={}
for p,h in D["pins"].items():
    s=(root/p).read_bytes().decode("utf-8","strict")
    need(sha(s)==h,"pin "+p);raw[p]=s
def exact(s,a,b):
    need(bool(a) and s.count(a)==1,"anchor "+a[:80])
    return s.replace(a,b,1)
def edit(s,es,rev=False):
    for e in reversed(es) if rev else es:
        a,b=(e["before"],e["after"]) if isinstance(e,dict) else e
        if rev: a,b=b,a
        if not a:
            need(not s,"new source not empty");s=b
        else:s=exact(s,a,b)
    return s
def patch_edits(patch,path):
    lines=patch.split("\n");active=False;es=[];i=0
    while i<len(lines):
        line=lines[i]
        if line.startswith("diff --git "):active=line.endswith(" b/"+path)
        elif line.startswith("--- a/") and not patch.startswith("diff --git "):active=line=="--- a/"+path
        if active and line.startswith("@@ "):
            a,b=[],[];i+=1
            while i<len(lines) and lines[i][:1] in (" ","+","-") and not lines[i].startswith("--- a/"):
                x=lines[i]
                if x[0]!="+":a.append(x[1:])
                if x[0]!="-":b.append(x[1:])
                i+=1
            es.append(dict(before="\n".join(a)+"\n" if a else "",after="\n".join(b)+"\n" if b else ""));continue
        i+=1
    return es
def hunks(p):
    out=[]
    for h in re.split(r"^@@ [^\n]+\n",p,flags=re.M)[1:]:
        lines=[l for l in h.split("\n") if l and l[0] in " +-"]
        out.append({"before":"".join(l[1:]+"\n" for l in lines if l[0]!="+"),"after":"".join(l[1:]+"\n" for l in lines if l[0]!="-")})
    return out
m=json.loads(raw[D["baselineManifest"]])
base={};n=0
for path in D["baselineSubset"]:
    s=raw[path];orig=s;steps=[]
    for op in m["plans"][path]["ops"]:
        es=json.loads(raw[op["recipe"]])
        for key in op["ptr"]:es=es[key]
        if "slice" in op:es=es[slice(*op["slice"])]
        need(not op.get("rebindText"),"unexpected Store rebind "+path)
        next=edit(s,es)
        need(sha(next)==op["sha"] and edit(next,es,True)==s,"baseline stage "+path)
        s=next;steps.extend(es);n+=1
    need(sha(s)==D["baselinePostHashes"][path] and edit(s,steps,True)==orig,"baseline inverse "+path)
    base[path]=s
E=json.loads(raw[D["recipes"]["e07"]]);A=json.loads(raw[D["recipes"]["audio"]]);out={};prior={}
for path in D["futureHelpers"]:need(not (root/path).exists(),"unexpected active helper "+path)
for f in E["files"]:
    p=f["path"];s=base[p] if p=="DuoReader/StarAtlas.swift" else raw.get(p,"")
    orig=s;esall=[]
    need(sha(s)==f["input_sha"],"E07 input "+p)
    if p!="DuoReader/StarAtlas.swift":
        for q in E["prior_patches"]:
            es=patch_edits(raw[q],p);next=edit(s,es)
            need(edit(next,es,True)==s,"E07 patch inverse "+q)
            s=next;esall.extend(es)
        need(sha(s)==E["prior_posts"][p] and edit(s,esall,True)==orig,"E07 prior "+p)
    next=edit(s,f["edits"])
    need(sha(next)==f["output_sha"] and edit(next,f["edits"],True)==s,"E07 post "+p)
    out[p]=next;prior[p]=esall+f["edits"]
ip=raw["ci/audio-session-intent-draft/listening-intent.patch"]
def section(path):
    marker="diff --git a/"+path+" b/"+path+"\n"
    need(ip.count(marker)==1,marker)
    return hunks(ip.split(marker)[1].split("diff --git")[0])
path="DuoReader/ReadingLamp.swift";stock=raw[path]
tt=hunks(raw["ci/audio-terminal-exact-inert/ReadingLamp.swift.patch"])
cc=hunks(raw["ci/c-completed-settings-draft/completed-settings.patch"])
ii=section(path);joint=edit(edit(stock,tt),cc)
need(sha(joint)==A["expectedJoint"] and edit(edit(joint,cc,True),tt,True)==stock,"joint")
rb=A["rebind"];i=rb["intentIndex"]
need([j for j,e in enumerate(ii) if joint.count(e["before"])!=1]==[i],"unique settings collision")
ri=[dict(x) for x in ii]
ri[i]["before"]=exact(ri[i]["before"],rb["old"],rb["completed"])
ri[i]["after"]=exact(ri[i]["after"],rb["intent"],rb["combined"])
final=edit(edit(joint,ri),[A["extension"]])
need(sha(final)==A["expectedLamp"] and edit(edit(final,[A["extension"]],True),ri,True)==joint,"first lamp order")
rc=[dict(x) for x in cc]
rc[1]["before"]=exact(exact(rc[1]["before"],rb["old"],rb["intent"]),rb["closeOld"],rb["closeNew"])
rc[1]["after"]=exact(exact(rc[1]["after"],rb["completed"],rb["combined"]),rb["closeOld"],rb["closeNew"])
other=edit(edit(stock,ii),tt);alt=edit(edit(other,rc),[A["extension"]])
need(alt==final and edit(edit(alt,[A["extension"]],True),rc,True)==other and edit(edit(other,tt,True),ii,True)==stock,"second lamp order")
out[path]=final
audio={}
for p,x in A["other"].items():
    es=hunks(raw["ci/c-preview-lifecycle-draft/preview-route-loss.patch"]) if p=="DuoReader/LampSettings.swift" else section(p)
    need(len(es)==x["hunks"],"audio hunk count "+p)
    orig=raw.get(p,"");next=edit(orig,es)
    need(sha(next)==x["post"] and edit(next,es,True)==orig,"audio post "+p)
    audio[p]=es
    if p!="DuoReader/LampSettings.swift":out[p]=next
p="DuoReader/LampSettings.swift"
one=edit(out[p],audio[p]);audio_first=edit(raw[p],audio[p]);two=edit(audio_first,prior[p])
need(one==two and sha(one)==D["sharedLampOrders"],"settings both orders")
need(edit(one,audio[p],True)==out[p] and edit(one,prior[p],True)==audio_first,"settings inverse")
need(edit(edit(one,audio[p],True),prior[p],True)==raw[p] and edit(edit(two,prior[p],True),audio[p],True)==raw[p],"settings full inverse")
out[p]=one
for p,h in D["priorPostHashes"].items():need(sha(out[p])==h,"delta scoped prior "+p)
need(set(out)==set(D["priorPostHashes"]),"delta prior outputs")
R=json.loads(raw[D["recipes"]["repair"]])
for f in R["files"]:
    p=f["path"];s=out[p] if p in out else base[p]
    need(sha(s)==f["input_sha"],"turn repair input "+p)
    post=edit(s,f["edits"])
    need(sha(post)==f["output_sha"] and edit(post,f["edits"],True)==s,"turn repair post/inverse "+p)
    need(f["output_sha"]==D["repairPosts"][p],"repair map "+p)
    out[p]=post
for p,h in D["postHashes"].items():need(sha(out[p])==h,"delta final "+p)
need(set(out)==set(D["postHashes"])==set(D["compilerDeltaTargets"]),"delta outputs")
need("      - path: DuoReader\n" in raw["project.yml"],"future helper group")
prior_app=set(m["compilerSourceInventory"]["app"])
need(set(D["compilerDeltaTargets"])-set(D["futureHelpers"]) <= prior_app,"candidate app target membership")
need(not (set(D["futureHelpers"]) & prior_app),"new helper already in prior map")
print(f'{len(raw)} delta/context pins; {n} selected prior stages (not all 181); {len(out)} exact delta postimages; ReadingLamp/settings both orders/inverses; three turn repair forward/inverse stages.')
print("SOURCE ONLY; E07 and audio typed caller source delta verified; no Swift, model, audio, native, UI or persistence proof.")
