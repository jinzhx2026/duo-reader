"""Exact source-bound D01 single-original UI diagnostic preparation."""
import hashlib,importlib.util,io,json,os,subprocess as sp,tarfile,sys
from pathlib import Path
DIR='ci/d01-recent-ui-draft'
FREEZE='4684cd2a7122c6645ff08d50972e7b9168a79f4e';TREE='c04b3af57a4716087ab9f4cc39eca9bba4aea5cd'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
CASE='DuoReaderUITests/D01RecentFallbackUITests/testPhoneFallbackFourAndActualTwoRecentNoFill'
TEST='DuoReaderUITests/D01RecentFallbackUITests.swift'
SCOPE=('DuoReader','DuoReaderUITests','Share','Config','project.yml')
PINS={'prepare.py':'201a3fedc32cb37eac2002b03be85c1adee7e02251d2a6298af0e0e59231138c','replay.py':'8a4b97636a7b2589acb1e1d2a6870627404d29a11e78afb21674419dcd551dc9','D01RecentFallbackUITests.swift':'810db27318fa81f986b0b8ad97c29281c93c0ead16e269f871958f10e5cb6f9a'}
CHECKPOINT='''    private var folder: URL!
    private func checkpoint(_ stage: String) throws {
        let nonce = UUID().uuidString
        let req = folder.appendingPathComponent(stage + ".request")
        let ack = folder.appendingPathComponent(stage + ".ack")
        XCTAssertFalse(FileManager.default.fileExists(atPath: req.path))
        XCTAssertFalse(FileManager.default.fileExists(atPath: ack.path))
        let epoch = Date().timeIntervalSince1970
        try JSONSerialization.data(withJSONObject: ["name": stage, "nonce": nonce,
                                  "time": String(epoch), "mode": stage],
                                  options: .sortedKeys).write(to: req, options: .atomic)
        let end = ProcessInfo.processInfo.systemUptime + 75
        while !FileManager.default.fileExists(atPath: ack.path) && ProcessInfo.processInfo.systemUptime < end {
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        guard FileManager.default.fileExists(atPath: ack.path) else { throw NSError(domain: "D01NativeHostRequired", code: 1) }
        XCTAssertEqual(try String(contentsOf: ack, encoding: .utf8), nonce)
    }
'''
def need(x,msg):
 if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,n,d):
 p=repo/n;b=p.read_bytes()
 need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(b)==d and git(repo,'show',ref+':'+n)==b,'exact tracked input '+n)
 return b
def once(s,a,b):
 need(s.count(a)==1,'exact diagnostic anchor');return s.replace(a,b,1)
def derive(raw):
 need(sha(raw)==PINS[Path(TEST).name],'exact base UI')
 s=raw.decode()
 s=once(s,'    func testPhoneFallbackFourAndActualTwoRecentNoFill() throws {',CHECKPOINT+'    func testPhoneFallbackFourAndActualTwoRecentNoFill() throws {')
 s=once(s,'        XCUIDevice.shared.orientation = .portrait','''        XCUIDevice.shared.orientation = .portrait
        folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("d01-history-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)''')
 s=once(s,'shot.lifetime = .keepAlways;add(shot)','shot.lifetime = .keepAlways;add(shot)\n        try checkpoint(stage)')
 return s.encode()
def render(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact source freeze');git(repo,'merge-base','--is-ancestor',FREEZE,ref)
 for n,d in PINS.items():exact(repo,ref,DIR+'/'+n,d)
 need(git(repo,'ls-tree','-r',ref,'--',DIR)==git(repo,'ls-tree','-r',FREEZE,'--',DIR),'exact source UI folder')
 spec=importlib.util.spec_from_file_location('d01_base_ui',repo/DIR/'prepare.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
 oldcwd=Path.cwd()
 try:
  os.chdir(repo);old,follow,g,m=p.load(repo,ref);initial,final=follow.reconstruct(repo,ref)
 finally:os.chdir(oldcwd)
 need(len(m)==37 and sha(canonical(m))=='e621a2d58d6377762414302ece7cffa82ffb3be00c072993bfbb5362d96f4af6' and {n:sha(b) for n,b in final.items()}==m,'exact same36 plus base test')
 need(not git(repo,'status','--porcelain','--',*SCOPE),'dirty formal source');git(repo,'diff','--quiet',FORMAL,ref,'--',*SCOPE)
 formal={n:git(repo,'rev-parse',ref+':'+n).decode().strip() for n in SCOPE};rows={}
 with tarfile.open(fileobj=io.BytesIO(git(repo,'archive','--format=tar',ref,*SCOPE)),mode='r:') as t:
  for e in t:
   n=Path(e.name);need(not n.is_absolute() and '..' not in n.parts and n.parts[0] in SCOPE,'source archive traversal')
   if e.isdir():continue
   need(e.isfile() and e.name not in rows,'source archive regular member');rows[e.name]=t.extractfile(e).read()
 for n,d in initial.items():need((sha(rows[n]) if n in rows else None)==d,'exact old preimage '+n)
 rows.update(final);rows[TEST]=derive(final[TEST]);m={**m,TEST:sha(rows[TEST])}
 need(len([n for n in m if n.startswith('DuoReader/')])==35 and len([n for n in m if n.startswith('DuoReaderUITests/')])==2,'strict 35+2 compiler map')
 return rows,dict(sourceCommit=ref,formal=formal,case=CASE,sourceSHA256={p:sha(b) for p,b in sorted(rows.items())},changed=m,baseMapSHA256='e621a2d58d6377762414302ece7cffa82ffb3be00c072993bfbb5362d96f4af6',scope='ordinary-phone fallback and live two-sample history only')
def prepare(repo,out):
 repo,out=map(lambda p:Path(p).resolve(),(repo,out));need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint build')
 rows,m=render(repo);out.mkdir(mode=0o700)
 for n,b in rows.items():
  p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o644)
 return m
