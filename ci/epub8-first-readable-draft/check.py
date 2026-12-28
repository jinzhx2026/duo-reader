"""EPUB8 exact dormant test and record-guard derivation, no native."""
import argparse,ast,hashlib,json,math,os,plistlib,re,subprocess as sp,types,sys
from pathlib import Path
ACT='fd3c616589461518b28cf115e0ec7ab3d19ffb6b';TREE='0f75d00146a70c508f27a1996dcf14bdbca3e1a5'
GEOM='f4a994603ebe5f3a40278d05133993b6526f1daf';GEOM_TREE='a93dcff1e87aeb7da1cacf0d039790c8dc5f8a80'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
PINS={'ci/epub-d09/EPUBRootTests.swift':'08974b677712118207f285e2422f404f49163a6e60657a7f94d8cfc3346ce3ed','ci/epub-d09/epub_d09.py':'ca12651d0c0934c5a1f2e2f677968c140d72cfc31134e41212ea06212e7de62a','ci/epub-d09/build_fixture.py':'dcdae80bf1058bdafcefed1f9888f700b6af956276eea5d04ec2cf30d9c39567','ci/epub-return-preflight-draft/preflight.py':'15668e9ac1dabdac5454c1d64cbb0e67aefc8de3383a4bf0d1598955bb548662','ci/epub-resume/position.patch':'63864743ce853e0ef4be88b8a41ef6b3e9998dbd519952cd49f1354a2a7c58c2','ci/d09/d09.py':'af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22','ci/epub8-geometry-draft/test_geometry.py':'fb20057d322f109d8565cb40b54b314272ce4e1c9561db1a827a7e744ea078fe'}
CASE='DuoReaderUITests/EPUBRootTests/testExportEPUBFirstReadable8AndReopen';STEM='01-epub8-return'
TARGET=7;POST='e5264ec14e28dc2dce446226bc5dd0d8175a37844255fae3ebccb1266a3779b2';RECORD_POST='beca133409925a7f20a0cc45e7b7fd8bcf9c9a119d18b73b7f250ba03913010d';SCHEMA='EPUB8-FIRST-READABLE-STATE-1'
STAGES=('enter','epub-ink-0','epub8-first-readable-before','epub8-record-before','epub-tools','epub8-at-close','epub-close','epub-return-stage-ready','epub-reopen-inventory','epub-reopen','epub8-first-readable-reopened')
DIGEST='c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def exact(repo,n):
 p=repo/n;b=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(b)==PINS[n] and b==git(repo,'show',ACT+':'+n)==git(repo,'show','HEAD:'+n),'exact pinned input '+n);return b
def load(repo,n):
 m=types.ModuleType('epub8_exact_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(exact(repo,n),m.__file__,'exec'),m.__dict__);return m
def once(s,a,b):
 need(s.count(a)==1,'exact transform anchor '+a[:70]);return s.replace(a,b,1)
def verify(repo):
 repo=Path(repo).resolve()
 for r,t in ((ACT,TREE),(GEOM,GEOM_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact frozen source');git(repo,'merge-base','--is-ancestor',r,'HEAD')
 for name in PINS:exact(repo,name)
 for name in ('DuoReader','DuoReaderUITests','Config','Share','project.yml'):
  need(git(repo,'rev-parse','HEAD:'+name)==git(repo,'rev-parse',BASE+':'+name),'unchanged formal product')
 need(not git(repo,'ls-tree','HEAD','--','DuoReaderUITests/EPUBRootTests.swift'),'no formal test collision')
 return repo
FIRST=r'''        // AX geometry surrogate only; missing lazy AX rows do not prove
        // absence of earlier rendered ink. Independently review the original.
        func firstReadable8() -> Bool {
            func valid(_ r: CGRect) -> Bool {
                !r.isNull && !r.isInfinite && r.size.width > 0 && r.size.height > 0
                && [r.minX, r.minY, r.maxX, r.maxY].allSatisfy { $0.isFinite }
            }
            func positive(_ a: CGRect, _ b: CGRect) -> Bool {
                let r = a.intersection(b)
                return valid(r)
            }
            guard reader.state == .runningForeground, scroll.exists,
                  reader.scrollViews.count == 1 else { return false }
            let readerFrame = reader.frame, scrollFrame = scroll.frame
            guard valid(readerFrame), valid(scrollFrame) else { return false }
            let view = readerFrame.intersection(scrollFrame)
            guard valid(view) else { return false }
            let target = reader.staticTexts.matching(identifier: "owned-ink-7")
            let ink = target.firstMatch
            guard target.count == 1, ink.exists, ink.isHittable, ink.label == expected(7) else { return false }
            let inkFrame = ink.frame
            guard valid(inkFrame) else { return false }
            let clipped = view.intersection(inkFrame)
            guard valid(clipped), clipped.height >= min(20, inkFrame.height) else { return false }
            for i in 0..<7 {
                let q = reader.staticTexts.matching(identifier: "owned-ink-\(i)")
                guard q.count <= 1 else { return false }
                let earlier = q.firstMatch
                if earlier.exists {
                    let f = earlier.frame
                    guard valid(f), !positive(view, f) else { return false }
                }
            }
            return reader.frame == readerFrame && scroll.frame == scrollFrame && ink.frame == inkFrame
                && target.count == 1 && ink.label == expected(7)
        }
'''
def transform(repo,check=True):
 repo=verify(repo);p=load(repo,'ci/epub-return-preflight-draft/preflight.py');s=p.transform_test(exact(repo,'ci/epub-d09/EPUBRootTests.swift')).decode()
 s=once(s,'testExportEPUBSpineAndReopen','testExportEPUBFirstReadable8AndReopen')
 s=once(s,'let ink = app.staticTexts["owned-ink-15"]','let ink = app.staticTexts["owned-ink-7"]')
 for line in ('        try signal("01-export", "start")\n','        try signal("01-export", "end")\n','        try signal("02-import", "start")\n'):s=once(s,line,'')
 a=s.index('        paragraph(0, mayScroll: false)');z=s.index('        tap(reader.buttons["owned-tools"]',a)
 old=s[a:z]
 # Reuse precisely the existing bounded gesture and coordinates. Target8
 # may overshoot on a real phone; fail rather than add corrective gestures.
 s=s[:a]+FIRST+'''        paragraph(0, mayScroll: false)
        for _ in 0..<24 {
            if firstReadable8() { break }
            scroll.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.75))
                .press(forDuration: 0.1, thenDragTo: scroll.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.44)))
        }
        ready(reader.staticTexts["owned-ink-7"], "epub8-target")
        XCTAssertTrue(firstReadable8(), "First-readable #8 geometry before close")
        XCTAssertFalse(reader.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", "SKIP-NAV-D09")).firstMatch.exists)
        XCTAssertFalse(reader.staticTexts["owned-ink-16"].exists)
        mark("epub8-first-readable-before")
        RunLoop.current.run(until: Date().addingTimeInterval(3))
        try signal("01-epub8-return", "start")
        XCTAssertTrue(firstReadable8(), "Exact first-readable #8 at recording start")
        mark("epub8-record-before")
'''+s[z:]
 s=once(s,'        tap(reader.buttons["owned-close"], "epub-close")','        XCTAssertTrue(firstReadable8(), "Same exact first-readable #8 immediately before close")\n        mark("epub8-at-close")\n        tap(reader.buttons["owned-close"], "epub-close")')
 a=s.index('        // No scrolling after reopen:');z=s.index('        RunLoop.current.run(until: Date().addingTimeInterval(3))',a)
 s=s[:a]+'''        // No scrolling after reopen: same exact target and geometry.
        ready(reader.staticTexts["owned-ink-7"], "epub8-reopened-target")
        XCTAssertTrue(firstReadable8(), "Same exact first-readable #8 after no-scroll reopen")
        mark("epub8-first-readable-reopened")
'''+s[z:]
 s=once(s,'        try signal("02-import", "end")','        try signal("01-epub8-return", "end")')
 # Remove unused old scrolling path from paragraph helper; keep initial
 # exact portrait row zero validation with original ready/label/visible.
 a=s.index('        func paragraph(_ i: Int, mayScroll: Bool) {');z=s.index('            ready(ink,',a)
 s=s[:a]+r'''        func paragraph(_ i: Int, mayScroll: Bool) {
            let ink = reader.staticTexts["owned-ink-\(i)"]
            XCTAssertFalse(mayScroll)
'''+s[z:]
 raw=s.encode();need(raw.count(b'.press(forDuration: 0.1, thenDragTo:')==1 and raw.count(b'try signal("01-epub8-return"')==2,'exact gesture/arm scope')
 if check:need(sha(raw)==POST,'exact target8 UI postimage')
 return raw
def record_source(repo,check=True):
 repo=verify(repo);raw=exact(repo,'ci/epub-d09/epub_d09.py').decode();nodes=[x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name in ('library','resume_evidence')]
 need([x.name for x in nodes]==['library','resume_evidence'],'exact old record extraction')
 s='\n\n'.join(ast.get_source_segment(raw,x) for x in nodes)+'\n'
 s=once(s,'8 <= anchor < 16','anchor == 7');s=once(s,'8 <= a[0] < 16','a[0] == 7')
 b=s.encode()
 if check:need(sha(b)==RECORD_POST,'exact target8 record source')
 return b
def record_module(repo):
 repo=verify(repo);d=load(repo,'ci/d09/d09.py');f=load(repo,'ci/epub-d09/build_fixture.py')
 data=f.build();need(len(data)==5481 and sha(data)==DIGEST,'unchanged actual EPUB fixture')
 m=types.ModuleType('epub8_exact_record');m.__dict__.update(Path=Path,plistlib=plistlib,d09=d,DIGEST=DIGEST,TITLE=f.TITLE,AUTHOR=f.AUTHOR,require=d.require)
 exec(compile(record_source(repo),'exact_target8_record','exec'),m.__dict__);return m,data
def record_receipt(repo,data):
 m,raw=record_module(repo);flags=m.library(Path(data),raw);flags['observed_restored_anchor']=m.resume_evidence(Path(data))
 need(set(flags)=={'callback','byte_match','catalog','persisted_reading','observed_restored_anchor'} and all(x is True for x in flags.values()),'exact imported original and independent observed/persisted index7 required')
 return dict(schema=SCHEMA,targetIndex=7,recordFlags=flags,actualUIAcceptance=False,visual='not-evaluated')
def stage_receipt(log,record):
 need(type(log) is str and len(log.encode())<=8<<20 and type(record) is dict and record.get('schema')==SCHEMA and record.get('targetIndex')==7 and record.get('actualUIAcceptance') is False,'exact target8 structural scope')
 need(set(record)=={'schema','targetIndex','recordFlags','actualUIAcceptance','visual'} and record['visual']=='not-evaluated' and type(record['targetIndex']) is int and type(record['recordFlags']) is dict and set(record['recordFlags'])=={'callback','byte_match','catalog','persisted_reading','observed_restored_anchor'} and all(x is True for x in record['recordFlags'].values()),'exact target8 record evidence facts')
 found=[]
 for l in log.splitlines():
  m=re.fullmatch(r'D09 ([a-z0-9-]+) ([0-9.]+)',l)
  if m:
   n,t=m.groups()
   need(n not in ('epub-ink-15','epub-spine-order','epub-target-before','epub-nonzero-reopened'),'old target16 markers not admitted')
   if n in STAGES:
    t=float(t);need(math.isfinite(t) and t>0,'finite monotonic observed epoch');found.append((n,t))
 need(tuple(n for n,t in found)==STAGES and [t for n,t in found]==sorted({t for n,t in found}),'exact new actual stage order')
 return dict(**record,stages=list(STAGES),targetBefore=found[3][1],targetAfter=found[-1][1],classification='epub8-state-component-only-original-native-receipt-required')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();raw=transform(a.repo)
 if a.out:
  out=a.out.resolve();need(not out.is_relative_to(a.repo.resolve()),'isolated source output')
  with out.open('xb') as f:f.write(raw)
 print('EPUB8 SOURCE ONLY OK',sha(raw),sha(record_source(a.repo)))
