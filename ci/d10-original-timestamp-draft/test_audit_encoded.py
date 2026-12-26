"""Synthetic encoded MP4 tables and ledger rows only. No real movie/decoder."""
import pathlib,struct,tempfile,unittest,sys
import audit_encoded as a
REPO=pathlib.Path(sys.argv.pop(1)).resolve()
def box(k,v):return struct.pack('>I4s',len(v)+8,k)+v
def full(k,v):return box(k,b'\0'*4+v)
def fixture(path,ticks):
 n=len(ticks);step=150;visual=bytearray(78);struct.pack_into('>HH',visual,24,1206,2622)
 stsd=full(b'stsd',struct.pack('>I',1)+box(b'hvc1',visual));stsz=full(b'stsz',struct.pack('>II',1,n))
 stts=full(b'stts',struct.pack('>III',1,n,step));ctts=full(b'ctts',struct.pack('>I',n)+b''.join(struct.pack('>Ii',1,t-i*step) for i,t in enumerate(ticks)))
 mdhd=full(b'mdhd',struct.pack('>IIII',0,0,600,n*step)+b'\0'*4);hdlr=full(b'hdlr',b'\0'*4+b'vide'+b'\0'*12)
 raw=box(b'mdat',b'x'*n)+box(b'moov',box(b'trak',box(b'mdia',mdhd+hdlr+box(b'minf',box(b'stbl',stsd+stsz+stts+ctts)))))
 path.write_bytes(raw);return raw
def rows(raw,best=None):
 return [dict(pts=p,best_effort_timestamp=(best or raw)[i],pkt_dts=i*150) for i,p in enumerate(raw)]
class Tests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.path=pathlib.Path(self.temp.name).resolve()/'synthetic.mp4'
 def test_b_frame_decode_order_not_raw_backwards(self):
  raw=fixture(self.path,[0,300,150,450]);r=a.audit(REPO,self.path,rows([0,150,300,450]),'1/600')
  self.assertEqual(r['encoded']['decodeOrderCompositionDeltas']['backwardAdjacent'],1)
  self.assertEqual(r['encoded']['composition']['repeatedInstances'],0)
  self.assertEqual(r['externalFrames']['rawFrameDeltas']['backwardAdjacent'],0)
  self.assertTrue(r['externalFrames']['rawToEncodedMultisetEqual'])
  self.assertEqual(self.path.read_bytes(),raw)
  self.assertEqual(r['nativeAVFoundation'],'not-evaluated')
 def test_raw_duplicates_distinct_from_inferred_backwards(self):
  # Synthetic analogue of equal raw timestamps + inferred backward step.
  raw=fixture(self.path,[0,300,150,300,450,450,600]);r=a.audit(REPO,self.path,rows([0,150,300,300,450,450,600],[0,150,300,100,450,449,600]),'1/600')
  e=r['encoded']['composition'];f=r['externalFrames']
  self.assertEqual(e['repeatedInstances'],2)
  self.assertEqual([v['tick'] for v in e['firstRepeatedTicks']],[300,450])
  self.assertEqual(f['rawFrameDeltas']['equalAdjacent'],2);self.assertEqual(f['rawFrameDeltas']['backwardAdjacent'],0)
  self.assertEqual(f['inferredBestEffortDeltas']['backwardAdjacent'],2)
  self.assertEqual(f['inferredDiffersFromRaw'],2);self.assertTrue(f['rawToEncodedMultisetEqual'])
  with self.assertRaisesRegex(RuntimeError,'duplicate original encoded'):a.load_table(REPO).verify(self.path,[0,.25,.5,.75,1], [1206,2622],hevc=True)
  self.assertEqual(self.path.read_bytes(),raw)
 def test_decoder_omission_and_real_backward_distinct(self):
  fixture(self.path,[0,300,150,450]);r=a.audit(REPO,self.path,rows([0,300,150]),'1/600')['externalFrames']
  self.assertFalse(r['exactEncodedCount']);self.assertEqual(r['missingEncodedInstances'],1);self.assertEqual(r['rawFrameDeltas']['backwardAdjacent'],1)
 def test_no_substitute_missing_and_nonintegral_clock(self):
  fixture(self.path,[0,150,300])
  f=rows([0,150,300]);del f[1]['pts']
  r=a.audit(REPO,self.path,f,'1/600')['externalFrames'];self.assertEqual(r['rawFramePTS']['missing'],1);self.assertIsNone(r['rawToEncodedMultisetEqual'])
  r=a.audit(REPO,self.path,rows([0,1,2]),'1/1000')['externalFrames'];self.assertGreater(r['nonIntegralMediaTicks'],0);self.assertIsNone(r['rawToEncodedMultisetEqual'])
 def test_encoded_only_and_wrong_source_path(self):
  fixture(self.path,[0,150,150]);r=a.audit(REPO,self.path)
  self.assertNotIn('externalFrames',r);self.assertEqual(r['encoded']['composition']['repeatedInstances'],1)
  alias=self.path.parent/'alias';alias.symlink_to(self.path)
  with self.assertRaises(ValueError):a.audit(REPO,alias)
if __name__=='__main__':unittest.main(verbosity=2)
