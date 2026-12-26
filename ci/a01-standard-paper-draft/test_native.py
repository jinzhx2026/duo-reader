"""Synthetic replay counterexamples and real isolated formal source preparation."""
import copy,json,os,re,subprocess as sp,sys,tempfile,unittest,zipfile
from pathlib import Path
import prepare as p
import replay as r
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
def fixture():
    rows=[];log=[]
    for i,stage in enumerate(r.STAGES):
        mode,orientation=stage.split('-');landscape=orientation=='landscape';t=100+i*10
        w,h=(874,402) if landscape else (402,874)
        safe=[0,59,21,59] if landscape else [62,0,34,0]
        window=[0,0,w,h];margin=[w/2-44,h-safe[2]-52,88,44];key='owned.'+'a'*64 if mode=='owned' else 'reader.sample.mist'
        def geometry(kind,frame,epoch):
            rows.append(dict(kind=kind,key=key,page=0,frame=frame,extent=[w,h],safe=safe,spread=False,stacked=False,epoch=epoch,pid=1001))
        geometry(mode+'-paper',window,t+.1)
        if mode=='flow':geometry('flow-ink',[safe[1]+25,safe[0]+30,w-safe[1]-safe[3]-50,h-safe[0]-safe[2]-130],t+.2)
        if mode=='owned':geometry('owned-viewport',[safe[1],safe[0],w-safe[1]-safe[3],h-safe[0]-safe[2]],t+.2)
        ink=[dict(id='ink-0-0',frame=[safe[1]+20,safe[0]+42,160,60]),dict(id='ink-0-1',frame=[safe[1]+20,safe[0]+110,160,50])] if mode=='fixed' else ([dict(id='owned-ink-0',frame=[safe[1]+16,safe[0]+30,170,80])] if mode=='owned' else [])
        snap=dict(stage=stage,epoch=t+4,window=window,margin=margin,ink=ink,toolsAbsent=True)
        log.extend([f'A01_BEGIN {stage} {t}','A01_SNAPSHOT '+json.dumps(snap),f'A01_END {stage} {t+5}'])
    return rows,log
def raw(rows):return b'\n'.join(json.dumps(x,sort_keys=True).encode() for x in rows)+b'\n'
class Tests(unittest.TestCase):
    def test_exact_six_standard_viewports_and_optical_pending(self):
        rows,log=fixture();out=r.evaluate(raw(rows),'\n'.join(log))
        self.assertEqual(list(out['stages']),list(r.STAGES));self.assertEqual(out['fullEdgeOpticalAcceptance'],'pending')
        self.assertFalse(out['systemFilesIngress']);self.assertFalse(out['physicalDisplayClaim'])
    def test_actual_geometry_negatives(self):
        rows,log=fixture()
        changes=[lambda x:x.pop(1),lambda x:x[1].update(epoch=100.2),
                 lambda x:x[0].update(frame=[0,0,400,874]),
                 lambda x:x[1].update(safe=[0,0,0,0]),
                 lambda x:x[0].update(spread=True),
                 lambda x:x[3].update(frame=[0,25,800,270]),
                 lambda x:x[3].update(frame=[100,250,600,120]),
                 lambda x:x[4].update(page=7),lambda x:x[-1].update(pid=2),
                 lambda x:x[-1].update(key='owned.'+'b'*64)]
        for change in changes:
            bad=copy.deepcopy(rows);change(bad)
            with self.subTest(change=change),self.assertRaises(ValueError):r.evaluate(raw(bad),'\n'.join(log))
        for bad in [log[:-1],log[:1]+[log[1].replace('"toolsAbsent": true','"toolsAbsent": 1')]+log[2:],
                    log[:1]+[log[1].replace('"frame": [20, 104, 160, 60]','"frame": [20, 0, 160, 60]')]+log[2:]]:
            with self.assertRaises(ValueError):r.evaluate(raw(rows),'\n'.join(bad))
    def test_actual_source_prep_reverse_and_no_fixture_geometry(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True,timeout=60)
            p.git(root,'checkout','-q','--detach',REF);out=p.prepare(root,REF,p.CASE)
            self.assertEqual(out['paths'],p.POST)
            observer=(root/'DuoReader/A01GeometryAudit.swift').read_text()
            self.assertIn('if active && ProcessInfo.processInfo.arguments.contains("-a01StandardPaperAudit")',observer)
            self.assertIn('proxy.frame(in: .global)',observer)
            self.assertNotIn('UserDefaults',observer)
            test=(root/'DuoReaderUITests/A01StandardPaperUITests.swift').read_text()
            for prohibited in ('-reader"','-folioLab','"-spread"','-a03GeometryFixture','-resetFlow','UserDefaults','XCUIHinge'):
                self.assertNotIn(prohibited,test)
            self.assertIn('try tap("import-fixture")',test)
            self.assertEqual(test.count('try capture('),6)
            p.git(root,'apply','--reverse','--check',p.PATCH);p.git(root,'apply','--reverse',p.PATCH)
            for path in set(p.POST)-set(p.COPIES):self.assertEqual(p.sha((root/path).read_bytes()),p.PINS[path])
            for path in p.COPIES:(root/path).unlink()
            self.assertEqual(p.git(root,'status','--porcelain','--untracked-files=all'),b'')
            for case,ref in ((p.CASE+'Extra',REF),(p.CASE,REF[:8])):
                with self.assertRaises(ValueError):p.prepare(root,ref,case)
            (root/'DuoReader/ReaderScreen.swift').write_bytes(b'drift')
            with self.assertRaises(ValueError):p.prepare(root,REF,p.CASE)
    def test_existing_real_fixture_producer(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'DuoReader').mkdir()
            env=dict(os.environ);env.pop('PASSAGE_EPUB',None)
            sp.run([sys.executable,'-B',str(REPO/'ci/import_fixture.py'),'--replay-number','2908'],cwd=root,env=env,check=True,timeout=30)
            with zipfile.ZipFile(root/'DuoReader/ImportProof.epub') as z:
                self.assertIn('远方的钟声',z.read('OPS/book.opf').decode())
                self.assertIn('<itemref idref="a"/><itemref idref="b"/>',z.read('OPS/book.opf').decode())
                self.assertIn('第2908号信箱旁边',z.read('OPS/a.xhtml').decode())
                self.assertIn('<em>树叶</em>落在小路上',z.read('OPS/a.xhtml').decode())
            self.assertIn('2908',(root/'DuoReader/ImportProof.txt').read_text())
if __name__=='__main__':unittest.main()
