import copy, math, os, sys, unittest
from pathlib import Path
import run as r
if len(sys.argv)>1 and not sys.argv[1].startswith('-'):
    os.chdir(sys.argv.pop(1));r.ROOT=Path.cwd()
class Tests(unittest.TestCase):
    def test_exact_source_only(self):r.check()
    def row(self,phase):
        o=phase=='opened';f=math.pi if phase=='closed-after' else 0
        return dict(phase=phase,requestEpoch=11,fromRadians=f,toRadians=math.pi if o else 0,
                    pre=[dict(epoch=t,radians=math.pi if o else 0,width=669 if o else 466,height=951 if o else 678) for t in (12,13)])
    def test_three_pose_markers_strict(self):
        for phase in r.PHASES:
            row=self.row(phase);self.assertEqual(r.request(row,phase,10),[12,13])
            self.assertEqual(r.ended(dict(phase=phase,post=row['pre']),phase,11),[12,13])
            for k,v in [('epoch',11),('width',0),('radians',.4)]:
                bad=copy.deepcopy(row);bad['pre'][0][k]=v
                if k=='epoch':bad['pre'][1][k]=v
                with self.assertRaises(RuntimeError):r.request(bad,phase,10)
            with self.assertRaises(RuntimeError):r.ended(dict(phase=phase,post=row['pre']),phase,14)
    def test_mapping_depends_on_actual_phase(self):
        rec=r.module('rec_pose_test','ci/record_shelf76.py')
        outer='(1) LCD:\n Screen ID: 1\n Pixel Size: {1398, 2034}\n'
        inner='(3) LCD-1:\n Screen ID: 3\n Pixel Size: {2007, 2853}\n'
        self.assertEqual(r.maps(outer,'closed-before',rec),{'LCD':'1'})
        self.assertEqual(r.maps(inner,'opened',rec),{'LCD-1':'3'})
        self.assertEqual(r.maps(outer+inner,'closed-after',rec),{'LCD':'1','LCD-1':'3'})
        for data,phase in [(outer,'opened'),(inner,'closed-after'),(outer+outer,'closed-before'),
                           (outer+inner.replace('3','1'),'opened'),(inner.replace('2007','2006'),'opened')]:
            with self.assertRaises(RuntimeError):r.maps(data,phase,rec)
    def test_case_tree(self):
        case=dict(nodeType='Test Case',nodeIdentifier=r.CASE.split('/',1)[1]+'()',result='Passed')
        tree={'testNodes':[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[case])]}
        r.exact_case(tree)
        for k,v in [('nodeIdentifier','wrong'),('result','Failed')]:
            bad=copy.deepcopy(tree);bad['testNodes'][0]['children'][0][k]=v
            with self.assertRaises(RuntimeError):r.exact_case(bad)
        bad=copy.deepcopy(tree);bad['testNodes'][0]['children'].append(case)
        with self.assertRaises(RuntimeError):r.exact_case(bad)
if __name__=='__main__':unittest.main()
