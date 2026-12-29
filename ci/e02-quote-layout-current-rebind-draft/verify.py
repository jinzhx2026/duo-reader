#!/usr/bin/env python3
"""Read-only E02 full quote layout rebind; preserves current strict and B12.
No checkout changes, Swift, simulator, native or evidence access.
"""
import hashlib,json,sys
from pathlib import Path
R=json.loads(Path(__file__).with_name("recipe.json").read_bytes())
root=Path(sys.argv[1])
def need(x,m):
    if not x: raise ValueError(m)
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
D=json.loads(raw[R["audio_delta_manifest"]])
B=json.loads(raw[R["b12_recipe"]])
def prior(path):
    s=raw[path];all_es=[]
    for op in M["plans"][path]["ops"]:
        es=json.loads(raw[op["recipe"]])
        for key in op["ptr"]:es=es[key]
        if "slice" in op:es=es[slice(*op["slice"])]
        need(not op.get("rebindText"),"unexpected Store rebind")
        next=edit(s,es)
        need(sha(next)==op["sha"] and edit(next,es,True)==s,"prior stage "+path)
        s=next;all_es.extend(es)
    need(edit(s,all_es,True)==raw[path],"prior full inverse "+path)
    return s
def file(recipe,path):return next(f for f in recipe["files"] if f["path"]==path)
def checked(s,f):
    need(sha(s)==f["input_sha"],"input "+f["path"])
    next=edit(s,f["edits"])
    need(sha(next)==f["output_sha"] and edit(next,f["edits"],True)==s,"post/inverse "+f["path"])
    return next
n="DuoReader/ReadingNote.swift";st="DuoReader/StarAtlas.swift";rs="DuoReader/ReaderScreen.swift";ve="DuoReader/VerifiedAtlasNoteEditor.swift"
note=prior(n);need(sha(note)==R["note_pre_b12_sha"],"note pre B12")
bn=file(B,n);b12=checked(note,bn);nf=file(R,n)
combined=checked(b12,nf);standalone=edit(note,nf["edits"])
need(sha(standalone)==R["note_layout_standalone_sha"] and edit(standalone,nf["edits"],True)==note,"layout standalone")
need(edit(standalone,bn["edits"])==combined,"B12/layout opposite order")
need(edit(edit(combined,nf["edits"],True),bn["edits"],True)==note,"B12-layout full inverse")
need(edit(edit(combined,bn["edits"],True),nf["edits"],True)==note,"layout-B12 full inverse")
marker="#if targetEnvironment(simulator)\n// Read the existing UIKit selection without establishing a new focus binding."
need(b12.count(marker)==combined.count(marker)==1 and b12.split(marker,1)[1]==combined.split(marker,1)[1],"B12 diagnostics suffix changed")
star=prior(st)
e7=json.loads(raw[D["recipes"]["e07"]]);star=checked(star,file(e7,st))
star_post=checked(star,file(R,st))
reader=prior(rs);repair=json.loads(raw[D["recipes"]["repair"]])
reader=checked(reader,file(repair,rs))
need(sha(reader)==R["reader_screen_sha"],"actual updated reader caller")
direct=raw[R["direct_editor_donor"]];dr=json.loads(raw[R["direct_editor_recipe"]])
before_direct=edit(direct,dr["edits"])
need(sha(before_direct)==R["direct_editor_sha"] and edit(before_direct,dr["edits"],True)==direct,"direct editor baseline")
direct_b12=checked(before_direct,file(B,ve))
need(sha(direct_b12)==R["direct_editor_b12_sha"],"direct B12")
need("Text(p.fullRow).font(.system(.body, design: .serif))" in direct_b12 and
     ".fixedSize(horizontal: false, vertical: true)" in direct_b12 and
     '.modifier(DraftEvidence(page: p.paragraph + 1, editorID: "verified-note-text"))' in direct_b12,"direct editor unchanged full display/evidence")
old=raw[R["old_layout_patch"]]
need("+                        .foregroundStyle(AtlasInk.silver).lineLimit(nil).fixedSize(horizontal: false, vertical: true)" in old,"existing layout-only predecessor")
bpatch=raw[R["b12_patch"]]
need([l for l in bpatch.splitlines() if l.startswith("--- a/")]==["--- a/DuoReaderUITests/DraftTests.swift"],"older B12 independent test scope")
scopes={
 "sample":combined.split("struct ReadingNote: View",1)[1].split("struct OwnedReaderNoteEditor",1)[0],
 "owned":combined.split("struct OwnedReaderNoteEditor",1)[1].split(marker,1)[0],
 "star":star_post.split("    private var notes: some View",1)[1].split("    private var ",1)[0]}
for k,t in R["controls"]:
    need(t in scopes[k],"missing "+k+" "+t)
    need(t not in scopes[k].replace(t,""),"removal mutant "+t)
for k,t in R["forbidden"]:
    need(t not in scopes[k],"forbidden "+k+" "+t)
    need(t in scopes[k]+t,"injection mutant "+t)
# The actual Canvas/control path remains unchanged, and the old fixed
# combined35 harness is historical rather than a current-source receipt.
spread=raw["DuoReader/SpreadReader.swift"];continuous=raw["DuoReader/ContinuousReader.swift"]
need("    }.frame(width: chapter.size.width, height: chapter.size.height)" in spread and
     ".onTapGesture(count: 2) { point in" in spread and
     "guard !previewOnly, landing == nil, drag == 0, let onOffset else { return }" in spread and
     "CTLineGetStringIndexForPosition" in spread,"actual Canvas gate")
need("SpreadReader(book: edition.book" in continuous and "onQuote: editQuote" in reader,"actual continuous caller")
need("return ReadingNote(title: book.title, page: index, passage: selected" in reader,"actual sample editor caller")
need("DuoReader/SpreadReader.swift" not in M["plans"] and "DuoReader/ContinuousReader.swift" not in M["plans"] and
     "DuoReader/SpreadReader.swift" not in D["postHashes"] and "DuoReader/ContinuousReader.swift" not in D["postHashes"],"unexpected current Canvas delta")
test=raw["ci/e02-continuous-native-draft/E02ContinuousNoteTests.swift"]
need("<= 1" in test and ".doubleTap()" in test and 'try tap(editor, "type note")' in test and 'app.buttons["note-save"]' in test,"actual retained interaction gate")
need("preliminaryAXOnly=true" in raw["ci/e02-note-quote-layout-draft/check.py"],"preliminary layout only")
need("geometryFailure" in raw["ci/e02-canvas-geometry-diagnostic-draft/geometry-diagnostic.patch"],"unchanged original geometry diagnostic")
need(set(f["path"] for f in R["files"]) <= set(M["compilerSourceInventory"]["app"]),"existing app target paths")
print(f'{len(raw)} exact context pins; sample+typed note/B12 both exact orders and full inverses; two final layout postimages, direct B12 editor unchanged.')
print(f'{len(R["controls"])} positive and {len(R["forbidden"])} forbidden source controls, {len(R["controls"])+len(R["forbidden"])} removal/injection refusals; actual Canvas/caller and B12 evidence retained.')
print("SOURCE ONLY; no actual geometry, optical, Swift, hit, save or native result.")
