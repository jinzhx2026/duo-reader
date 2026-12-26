from pathlib import Path
import os,subprocess as sp,tempfile,unittest,hashlib
HERE=Path(__file__).resolve().parent
A03=Path(os.environ.get('A03_PATCH',str(HERE.parent/'reader-tools-draft'/'reader-tools.patch')))
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
REPO=Path(os.environ.get('DUO_READER_REPO',str(HERE.parents[1])))
PRE={'ReaderLayout':'89f92080cac6396585e3c9f4292d9e94c3c3342e2574e10f4a270f15bf7ae3d0','ReaderScreen':'0620e8cd4a846b35698be05507f941b84c80530253ba5ff27aac8395fc2a08ef','LeafReveal':'69be931aa4436df4c59a3a31d5a7fa7e375c0253d4f09f5185bda9acd58e9df8'}
POST={'ReaderLayout':'833e5c771e77a8924e14a6cca8bf157911d4cbecee4c0fb9b0212a460acafc06','ReaderScreen':'c2862ccf2417c1011a910e001abb9a146b69184cbca50119c70524da2ebf8832','LeafReveal':'948860d9f7c396f939a62922d15288ca45f869d22b05f796177e919996be7993'}
def sha(b):return hashlib.sha256(b).hexdigest()
def row_width(width,n=7):
    cap=max(1,int((max(44,width-24)+3)/47));rows=max(1,(n+cap-1)//cap);cols=max(1,(n+rows-1)//rows);return cols*47-3+14
def toolbar(w,leading,trailing,fold,second,rtl,new):
    lo,hi=fold;spine=(lo+hi)/2;page=w-spine if second else spine;gap=(hi-lo)/2+12
    logical_trailing=(second != rtl) if new else second
    physical_right=logical_trailing != rtl
    origin=w-page if physical_right else 0
    a=gap if logical_trailing else leading;b=trailing if logical_trailing else gap
    left=b if rtl else a;right=page-(a if rtl else b)
    width=row_width(right-left);center=origin+(left+right)/2
    return origin,origin+page,center-width/2,center+width/2
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
        archive=sp.check_output(['git','-C',str(REPO),'archive',FORMAL]);sp.run(['tar','-x','-C',str(cls.root)],input=archive,check=True)
        for p in (A03,HERE/'rtl-comparison.patch'):
            sp.run(['git','apply','--check','--whitespace=error',str(p)],cwd=cls.root,check=True)
            sp.run(['git','apply','--whitespace=error',str(p)],cwd=cls.root,check=True)
            values={k:sha((cls.root/'DuoReader'/f'{k}.swift').read_bytes()) for k in PRE}
            assert values==(PRE if p==A03 else POST),values
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_asymmetric_RTL_old_cross_new_both_safe(self):
        old=toolbar(700,0,0,(400,420),False,True,False);new=toolbar(700,0,0,(400,420),False,True,True)
        self.assertEqual(old[:2],(290,700));self.assertLess(old[2],400);self.assertGreater(old[3],420)
        self.assertEqual(new[:2],(0,410));self.assertLessEqual(new[3],400)
        second=toolbar(700,0,0,(400,420),True,True,True);self.assertEqual(second[:2],(410,700));self.assertGreaterEqual(second[2],420)
    def test_LTR_unchanged_and_RTL_fits_actual_physical_pane(self):
        for w in (700,900,1200):
            for center in (w*.4,w*.5,w*.6):
                fold=(center-10,center+10)
                for l,t in ((0,0),(20,45),(80,130)):
                    for second in (False,True):
                        self.assertEqual(toolbar(w,l,t,fold,second,False,False),toolbar(w,l,t,fold,second,False,True))
                        _,_,a,b=toolbar(w,l,t,fold,second,True,True)
                        self.assertGreaterEqual(a,t);self.assertLessEqual(b,w-l)
                        self.assertTrue(a>=fold[1] if second else b<=fold[0])
    def test_source_contract_layout_only(self):
        s=(HERE/'rtl-comparison.patch').read_text()
        self.assertEqual(s.count('diff --git '),3);self.assertIn('second != rightToLeft',s)
        self.assertIn('chrome(layout: pages, insets: toolPadding',s)
        self.assertIn('direction == .rightToLeft',s);self.assertIn('readingTrailing ? .topTrailing : .topLeading',s)
        self.assertIn('companionOnTrailing ? .bottomTrailing : .bottomLeading',s)
        # No page count, ReaderLayout leafSize implementation, ink/pagination,
        # turn gestures or animation changes in added/removed lines.
        changed='\n'.join(line for line in s.splitlines() if line.startswith(('+','-')) and not line.startswith(('+++','---')))
        for x in ('SpreadReader(', 'leadingInset:', 'trailingInset:', 'record.page =', 'turnGesture', 'PageLanding', 'func leafSize(', 'rotation3DEffect', 'let pivot:', 'let shift:'):
            self.assertNotIn(x,changed)
if __name__=='__main__':unittest.main()
