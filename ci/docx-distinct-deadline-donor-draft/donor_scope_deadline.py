"""Inert source pairing; no simulator, donor bytes output, capture, receiver or workflow."""
import base64,hashlib,json,pathlib,re,subprocess,sys,tempfile
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
REVIEW="567025b18136ff5730b9a07699cd80debc23f2ea"
FIXTURE="fdcfce22651d033c37e81aeffdec38ae648eaefe"
DIGEST="19298706a99364aadbf2e10d048d9b1e1f50d433162f6dd41b38b04c7b06d486"
DRIVER="6b89c94aed211881a137b4e6437a680e1a2dedc544ea40029da169188df7be13"
CLIPS=(("01-export","start"),("01-export","end"),("02-import","start"),("02-import","end"))
NAME="HarborAnchorSentence"
def need(ok):
    if not ok: raise ValueError("distinct DOCX donor scope mismatch")
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args):return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),*args],stderr=subprocess.DEVNULL,timeout=15)
def pinned(repo,ref,path,digest,match_head=True):
    raw=git(repo,"show",ref+":"+path)
    need(sha(raw)==digest)
    if match_head:need(raw==git(repo,"show","HEAD:"+path))
    return raw
def swap(raw,old,new):
    need(raw.count(old)==1)
    out=raw.replace(old,new,1)
    need(out.count(new)==1 and out.replace(new,old,1)==raw)
    return out
def donor(courier,project):
    result=swap(courier,b'private let filename = "Harbor.docx"',b'private let filename = "HarborAnchorSentence.docx"')
    result=swap(result,b'url(forResource: "Harbor", withExtension: "docx")',b'url(forResource: "HarborAnchorSentence", withExtension: "docx")')
    conf=swap(project,b'      - path: Harbor.docx\n',b'      - path: HarborAnchorSentence.docx\n')
    need(result.count(b'asCopy: true')==courier.count(b'asCopy: true')==2)
    need(conf.count(b'buildPhase: resources')==1)
    return result,conf
def make(repo,driver):
    need(git(repo,"rev-parse",REVIEW+"^{tree}").strip()==b"900906d0b55d7de098e50b4adaa20640f5a9dc05")
    git(repo,"merge-base","--is-ancestor",REVIEW,"HEAD")
    pinned(repo,REVIEW,"ci/docx-distinct-native-review-draft/derive.py","b4fffe639a158b3a4275538c5351382ad0af388c09baa0106aadf3610e5c5977")
    raw_c=pinned(repo,BASE,"ci/docx-d09/Courier.swift","da424a065745043921df528354d2a5308dc5a66d4177c802491fe54937c6f035",False)
    raw_p=pinned(repo,BASE,"ci/docx-d09/project.yml","d01e561cf9f1375f44f77480dd39fc522701aa7a12ea5216452a4938e635bbe1",False)
    short=git(repo,"show",BASE+":ci/docx-sdk273/Harbor.b64")
    short=base64.b64decode(b"".join(short.splitlines()),validate=True)
    need(sha(short)=="8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2")
    fixture=pinned(repo,FIXTURE,"ci/docx-unique-sentence-review-draft/fixture_review.py","4491ec35c90418242bc5dda74363df3b3e324ec2b127b91d67765b04bbdc8d8d")
    ctx={"__name__":"fixture_scope"};exec(compile(fixture,"fixture_scope.py","exec"),ctx)
    data=ctx["build"](short);need(len(data)==837195 and sha(data)==DIGEST)
    c,p=donor(raw_c,raw_p)
    text=driver.decode()
    need(sha(driver)==DRIVER and text.count(".appendingPathComponent(\"docx-distinct-sentence-\"")==1)
    need(tuple(re.findall(r'try signal\("([^"]+)", "([^"]+)"\)',text))==CLIPS)
    need(text.count('pick(reader, "reader", returned: owned)')==1)
    selectors=[]
    for label,ordinal in (("A",3),("B",6)):
        method="testDistinctSentence"+label
        need(text.count("func "+method+"()")==1)
        selectors.append(dict(select="DuoReaderUITests/DOCXDistinctSentenceRestoreTests/"+method,row=10,ordinal=ordinal,scope="DOCX-DISTINCT-SENTENCE-"+label+"-DEADLINE-2"))
    m=dict(schema="DOCX-DISTINCT-DEADLINE-DONOR-SOURCE-1",resource=NAME+".docx",bytes=len(data),sha256=DIGEST,driverSHA256=DRIVER,donorSwiftSHA256=sha(c),projectSHA256=sha(p),signalPrefix="docx-distinct-sentence-",signals=CLIPS,oneSelectorPerFreshLease=True,cases=selectors,nativeAccepted=False,opticalReview="pending",receiver="not-bound")
    return m,c,p
if __name__=="__main__":
    repo=pathlib.Path(sys.argv[1]).resolve()
    test=pathlib.Path(sys.argv[2]).read_bytes()
    m,c,p=make(repo,test)
    for bad in (test.replace(b'02-import',b'03-import',1),test.replace(b'testDistinctSentenceA',b'testDistinctSentenceZ',1)):
        try:make(repo,bad)
        except ValueError:pass
        else:raise AssertionError("altered driver passed")
    old_c=git(repo,"show",BASE+":ci/docx-d09/Courier.swift")
    old_p=git(repo,"show",BASE+":ci/docx-d09/project.yml")
    try:donor(old_c.replace(b'asCopy: true',b'asCopy: false',1),old_p)
    except ValueError:pass
    else:raise AssertionError("picker behavior drift accepted")
    out=pathlib.Path(sys.argv[3]);need(not out.exists() and repo not in out.resolve().parents)
    out.mkdir()
    for name,raw in (("Courier.swift.in",c),("project.yml.in",p),("case-scope.json",(json.dumps(m,indent=2)+"\n").encode())):
        with (out/name).open("xb") as f:f.write(raw)
    print("DONOR SCOPE POSITIVE AND 3 NEGATIVES; NO RECORDING/RECEIVER")
