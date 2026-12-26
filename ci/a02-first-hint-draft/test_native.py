"""Actual isolated source prep/reverse plus synthetic lifecycle replay negatives."""
import copy,json,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import prepare as p
import replay as r
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
def fixture():
    rows=[]
    def row(event,t,pid,introduced,hint):rows.append(dict(event=event,epoch=t,pid=pid,margin='controls',introduced=introduced,hint=hint))
    row('mount',101,1001,False,False);row('task-start',101.1,1001,False,False);row('hint-appeared',101.5,1001,False,True);row('first-completed',104.4,1001,True,False);row('hint-disappeared',104.6,1001,True,False)
    row('footer-reveal',111.1,1001,True,False);row('unmount',111.2,1001,True,False)
    row('mount',121,1001,True,False);row('task-start',121.1,1001,True,False);row('already-introduced',121.2,1001,True,False)
    row('footer-reveal',131.1,1001,True,False);row('unmount',131.2,1001,True,False)
    row('mount',141,1002,True,False);row('task-start',141.1,1002,True,False);row('already-introduced',141.2,1002,True,False)
    mark=[]
    for stage,a,b in zip(r.STAGES,(100,111,120,131,140),(110,112,130,132,150)):
        if stage=='cold-paper':mark.extend(('A02_COLD_TERMINATED 133','A02_COLD_RELAUNCHED 134'))
        mark.extend((f'A02_UI begin {stage} {a}',f'A02_UI end {stage} {b}'))
    return rows,'\n'.join(mark)+'\n'
def packed(rows):return b'\n'.join(json.dumps(x,sort_keys=True).encode() for x in rows)+b'\n'
class Tests(unittest.TestCase):
    def test_positive_lifecycle_explicit_optical_pending(self):
        rows,log=fixture();out=r.evaluate(packed(rows),log)
        self.assertTrue(out['firstShown']);self.assertTrue(out['warmSuppressed']);self.assertTrue(out['coldSuppressed'])
        self.assertEqual(out['firstPID'],out['warmPID']);self.assertNotEqual(out['firstPID'],out['coldPID']);self.assertEqual(out['actualOpticalAcceptance'],'pending')
    def test_recurrence_absence_without_witness_and_pid_negatives(self):
        rows,log=fixture()
        changes=[
            lambda e:e.pop(-1), # silence without actual skip witness
            lambda e:e.pop(-3), # missing actual cold mount
            lambda e:e[-1].update(pid=1001),
            lambda e:e[-1].update(introduced=False),
            lambda e:e[0].update(introduced=0),
            lambda e:e[1].update(hint=True),
            lambda e:e[2].update(epoch=101.2),
            lambda e:e[4].update(epoch=106.9),
            lambda e:e[3].update(introduced=False),
            lambda e:e[0].update(margin='owned-tools'),
            lambda e:e.append(dict(e[2],epoch=142,pid=1002)),
            lambda e:e.insert(7,dict(e[2],epoch=119)),
            lambda e:e[7].update(pid=1002)]
        for mutate in changes:
            bad=copy.deepcopy(rows);mutate(bad)
            with self.assertRaises(ValueError):r.evaluate(packed(bad),log)
        for bad in (log.replace('A02_COLD_TERMINATED 133\n',''),log.replace('A02_COLD_RELAUNCHED 134','A02_COLD_RELAUNCHED 150'),log+'A02_UI end first-paper 151\n'):
            with self.assertRaises(ValueError):r.evaluate(packed(rows),bad)
    def test_actual_exact_two_paths_and_reverse_observer(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True,timeout=60)
            p.git(root,'checkout','-q','--detach',REF);out=p.prepare(root,REF,p.CASE);self.assertEqual(out['paths'],p.POST)
            for n,h in p.POST.items():self.assertEqual(p.sha((root/n).read_bytes()),h)
            text=(root/p.PAPER).read_text()
            self.assertIn('.allowsHitTesting(false).accessibilityHidden(true)',text)
            self.assertIn('Task.sleep(for: .milliseconds(380))',text)
            self.assertIn('Task.sleep(for: .milliseconds(2900))',text)
            self.assertIn('LongPressGesture(minimumDuration: 0.42, maximumDistance: 5)',text)
            p.git(root,'apply','--reverse','--check',p.PATCH);p.git(root,'apply','--reverse',p.PATCH)
            self.assertEqual(p.sha((root/p.PAPER).read_bytes()),p.PINS[p.PAPER])
            (root/p.DEST).unlink()
            self.assertEqual(p.git(root,'status','--porcelain','--untracked-files=all'),b'')
            for case,ref in ((p.CASE+'Extra',REF),(p.CASE,REF[:8])):
                with self.assertRaises(ValueError):p.prepare(root,ref,case)
            (root/p.PAPER).write_bytes(b'drift')
            with self.assertRaises(ValueError):p.prepare(root,REF,p.CASE)
if __name__=='__main__':unittest.main()
