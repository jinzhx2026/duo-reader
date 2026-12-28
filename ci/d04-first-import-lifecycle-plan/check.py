"""Offline exact D04 first Files build/lifecycle input witness. No native commands."""
import hashlib,json,os,stat,subprocess as sp,sys,types
from pathlib import Path
FREEZE="d51b0064d44056dc98a90e4d655994ff9d6861ac"
TREE="a45c20dab7a85b6f2db6f26fe871bcccb8fe3085"
FORMAL="1cede001a6f0767e31b81f4980e47b206ff31c60"
ROOTS=("DuoReader","DuoReaderUITests","Config","Share","project.yml")
POST_MAP="ed562b493a6b163adf1488f4a3634179ccb848c07691b5e40a8dc53907ac8308"
HOST="ci/d04-first-import-host-draft/source.py"
PINS={
 HOST:"1f1f7e4ee7c37d3e6735e43f088f90613a07be84c0a2fb4b5f0325883b2c7841",
 "ci/d04-first-import-host-draft/host.py":"2445beb2a9e7d83760003136a901caf7f5539d478ed6b9fc32be01e8fc854b72",
 "ci/archive-live-generated-v5-draft/generated.py":"4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802",
 "ci/archive-live-host-draft/original.py":"3671d6125f601c0ec24692c52eb394c399d7bfe3d9f860626ef273fca291cec6",
 "ci/exact-uuid-cleanup-v2-draft/cleanup.py":"1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f",
 "ci/knowledge-two-files-lifecycle-draft/prepare_build.py":"4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7",
 "ci/d04-consumer-live-draft/lifecycle.py":"22aa475636d3105b5eea821caccf1f9050eae5d6bc12374ac4529640f5905794",
 "ci/d04-consumer-live-draft/receipt.py":"b9188acf7333f089ab590485bd20b1b7f2827aadb28f9760c97265d7f3569497",
}
CASES={
 "missing":"DuoReaderUITests/D04FirstImportFilesTests/testFirstImportAbsentTXT",
 "healthy":"DuoReaderUITests/D04FirstImportFilesTests/testExactOrphanTXT",
 "corrupt":"DuoReaderUITests/D04FirstImportFilesTests/testCorruptOrphanTXT",
}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def git(repo,*args):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=120)
def exact(repo,name):
    p=repo/name
    need(p.resolve()==p and stat.S_ISREG(p.lstat().st_mode) and p.stat().st_nlink==1,"safe exact support")
    b=p.read_bytes()
    need(sha(b)==PINS[name] and b==git(repo,"show",FREEZE+":"+name)==git(repo,"show","HEAD:"+name),"support drift "+name)
    return b
def targets(rows):
    return {
      "DuoReader":sorted(n for n in rows if n.endswith(".swift") and (n.startswith("DuoReader/") or n=="Config/Inbox.swift")),
      "BookShare":sorted(n for n in rows if n.endswith(".swift") and (n.startswith("Share/") or n=="Config/Inbox.swift")),
      "DuoReaderUITests":sorted(n for n in rows if n.endswith(".swift") and n.startswith("DuoReaderUITests/")),
      "OrbitCourier":sorted(n for n in rows if n.endswith(".swift") and n.startswith("Donor/")),
      }
def bind_case(kind): 
    need(type(kind) is str and kind in CASES,"one explicit case only");return CASES[kind]
def source(repo,kind):
    case=bind_case(kind)
    repo=Path(repo).resolve()
    need(git(repo,"rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"official source freeze")
    git(repo,"merge-base","--is-ancestor",FREEZE,"HEAD")
    need(not git(repo,"diff","--name-only",FORMAL,"HEAD","--",*ROOTS),"formal scope drift")
    need(not git(repo,"status","--porcelain","--",*ROOTS),"dirty formal scope")
    for p in PINS:exact(repo,p)
    raw=exact(repo,HOST);m=types.ModuleType("d04_lifecycle_source");m.__file__=str(repo/HOST)
    exec(compile(raw,m.__file__,"exec"),m.__dict__)
    changed,donor=m.render(repo)
    _,_,c=m.support(repo)
    need(c.CASES==CASES,"actual frozen case mapping")
    rows={}
    for line in git(repo,"ls-tree","-r","-z",FORMAL,"--",*ROOTS).split(b"\0"):
        if not line:continue
        desc,n=line.split(b"\t",1);n=n.decode("utf8")
        mode,typ,oid=desc.split()
        need(mode==b"100644" and typ==b"blob" and n not in rows,"exact regular formal input")
        rows[n]=git(repo,"cat-file","blob",oid.decode())
    rows.update(changed);rows.update(donor)
    manifest={n:sha(b) for n,b in rows.items()}
    need(len(rows)==134 and sum(map(len,rows.values()))==40384319 and sha(canon(manifest))==POST_MAP,"exact complete build map")
    t=targets(rows)
    need({n:len(v) for n,v in t.items()}=={"DuoReader":82,"BookShare":2,"DuoReaderUITests":17,"OrbitCourier":1},"exact target source inventory")
    need(len(changed)==37 and sum(n.startswith("DuoReader/") for n in changed)==35 and sum(n.startswith("DuoReaderUITests/") for n in changed)==2,"exact diagnostic delta")
    return dict(scope="offline-source-plan-only",case=case,kind=kind,sourceFiles=len(rows),sourceBytes=sum(map(len,rows.values())),sourceMapSHA256=POST_MAP,
        targets={n:dict(count=len(v),pathsSHA256=sha(canon(v))) for n,v in t.items()},
        nativeAccepted=False,fullBudgetProven=False,receiptCreated=False)
