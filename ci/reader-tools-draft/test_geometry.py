"""Source-bound arithmetic tests, not Swift compilation/UI simulation."""
from pathlib import Path
import os, subprocess, unittest
REPO=Path(__file__).resolve().parent
BASE='1cede001'
PATCH=REPO/'reader-tools.patch'
def region(w, leading, trailing, rtl=False, fold=None):
    left=min(w,max(0,trailing if rtl else leading))
    right=max(left,w-max(0,leading if rtl else trailing))
    if fold is None: return left,right
    lo,hi=fold
    left_end=max(left,min(right,lo))
    right_start=min(right,max(left,hi))
    preferred_right=w-hi>=lo
    lw,rw=left_end-left,right-right_start
    if (rw>=58 or rw>=lw) if preferred_right else (lw<58 and rw>lw):
        return right_start,right
    return left,left_end
def tool_width(width,count):
    capacity=max(1,int((max(44,width-24)+3)/47))
    rows=max(1,(count+capacity-1)//capacity)
    cols=max(1,(count+rows-1)//rows)
    return cols*47-3+14
class GeometryTests(unittest.TestCase):
    def test_phone_old_red_new_green(self):
        old=tool_width(400-130,8)
        self.assertGreater(200+old/2,270)
        a,b=region(400,0,130)
        new=tool_width(b-a,8)
        self.assertLessEqual((a+b+new)/2,b)
        self.assertEqual(region(400,0,130,True),(130,400))
    def test_fold_and_switch(self):
        self.assertEqual(region(700,0,100,fold=(342,358)),(358,600))
        self.assertEqual(region(700,0,100,True,fold=(342,358)),(358,700))
        self.assertEqual(region(700,0,300,fold=(342,358)),(0,342))
        self.assertEqual(region(700,0,0,fold=(342,358)),(358,700))
        self.assertEqual(region(700,0,0,fold=(400,420)),(0,400))
    def test_exhaustive_usable_horizontal_ranges(self):
        for w in (320,375,400,600,700,900):
            for leading in (0,20,80,130):
                for trailing in (0,20,80,130):
                    for rtl in (False,True):
                        for fold in (None,(w*.49,w*.51),(w*.60,w*.62)):
                            a,b=region(w,leading,trailing,rtl,fold)
                            sl,sr=(trailing,leading) if rtl else (leading,trailing)
                            self.assertLessEqual(sl,a); self.assertLessEqual(b,w-sr)
                            if fold and b>a: self.assertTrue(b<=fold[0] or a>=fold[1])
                            if b-a>=58:
                                for n in range(1,9):
                                    self.assertLessEqual(tool_width(b-a,n),b-a)
    def test_source_bindings(self):
        p=PATCH.read_text()
        for frag in ('rightToLeft ? trailing : leading','rightToLeft ? leading : trailing',
                     'width: CGFloat { max(0, maxX - minX) }',
                     'offset: CGFloat { (minX + maxX - containerWidth) / 2 }',
                     'rightWidth >= 58','leftWidth < 58',
                     'min(88, max(44, availableWidth))'):
            self.assertIn(frag,p)
        self.assertEqual(p.count('+                    PaperTools(width: region.width)'),1) # ReaderScreen
        self.assertEqual(p.count('PaperTools(width: region.width)'),2)
        self.assertEqual(p.count('.offset(x: region.offset)'),2)
        follow=(REPO/'d10-ordered-import-followup.patch').read_text()
        self.assertEqual(follow.count('PaperTools(width: region.width)'),1)
        self.assertEqual(follow.count('.offset(x: region.offset)'),2)
    def test_original_tool_constants(self):
        repo=Path(os.environ.get('DUO_READER_REPO',Path.cwd()))
        s=subprocess.check_output(['git','-C',str(repo),'show',BASE+':DuoReader/PaperTools.swift'],text=True)
        for frag in ('width - 24','(limit + 3) / 47','cols * 47 - 3','.padding(7)', '.frame(width: 44, height: 46)'):
            self.assertIn(frag,s)
if __name__=='__main__': unittest.main()
