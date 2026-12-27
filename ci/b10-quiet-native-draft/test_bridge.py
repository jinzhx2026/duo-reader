"""Synthetic model and negative cases, no native invocation."""
import json,plistlib,unittest
from bridge import Bridge,ORDER,tags
def case(mut=None):
    base=Bridge(1)
    def led(items):return '\n'.join(f'7\t{e}\t{e}\t{t}' for e,t in items).encode()
    opening=[(2,'reading')];normal=list(zip(range(12,21),tags(False)));quiet=list(zip(range(42,51),tags(True)))
    pre=[opening,opening+normal,opening+normal,opening+normal,opening+normal+quiet,opening+normal+quiet]
    req=[10,22,30,40,52,60]
    for i,((arm,stage),request) in enumerate(zip(ORDER,req)):
        p=plistlib.dumps({'desk.quiet':i>=2,'reader.sample.mist':json.dumps({'page':1,'visited':[0,1]}).encode()});l=led(pre[i])
        if mut and i==mut[0]:l,p=mut[1](l,p)
        base.accept(arm,stage,request,request+.1,request+.2,l,p)
    log='B10_QUIET 关闭 8\nB10_ARM normal start 10\nB10_TAP_CLOSE normal 11\nB10_ARM normal returned 22\nB10_QUIET 开启 25\nB10_ARM normal reopened 30\nB10_ARM quiet start 40\nB10_TAP_CLOSE quiet 41\nB10_ARM quiet returned 52\nB10_ARM quiet reopened 60'
    return base.finish(log)
class Tests(unittest.TestCase):
    def test_model(self):
        self.assertTrue(case()['phonePolicyObserved']);self.assertFalse(case()['opticalEvidence'])
    def test_negative(self):
        rows=[(1,lambda l,p:(l.replace(b'os=false',b'os=true'),p)),(4,lambda l,p:(l.replace(b'uiKit=false',b'uiKit=true'),p)),(4,lambda l,p:(l.replace(b'b10-cover-static',b'b10-cover-motion'),p)),(1,lambda l,p:(l.replace(b'\tcovered',b'\twrong'),p)),(4,lambda l,p:(l.replace(b'\treturned',b'\twrong'),p)),(2,lambda l,p:(l.replace(b'7\t',b'8\t'),p)),(2,lambda l,p:(l,plistlib.dumps({'desk.quiet':True,'reader.sample.mist':b'{"page":0,"visited":[0,1]}'}))),(3,lambda l,p:(l,plistlib.dumps({'desk.quiet':False,'reader.sample.mist':b'{"page":1,"visited":[0,1]}'}))),(3,lambda l,p:(l,plistlib.dumps({'desk.quiet':True,'reader.sample.mist':b'{"page":1,"visited":[0,1],"continuous":0}'})))]
        for i,fn in rows:
            with self.subTest(i=i),self.assertRaises(ValueError):case((i,fn))
if __name__=='__main__':unittest.main()
