from pathlib import Path
import os
from hashlib import sha256
from math import isfinite
import unittest

PIN='08974b677712118207f285e2422f404f49163a6e60657a7f94d8cfc3346ce3ed'
def edges(r):
    x,y,w,h=r
    out=(x,y,x+w,y+h)
    if not all(map(isfinite,(*r,*out))) or w<=0 or h<=0: raise ValueError
    return out
def overlap(a,b):
    return max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])
def positive(r): return r[2]>r[0] and r[3]>r[1]
def guard(reader,scroll,target,earlier,label_ok=True):
    try:
        view=overlap(edges(reader),edges(scroll))
        if not positive(view) or not label_ok or len(earlier)!=7: return False
        ink=overlap(view,edges(target))
        if not positive(ink) or ink[3]-ink[1]<min(20,target[3]): return False
        return not any(positive(overlap(view,edges(frame))) for frame in earlier if frame is not None)
    except ValueError:
        return False

class Regression(unittest.TestCase):
    def test_frozen_old_source(self):
        self.assertEqual(sha256(Path(os.environ["EPUB_XCTEST_SOURCE"]).read_bytes()).hexdigest(),PIN)
    def test_geometry(self):
        view=(0,10,100,80)
        clip=(0,0,100,100)
        target=(10,10,50,40)
        cases=[
          ('clean',clip,view,target,None,True),
          ('non-hittable earlier clipped 1pt',clip,view,target,(10,4,40,7),False),
          ('earlier touches top only',clip,view,target,(10,4,40,6),True),
          ('earlier touches left only',clip,view,target,(-20,20,20,9),True),
          ('earlier NaN',clip,view,target,(float('nan'),4,40,6),False),
          ('earlier zero frame',clip,view,target,(0,0,0,0),False),
          ('bad target',clip,view,(10,float('nan'),50,40),None,False),
          ('empty scroll',clip,(0,0,0,0),target,None,False),
          ('touching views',clip,(0,100,100,100),target,None,False),
          ('ink outside reader', (0,50,100,50),view,target,None,False),
          ('empty intersection width',clip,view,(100,10,50,40),None,False),
          ('target clipped below threshold',clip,view,(15,0,50,23),None,False)]
        for key,reader,scroll,ink,prior,want in cases:
            with self.subTest(key=key): self.assertEqual(guard(reader,scroll,ink,[None]*6+[prior]),want)
        self.assertFalse(guard(clip,view,target,[None]*7,False))
        self.assertFalse(guard(clip,view,target,[None]*6))
if __name__=='__main__': unittest.main()
