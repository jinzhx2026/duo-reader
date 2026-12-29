#!/usr/bin/env python3
"""Actual isolated Python preparation checks only; no Swift/CI/target/native."""
import hashlib,json,pathlib,sys,tempfile,os,textwrap,io,base64,zipfile,re,xml.etree.ElementTree as ET
here=pathlib.Path(__file__).resolve().parent
r=json.loads((here/"manifest.json").read_bytes())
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
new={}
for p,h in r["new_files"].items():
    new[p]=(here/p).read_bytes().decode("utf-8","strict")
    need(blob(new[p])==h,"new source "+p)
def get(p): return json.loads(stock[p])
def file(recipe,p): return next(f for f in recipe["files"] if f["path"]==p)
fixture_path="ci/CitationFaultControls.swift"
f=file(get(r["predecessors"]["fixture"]),fixture_path)
strict=edit(stock[fixture_path],f["edits"])
need(blob(strict)==r["expected"]["strict_fault"] and edit(strict,f["edits"],True)==stock[fixture_path],"strict fixture exact")
star="DuoReader/StarAtlas.swift";a,b,c,d=map(get,r["predecessors"]["star"])
st=edit(edit(stock[star],a["prior_star"]["edits"]),file(a,star)["edits"])
for q in (b,c,d): st=edit(st,file(q,star)["edits"])
need(blob(st)==r["expected"]["star"],"composed Star")
group="DuoReader/CitationReview.swift";gr=file(get(r["predecessors"]["group"]),group)
g=edit(stock[group],gr["edits"])
need(blob(g)==gr["output_sha"],"strict group exact")
graph=get(r["predecessors"]["graph"]);kg=file(graph,"DuoReader/KnowledgeMap.swift")
glossary="\n".join(e["after"] for e in kg["edits"])
for literal in ["番茄又称西红柿。","西红柿又称番茄。","苹果是一种水果。","苹果是一家科技公司。"]:
    need(literal in g and literal in glossary,"actual controlled row")
for term in ["番茄","西红柿","苹果"]:
    need(term in glossary and term not in stock["DuoReader/LibraryTexts.swift"],"controlled terms outside fresh sample vocab")
need("晴芒" not in new["prepare.py"] and "鹭纹" not in new["prepare.py"],"synthetic vocabulary")
need("晴芒" in stock["ci/TopicReturnTests.swift"] and "旧笺" in stock["ci/TopicReturnTests.swift"],"legacy test preserved")
for token in ["pair-sources","atlas-next","atlas-focus-back","topic-unavailable","atlas-topic-quote","个人留存 · 出处未获核对","重点个人笔记","atlas-\\(item.rawValue)"]:
    need(token in st,"actual view route "+token)
need('accessibilityIdentifier("topic-\\(index)")' in stock["DuoReader/Constellation.swift"],"actual node identity")
need("citation-unchanged" in stock["ci/CitationReaderFixture.swift"],"actual raw verification entry")
shell=stock["ci/store_index.sh"]
# The actual builder's two functions only; no shell/build/project execution.
inject_src=shell[shell.index("def inject("):shell.index('\ninject("DuoReaderApp"')]
epub_src=textwrap.dedent(shell[shell.index("    def epub(first, second):"):shell.index('    if os.environ.get("STALE_CITATION")')])
helpers={"Path":pathlib.Path,"io":io,"zipfile":zipfile,"base64":base64}
exec(compile(inject_src,"fixture-inject","exec"),helpers)
exec(compile(epub_src,"fixture-epub","exec"),helpers)
module={}
exec(compile(new["prepare.py"],"controlled-prepare","exec"),module)
pkg="ci/f05-controlled-topic-fixture-draft/F05ControlledTopicTests.swift"
def run(source,star_source=st,has_test=True,positive=False):
    old=os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        temp=pathlib.Path(tmp)
        try:
            inputs={star:star_source,"ci/TopicReturnTests.swift":stock["ci/TopicReturnTests.swift"]}
            if has_test: inputs[pkg]=new["F05ControlledTopicTests.swift"]
            for p,content in inputs.items():
                dest=temp/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(content.encode())
            (temp/"DuoReaderUITests").mkdir()
            os.chdir(temp)
            try:
                result=module["prepare"](source,helpers["epub"],helpers["inject"])
            except (ValueError,AssertionError,FileNotFoundError):
                need(not positive,"valid controlled fixture refused")
                need(not list((temp/"DuoReaderUITests").iterdir()),"negative installed test")
                need((temp/star).read_text()==star_source,"negative changed view")
                return None
            need(positive,"unexpected input accepted")
            need((temp/"ci/TopicReturnTests.swift").read_text()==stock["ci/TopicReturnTests.swift"],"legacy UI test changed")
            need((temp/"DuoReaderUITests/F05ControlledTopicTests.swift").read_text()==new["F05ControlledTopicTests.swift"],"new suite copy")
            need((temp/star).read_text().count("CitationFaultControls(store: citationStore)")==1,"real inject")
            return result
        finally: os.chdir(old)
result=run(strict,positive=True)
for token in ["record.visit(ReadingWindow(count: 2, spread: false, anchor: 0))","record.annotate(1, ReadingAnnotation(text: \"F05旧笔记仅个人留存\"","record.notes[1]?.capturedRevision == nil","record.extracts?.contains(where: { $0.index == 1 }) != true","unvisited?.capturedRevision == source.revision && unvisited?.dwellRevision == nil","precondition(record.seen == [0])","record.page == 1 && record.bookmarks == [0]","UserDefaults.standard.set(1, forKey: source.key + \".paragraph\")","IsolatedF04Invalid"]:
    need(token in result,"seed condition "+token)
need(result.count("record.visit(")==1 and result.count("record.save(key: source.key, store: .standard)")==1,"only row0 visit and one save")
# Inspect real generated EPUB original bytes, not fixture text placeholders.
def data(name):
    m=re.findall(r"private static let "+name+r' = Data\(base64Encoded: "([^"]+)"\)!',result)
    need(len(m)==1,"fixture byte constant "+name)
    raw=base64.b64decode(m[0],validate=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and z.read("mimetype")==b"application/epub+zip","real archive")
        page=ET.fromstring(z.read("page.xhtml"))
        paragraphs=[p.text for p in page.iter("{http://www.w3.org/1999/xhtml}p")]
    return raw,paragraphs
left,l=data("left");alt_left,al=data("alternateLeft");right,rr=data("right");alt_right,ar=data("alternateRight")
need(l==["番茄又称西红柿。","苹果是一种水果。"] and rr==["西红柿又称番茄。","苹果是一家科技公司。"],"original exact rows")
need(al==[l[0],"苹果是一种蔬菜。"] and ar==[rr[0],"苹果是一家农业公司。"],"replacement exact rows")
need(len(left)==len(alt_left) and len(right)==len(alt_right) and left!=alt_left and right!=alt_right and left!=right,"same size distinct originals/replacements")
need(len({hashlib.sha256(x).digest() for x in [left,alt_left,right,alt_right]})==4,"four distinct digests")
negatives=(
    (stock[fixture_path],st,True),
    (strict.replace("opened.capture(0, key: source.key","opened.capture(99, key: source.key"),st,True),
    (strict.replace("__ORIGINAL__","__BAD__"),st,True),
    (strict.replace("            record.save(key: source.key, store: .standard)","            record.save(key: source.key, store: .standard)\n            record.save(key: source.key, store: .standard)"),st,True),
    (strict,st,False),
    (strict,st+'\n        .sheet(isPresented: $showCitations) {',True),
)
for source,view,has_test in negatives:
    run(source,view,has_test)
print(f"{len(stock)} exact public pins; 2 new source hashes; 1 actual isolated prepare + {len(negatives)} rejection cases; four real EPUB byte/row/digest checks")
print("Source fixture preparation only. No Swift/XCTest/native/real reader visit or dwell evidence.")
