#!/usr/bin/env python3
"""Current strict grouped preview release, exact source-only replay."""
import hashlib,json,re,sys,unicodedata
from pathlib import Path
root=Path(sys.argv[1]);here=Path(__file__).resolve().parent
R=json.loads((here/"recipe.json").read_bytes())
def need(x,m):
    if not x:raise ValueError(m)
def sha(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
raw={}
for p,h in R["context_pins"].items():
    s=(root/p).read_bytes().decode("utf-8","strict")
    need(sha(s)==h,"pin "+p);raw[p]=s
def edit(s,es,rev=False):
    for e in reversed(es) if rev else es:
        a,b=(e["before"],e["after"]) if isinstance(e,dict) else e
        if rev:a,b=b,a
        need(bool(a) and s.count(a)==1,"anchor "+a[:100])
        s=s.replace(a,b,1)
    return s
M=json.loads(raw[R["baseline_manifest"]])
def prior(p):
    raw_source=raw[p];s=raw_source;history=[]
    for op in M["plans"][p]["ops"]:
        es=json.loads(raw[op["recipe"]])
        for key in op["ptr"]:es=es[key]
        need("slice" not in op and not op.get("rebindText"),"unexpected prior scope")
        out=edit(s,es)
        need(sha(out)==op["sha"] and edit(out,es,True)==s,"prior "+p)
        history+=es;s=out
    need(edit(s,history,True)==raw_source,"full inverse "+p)
    return s
b="DuoReader/CitationBrowser.swift";d="DuoReader/CitationDecision.swift";a="DuoReader/AtlasPresentation.swift";r="DuoReader/CitationReview.swift";directory="DuoReader/AtlasBookDirectory.swift"
before={b:prior(b),d:raw[d],a:raw[a]}
review=prior(r);atlas=prior(directory)
out={}
for f in R["files"]:
    p=f["path"];s=before[p]
    need(sha(s)==f["input_sha"],"exact input "+p)
    out[p]=edit(s,f["edits"])
    need(sha(out[p])==f["output_sha"] and edit(out[p],f["edits"],True)==s,"post/inverse "+p)
def apply_body(s):return s.split("    private func apply(_ action: Choice)",1)[1].split("    private var isSource: Bool",1)[0]
scopes={
 "browserApply":apply_body(out[b]),
 "browserReview":out[b].split("    private func review(_ pair: Pair)",1)[1].split("    static func source(",1)[0],
 "decisionRead":out[d].split("extension CollectionStore {",1)[1].split("    func checkedDecision(",1)[0],
 "member":out[a].split("    struct Member {",1)[1].split("    struct Group {",1)[0],
 "project":out[a].split("    mutating func project(",1)[1].split("extension CollectionStore {",1)[0]}
n=nn=0
for key,tokens in R["controls"].items():
    for t in tokens:
        need(t in scopes[key] and t not in scopes[key].replace(t,""),"source/removal "+key+" "+t);n+=1
for key,tokens in R["forbidden"].items():
    for t in tokens:
        need(t not in scopes[key] and t in scopes[key]+t,"forbidden/injection "+key+" "+t);nn+=1
need(before[d].split("    func checkedDecision(",1)[1]==out[d].split("    func checkedDecision(",1)[1],"existing decision verification/writer exact")
need(before[a].split("    struct Group {",1)[1]==out[a].split("    struct Group {",1)[1],"projection and writer exact")
need(before[b].split("    private func apply(",1)[0]==out[b].split("    private func apply(",1)[0],"read-only source navigation and fresh request exact")
need(apply_body(before[b]).split("            } catch CollectionStore.CitationDecisionError.unavailable",1)[0]==
     apply_body(out[b]).split("            } catch CollectionStore.CitationDecisionError.unavailable",1)[0],"actual verified explicit action and real conflict unchanged")
need(before[b].split("    static func source(",1)[1]==out[b].split("    static func source(",1)[1],"actual source view unchanged")
# Both-side source proofs from the exact untouched strict current E01.
for t in ("captures.allSatisfy { RecordWitness.capture","let rows = await AtlasSourceCheck.load(volume, in: store)",
          "guard current() else { return [] }","verifiedSources.count >= 2",
          "let finalCheck = Task.detached","VolumeSnapshot.open(source)","guard valid, current() else",
          "a.title.utf8.elementsEqual(b.title.utf8)","a.sentence.utf8.elementsEqual(b.sentence.utf8)",
          "return matches.first(where: { exactPair($0, pair) })"):
    need(t in review,"untouched strict pair proof "+t)
for t in ("StrictReadingRecordJSON.readingRecord(from: data)","guard !record.seen.isEmpty",
          "excerpt.dwellRevision == source.revision","book.paragraphs[excerpt.index].utf8.elementsEqual(excerpt.text.utf8)",
          "latest == data else { return nil }"):
    need(t in atlas,"untouched strict source admission "+t)
# Interpret exact Swift assigned states, not the whole UI or its scheduling.
def assignment(s,label):
    span=apply_body(s).split(label,1)[1].split("\n            }",1)[0]
    state=dict(confirmed=True,grouped=True,preview=["prior"],conflict=False,rows=["verified"],decisionError=None)
    for line in span.splitlines():
        match=re.fullmatch(r"(confirmed|grouped|preview|conflict|rows|decisionError) = (.*)",line.strip())
        if match:
            k,v=match.groups()
            state[k]={"nil":None,"[]":[],"false":False,"true":True}.get(v,v)
    return state
def renders(s,st):
    line=next(x for x in s.splitlines() if "if " in x and "grouped && !preview.isEmpty" in x)
    return ("confirmed == true" not in line or st["confirmed"] is True) and st["grouped"] and bool(st["preview"])
pre=assignment(before[b],"} catch {")
post=assignment(out[b],"} catch {")
unavailable=assignment(out[b],"} catch CollectionStore.CitationDecisionError.unavailable {")
conflict=assignment(out[b],"} catch CollectionStore.CitationDecisionError.conflict {")
t1="Caf\u00e9";t2="Cafe\u0301"
checks=[renders(before[b],pre),not renders(out[b],post),post["confirmed"] is None,post["grouped"] is False,
        not post["preview"],len(post["rows"])==1,post["conflict"] is False,bool(post["decisionError"]),
        not unavailable["rows"],not renders(out[b],unavailable),conflict["conflict"] is True,
        conflict["confirmed"] is True,renders(out[b],conflict),
        "throw CitationDecisionError.conflict" in before[d],
        out[d].count("throw CitationDecisionError.invalidRecords")==2,
        before[d].split("    func checkedDecision",1)[1]==out[d].split("    func checkedDecision",1)[1],
        before[a].split("    struct Group",1)[1]==out[a].split("    struct Group",1)[1],
        unicodedata.normalize("NFC",t1)==unicodedata.normalize("NFC",t2),t1.encode()!=t2.encode(),
        "passage.book.utf8.elementsEqual(citation.title.utf8)" in out[a],
        "passage.lines[0].utf8.elementsEqual(citation.sentence.utf8)" in out[a]]
need(len(checks)==R["projectionChecks"] and all(checks),"actual catch/render/title projection")
print(f"{len(raw)} pins, 3 exact forward/inverse source posts; {n} positive + {nn} forbidden source mutations; {len(checks)} actual assignment/render/title projection checks; unchanged read-only strict review and existing writer bodies; no Swift/native.")
