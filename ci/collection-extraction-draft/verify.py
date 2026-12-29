#!/usr/bin/env python3
"""Execute only extraction sanitizer in isolated temporary inputs; never swiftc, app, workflow, or signing."""
import hashlib,json,pathlib,re,subprocess,sys,tempfile
here=pathlib.Path(__file__).resolve().parent
r=json.loads((here/"recipe.json").read_bytes())
root=pathlib.Path(sys.argv[1])
def need(v,msg):
    if not v: raise ValueError(msg)
def blob(text):
    b=text.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def apply(text,es,reverse=False):
    for e in reversed(es) if reverse else es:
        a,b=(e["after"],e["before"]) if reverse else (e["before"],e["after"])
        need(a and text.count(a)==1,"anchor")
        text=text.replace(a,b,1)
    return text
stock={}
for p,h in r["context_pins"].items():
    stock[p]=(root/p).read_bytes().decode("utf-8","strict")
    need(blob(stock[p])==h,"pin "+p)
file=r["files"][0]
post=apply(stock[file["path"]],file["edits"])
need(blob(post)==file["output_sha"] and apply(post,file["edits"],True)==stock[file["path"]],"exact script")
# Preserve actual compiler command and all fixture result checking byte-identically.
anchor=file["edits"][0]["before"]
need(post[post.index(anchor):]==stock[file["path"]][stock[file["path"]].index(anchor):],"compiler and output unchanged")
code=post.split("python3 - \"$build\" <<'PY'\n",1)[1].split("\nPY\n",1)[0]
def pre(text):
    lines=text.splitlines(keepends=True)
    idx=next(i for i,l in enumerate(lines) if l.startswith("@MainActor"))
    return "".join(lines[:idx])
def hall(text):
    lines=text.splitlines(keepends=True)
    idx=next(i for i,l in enumerate(lines) if l.startswith("struct HallRack"))
    return "".join(lines[idx:])
def book(text):
    lines=text.splitlines(keepends=True)
    i=next(i for i,x in enumerate(lines) if x.startswith("struct Book: Identifiable"))
    j=next(i+j for j,x in enumerate(lines[i:]) if x.startswith("#if targetEnvironment"))
    return "import SwiftUI\n"+"".join(lines[i:j])
app=stock["DuoReader/DuoReaderApp.swift"]
opening=json.loads(stock[r["opening_recipe"]])
af=next(x for x in opening["files"] if x["path"]=="DuoReader/DuoReaderApp.swift")
ap=apply(app,af["edits"])
need(blob(ap)==af["output_sha"],"opening Book post")
stockStore=stock["DuoReader/CollectionStore.swift"]
stores=[stockStore]
if len(sys.argv)==3:
    composed=pathlib.Path(sys.argv[2]).read_bytes().decode("utf-8","strict")
    need(blob(composed) in [r["expected"]["composedStore"]]+r["expected"]["composedStoreAlternates"],"exact combined Store")
    stores.append(composed)
def run(inputs,should_pass):
    with tempfile.TemporaryDirectory() as dir:
        temp=pathlib.Path(dir)
        for p,value in inputs.items():
            path=temp/p;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(value.encode("utf-8","strict"))
        result=subprocess.run([sys.executable,"-","build"],input=code.encode("utf-8"),cwd=temp,capture_output=True)
        after=(temp/"build/Book.swift").read_bytes().decode("utf-8","strict")
        need((result.returncode==0)==should_pass,"unexpected sanitizer result "+result.stderr.decode())
        # Failure must leave Book unchanged, success must leave all other files unchanged.
        if not should_pass: need(after==inputs["build/Book.swift"],"failed sanitizer rewrote Book")
        for p,text in inputs.items():
            if p!="build/Book.swift": need((temp/p).read_bytes()==text.encode("utf-8"),"other file changed "+p)
        return after
base={"build/Rules.swift":pre(stock["DuoReader/SourcePolicy.swift"]),"build/Index.swift":pre(stockStore)+hall(stockStore),"build/Book.swift":book(app),"DuoReader/LibraryTexts.swift":stock["DuoReader/LibraryTexts.swift"],"DuoReader/LibraryCatalog.swift":stock["DuoReader/LibraryCatalog.swift"],"ci/CollectionChecks.swift":stock["ci/CollectionChecks.swift"]}
block="    var preparedSnapshot: VolumeSnapshot? = nil\n    var preparedImport: Bool { preparedSnapshot != nil }\n"
expected=base["build/Book.swift"].replace(block,"",1)
n=0
for st in stores:
    for src in [app,ap]:
        inputs={**base,"build/Index.swift":pre(st)+hall(st),"build/Book.swift":book(src)}
        out=run(inputs,True)
        need(out==expected,"sample catalog / Book fields changed")
        n+=1
mutants=0
tokens=["preparedSnapshot","preparedImport","preparedOpening","VolumeSnapshot","OpeningTextPreview","CollectionStore"]
for p in base:
    for token in tokens:
        run({**base,p:base[p]+"\nlet "+token+" = 1\n"},False);mutants+=1
b=base["build/Book.swift"]
for altered in [b.replace(block,""),b+block,b.replace("VolumeSnapshot?","OtherType?"),b.replace("struct Book: Identifiable {","struct Other {"),b+"struct Book: Identifiable {"]:
    run({**base,"build/Book.swift":altered},False);mutants+=1
comment="// DORMANT CONTRACT IMPLEMENTATION: proposed in CollectionStore.swift, not an app source.\n"
run({**base,"build/Index.swift":base["build/Index.swift"]+comment},True);n+=1
for p,extra in [("build/Index.swift",comment+comment),("build/Rules.swift",comment),("build/Index.swift",comment.replace("not an app source.","other source."))]:
    run({**base,p:base[p]+extra},False);mutants+=1
print(f"{len(stock)} exact pins; script reversible; {n} actual isolated extraction positives, {mutants} actual negative cases; compiler/output unchanged")
print("No Swift compile or application/runtime; combined Store is verified only if exact optional path provided.")
