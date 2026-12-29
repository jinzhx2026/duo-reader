#!/usr/bin/env python3
"""Execute actual fixture prepare functions on isolated copies, without Swift/CI/native."""
import hashlib,json,pathlib,sys,tempfile,os,textwrap,io,base64,zipfile
here=pathlib.Path(__file__).resolve().parent
r=json.loads((here/"recipe.json").read_bytes())
root=pathlib.Path(sys.argv[1])
def need(v,msg):
    if not v: raise ValueError(msg)
def blob(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def edit(s,es,rev=False):
    for e in reversed(es) if rev else es:
        a,b=(e["after"],e["before"]) if rev else (e["before"],e["after"])
        need(a and s.count(a)==1,"anchor")
        s=s.replace(a,b,1)
    return s
stock={}
for p,h in r["context_pins"].items():
    stock[p]=(root/p).read_bytes().decode("utf-8","strict")
    need(blob(stock[p])==h,"pin "+p)
post={}
for f in r["files"]:
    p=f["path"];b=stock[p];q=edit(b,f["edits"])
    need(blob(q)==f["output_sha"] and edit(q,f["edits"],True)==b,"script replay")
    post[p]=q
def get(p): return json.loads(stock[p])
def file(recipe,p): return next(f for f in recipe["files"] if f["path"]==p)
fixture_path="ci/CitationFaultControls.swift"
f=file(get(r["predecessors"]["fixture"]),fixture_path)
strict=edit(stock[fixture_path],f["edits"])
need(blob(strict)==f["output_sha"],"strict fixture")
star="DuoReader/StarAtlas.swift";a,b,c,d=map(get,r["predecessors"]["star"])
st=edit(edit(stock[star],a["prior_star"]["edits"]),file(a,star)["edits"])
for q in (b,c,d): st=edit(st,file(q,star)["edits"])
need(blob(st)==file(d,star)["output_sha"],"composed Star")
atlas="DuoReader/AtlasBookDirectory.swift";at=stock[atlas]
for q in map(get,r["predecessors"]["atlas"]): at=edit(at,file(q,atlas)["edits"])
need(blob(at)=="de3c2315ba3874899ec6fe338d0e40252dd5853a","composed Atlas")
shell=stock["ci/store_index.sh"]
# Execute only two exact pure/isolated file functions, not the shell or build.
inject_src=shell[shell.index("def inject("):shell.index('\ninject("DuoReaderApp"')]
epub_src=textwrap.dedent(shell[shell.index("    def epub(first, second):"):shell.index('    if os.environ.get("STALE_CITATION")')])
helpers={"Path":pathlib.Path,"io":io,"zipfile":zipfile,"base64":base64}
exec(compile(inject_src,"fixture-inject","exec"),helpers)
exec(compile(epub_src,"fixture-epub","exec"),helpers)
modules={}
for p,src in post.items():
    scope={}
    exec(compile(src,p,"exec"),scope)
    modules[p]=scope["prepare"]
def run(script,source,star_src,atlas_src,positive):
    old=os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        temp=pathlib.Path(tmp)
        try:
            for p,content in [(star,star_src),(atlas,atlas_src),("ci/TopicReturnTests.swift",stock["ci/TopicReturnTests.swift"]),("ci/BookSourceTests.swift",stock["ci/BookSourceTests.swift"])]:
                dest=temp/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(content)
            (temp/"DuoReaderUITests").mkdir()
            os.chdir(temp)
            try:
                result=modules[script](source,helpers["epub"],helpers["inject"])
            except ValueError:
                need(not positive,"valid seed rejected")
                need(not list((temp/"DuoReaderUITests").iterdir()),"invalid seed installed test")
                need((temp/star).read_text()==star_src and (temp/atlas).read_text()==atlas_src,"invalid seed injected view")
                return None
            need(positive,"unexpected seed accepted")
            need(result.count("record.save(key: source.key, store: .standard)")==1,"one seed write")
            need("UserDefaults.standard.set(1, forKey: source.key + \".paragraph\")" in result,"sidecar preserved")
            need("precondition(collection.index.volumes.isEmpty)" in result and "IsolatedF04Invalid" in result,"isolation guards")
            if script.endswith("topic_return.py"):
                for text in ['record.bookmarks = [0]','record.visit(ReadingWindow(count: 2, spread: false, anchor: 0))','record.remember(1, text: opened.paragraphs[1], terms: ["旧笺"])','precondition(record.seen == [0])','record.page == 1 && record.bookmarks == [0]']:
                    need(result.count(text)==1,"topic state "+text)
                need('let groups = ' not in result and 'if groups {' not in result,"old topic branch")
                need((temp/"DuoReaderUITests/TopicReturnTests.swift").read_text()==stock["ci/TopicReturnTests.swift"],"topic UI test changed")
                need((temp/star).read_text().count("CitationFaultControls(store: citationStore)")==1,"topic injection")
            else:
                for text in ['for i in 0..<23','if i != 21','if i == 20 || i == 22','verifiedRevision: i == 20 ? nil : "import-1:obsolete"','precondition(record.seen == Set(0..<23).subtracting([21]))','precondition(record.seen == [0])']:
                    need(result.count(text)==1,"book state "+text)
                need((temp/atlas).read_text().count("CitationFaultControls(store: store, onSource:")==2,"book injection")
                actual=(temp/"DuoReaderUITests/BookSourceTests.swift").read_text()
                need("__LEFT_KEY__" not in actual and "__RIGHT_KEY__" not in actual,"test digests")
                if "let groups = " in source:
                    need(result.count("if groups {")==1 and result.count('if title != "菜园" && title != "词典"')==1,"strict fallback guard")
                else: need(result.count('if ProcessInfo.processInfo.arguments.contains("-f04Groups") {')==1,"stock fallback")
            return result
        finally: os.chdir(old)
n=m=0
for script in modules:
    for source,ss,aa in [(stock[fixture_path],stock[star],stock[atlas]),(strict,st,at)]:
        run(script,source,ss,aa,True);n+=1
        for altered in [source.replace("            record.save(key: source.key, store: .standard)","            record.save(key: source.key, store: .standard)\n            record.save(key: source.key, store: .standard)"),source.replace("opened.capture(0, key: source.key","opened.capture(99, key: source.key")]:
            need(altered!=source,"mutant unchanged")
            run(script,altered,ss,aa,False);m+=1
print(f"{len(stock)} exact pins, 2 reversible scripts; {n} actual isolated prepare positives, {m} rejected altered seeds")
print("Actual Python fixture source injection only; no Swift compile, UI or native product behavior.")
