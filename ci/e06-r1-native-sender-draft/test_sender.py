import copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import sender as s
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.m=s.modules(REPO,REF)
 def test_frozen_scope(self):
  pre,c,scope,life,h,g,tree,clock,setup,clean=self.m
  manifest=pre.reconstruct(REPO,REF)[2];self.assertEqual(manifest['fullMap'],'f26ae696d6dfbab8d8879e54ea63a5d3d4d89e3e84cea5c3f9d556b303928b04')
  self.assertEqual([s.sha(s.adapter(REPO,life,h,stem).decoder_source(REPO)) for stem in s.STEMS.values()],['0d2435c8524019804471505746e3b4a51488f58cf9c47bc2b6a1fa8145afc09e','264356b6b074c63426d263463559e1eb6a1675f1b973b32429b0fbe00bcbbc09'])
 def test_raw_transport(self):
  x={'a':b'abc','b':[b'xyz',2]};v=s.pack(x);self.assertEqual(s.unpack(v),x);v['a']['sha256']='0'*64
  with self.assertRaises(ValueError):s.unpack(v)
 def test_marks_and_invocation(self):
  stages=self.m[1].STAGES;rows=[];marks=[]
  for i,n in enumerate(stages):
   t=100+i*10;rows.append(dict(stage=n,request=json.dumps(dict(epoch=t)).encode(),ackEpoch=t+1));marks.append(f'E06_R1 ack-{n} {t+2}')
  marks+=['E06_R1 donor-saved 104','E06_R1 reader-select 107','E06_R1 baseline-first 119','E06_R1 baseline-tall-clipped 124','E06_R1 baseline-last 126','E06_R1 baseline-returned 128','E06_R1 baseline-disappeared 129','E06_R1 probe-first 169','E06_R1 probe-tall-clipped 174','E06_R1 probe-last 176','E06_R1 probe-returned 178','E06_R1 probe-disappeared 179']
  raw='\n'.join(marks).encode();self.assertEqual(s.marks(raw,rows)['baseline']['first'],104)
  for fragment in (b'donor-saved 104',b'probe-disappeared 179',b'ack-probe-stop 192'):
   with self.subTest(fragment=fragment),self.assertRaises((ValueError,KeyError)):s.marks(raw.replace(fragment,b'unexpected 999'),rows)
  u='12345678-1234-1234-1234-123456789ABC';case='-[DuoReaderUITests.E06R1NativeLayoutTests testFilesPassiveLayoutComparison]'
  log=f"xcodebuild test-without-building -xctestrun /tmp/DuoReader_iphonesimulator27.3-arm64.xctestrun -destination 'platform=iOS Simulator,id={u}' -parallel-testing-enabled NO -resultBundlePath /tmp/Phone.xcresult -only-testing:{s.CASE}\nTest Case '{case}' started\nTest Case '{case}' passed\n".encode()
  s.invocation(log,u)
  for bad in (log.replace(b' passed',b' failed'),log.replace(b' -parallel-testing-enabled NO',b' -parallel-testing-enabled YES'),log.replace(b' -only-testing:',b' -skip-testing:')):
   with self.assertRaises(ValueError):s.invocation(bad,u)
if __name__=='__main__':unittest.main()
