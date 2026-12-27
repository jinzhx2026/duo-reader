"""Synthetic UI marker replay and exact isolated 36+one-test source preparation."""
import copy,importlib.util,json,os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import prepare as p
import replay as r
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
BASE='50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33'
def fixture():
    out=[]
    for i,(kind,item) in enumerate(r.SEQUENCE):
        t=100+i*10
        if kind=='D01_CARDS':
            order=r.STAGES[item];fallback=item.startswith('fallback-');width=61 if fallback else 70
            payload=dict(stage=item,epoch=t,window=[0,0,402,874],management=[10,700,44,44],floorButton=[62,700,64 if fallback else 80,44],fallback=fallback,cards=[])
            x=payload['floorButton'][0]+payload['floorButton'][2]+6
            for n in order:
                payload['cards'].append(dict(sample=n,id=f'volume-{n}',rect=[x,700,width,44]));x+=width+6
        elif kind=='D01_FLOOR':payload=dict(epoch=t,floor=item[0],ascend=item[1])
        else:
            payload=dict(epoch=t,sample=item)
            if kind=='D01_READ':payload['page']=1
        out.append((kind,payload))
    return out
def log(rows):return '\n'.join(k+' '+json.dumps(v) for k,v in rows)+'\n'
class Tests(unittest.TestCase):
    def test_exact_actual_sequence_and_limits(self):
        out=r.evaluate(log(fixture()))
        self.assertEqual(out['realSampleOpens'],[0,1,0]);self.assertEqual(out['explicitUnpin'],[0,1])
        self.assertEqual(out['stages']['fallback-ground']['order'],[0,1,2,3]);self.assertEqual(out['stages']['two-after-river']['order'],[1,0])
        self.assertFalse(out['fiveDistinctOpens']);self.assertFalse(out['coldReload']);self.assertEqual(out['visualReview'],'pending')
    def test_wrong_card_count_bounds_repeat_and_unpin(self):
        rows=fixture()
        mutations=[lambda a:a[0][1]['cards'].pop(),lambda a:a[0][1]['cards'][-1]['rect'].__setitem__(0,390),lambda a:a[0][1]['cards'][1]['rect'].__setitem__(0,125),
                   lambda a:a[0][1]['floorButton'].__setitem__(2,80),lambda a:a[0][1].update(fallback=1),lambda a:a[4][1].update(sample=2),lambda a:a[7][1]['cards'].append(dict(sample=1,id='volume-1',rect=[230,700,70,44])),
                   lambda a:a[11][1]['cards'].reverse(),lambda a:a[15][1].update(sample=1),lambda a:a.pop(17)]
        for change in mutations:
            bad=copy.deepcopy(rows);change(bad)
            with self.assertRaises(ValueError):r.evaluate(log(bad))
    def test_actual_source_only_37_and_prior_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True)
            git=lambda *a:sp.check_output(['git','-C',str(root),*a],timeout=120)
            git('checkout','-q','--detach',BASE)
            d=root/p.DIR;d.mkdir()
            for n in HERE.iterdir():
                if n.is_file():shutil.copy(n,d/n.name)
            git('add',p.DIR);git('-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','Synthetic exact D01 UI fixture')
            ref=git('rev-parse','HEAD').decode().strip();cmd=[sys.executable,'-I','-B',str(d/'prepare.py')]
            for mode in ('check','prepare','verify'):sp.run([*cmd,mode,'--ref',ref],cwd=root,check=True,timeout=180)
            saved=Path.cwd();os.chdir(root)
            try:
                old,follow,g,finalmap=p.load(root,ref);self.assertEqual(len(finalmap),37)
                self.assertEqual(p.mapsha({n:h for n,h in finalmap.items() if n!=p.UI}),p.MAP36)
                self.assertEqual(p.sha((root/p.UI).read_bytes()),finalmap[p.UI])
                test=(root/p.UI).read_text();self.assertIn('row.swipeLeft()',test);self.assertIn('try tap("移出最近")',test)
                self.assertNotIn('launchEnvironment',test);self.assertNotIn('UserDefaults',test)
                self.assertNotIn('"-orderReload"',test);self.assertIn('"-emptyRecents"',test)
                self.assertEqual(test.count('try readAndReturn('),3)
                altered=root/'DuoReader/LibraryView.swift';prior=altered.read_bytes();altered.write_bytes(prior+b"\n")
                with self.assertRaises(RuntimeError):old.verify_prepared(root,ref,follow,g)
                altered.write_bytes(prior)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),37)
            finally:os.chdir(saved)
if __name__=='__main__':unittest.main()
