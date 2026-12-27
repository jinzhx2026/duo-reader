"""Source pin, synthetic receiver chronology and raw state negatives only."""
import copy,json,plistlib,sys,unittest
from pathlib import Path
import host as h
import lifecycle as l
ROOT=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
C,P,G=h.modules(ROOT,REF)
U='12345678-9ABC-4DEF-8012-3456789ABCDE';D='ABCDEF12-9ABC-4DEF-8012-3456789ABCDE'
def fixture():
 rows=[];requests={};ack=[];times={}
 for i,n in enumerate(h.REQUESTS):
  t=10+10*i;raw=h.canonical(dict(phase=n,epoch=t));times[n]=t
  requests[n]=dict(request=C.blob(raw),ack=h.sha(raw),requestEpoch=t,requestMtime=t,ackEpoch=t+5);ack.append(f'A03_NORMAL_ACK {n} {t+6}')
  if n in h.PHASES:
   flow=n.startswith('flow-');raw=json.dumps(dict(page=1,visited=[0,1],bookmarks=[],continuous=True if flow else None,flowPoints=22 if i>=3 else None,flowPosition=None),sort_keys=True).encode()
   rows.append(dict(phase=n,device=U,container=D,key=C.KEY,requestEpoch=t,firstReadStart=t+1,firstReadEnd=t+2,secondReadStart=t+3,secondReadEnd=t+4,ackEpoch=t+5,first=C.blob(raw),second=C.blob(raw)))
 marks=['A03_NORMAL_UI '+n+' '+str(t) for n,t in zip(h.MARKS,[17,18,27,47,67])]
 names=['controls','目录','jump-2','controls','controls','controls','目录','flow-start','flow-restore','flow-focus','flow-restore','flow-original']
 taps=['A03_NORMAL_TAP '+n+' '+str(t) for n,t in zip(names,[18.1,18.2,18.3,26.1,28,36.1,36.2,36.3,38,46.1,48,56.1])]
 return dict(version='A03-NORMAL-CHECKPOINT-1',case=h.CASE,device=U,session='a03-normal-'+D,container=D,since=9,requests=requests,rows=rows),'\n'.join(ack+marks+taps).encode()
class Tests(unittest.TestCase):
 def test_lifecycle_source_pins_and_native_invocation(self):
  mods=l.modules(ROOT,REF);self.assertEqual(mods[-1].STEM,"01-normal-launch");decoder=mods[-1].decoder_source(ROOT);self.assertIn(b'\"01-normal-launch\"',decoder);self.assertIn(b"kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange",decoder)
  case="-[DuoReaderUITests.A03NormalLaunchUITests testNormalFixedContinuousAnchorRoundTrip]"
  raw=(f"xcodebuild test-without-building -xctestrun /tmp/DuoReader_iphonesimulator27.3-arm64.xctestrun -destination platform=iOS\\ Simulator,id={U} -parallel-testing-enabled NO -resultBundlePath /tmp/Phone.xcresult -only-testing:{h.CASE}\nTest Case '{case}' started.\nTest Case '{case}' passed.\n").encode()
  l.invocation(raw,U)
  for bad in (raw.replace(U.encode(),D.encode()),raw.replace(b"passed.",b"failed."),raw.replace(b"NO",b"YES"),raw+raw):
   with self.assertRaises(ValueError):l.invocation(bad,U)
 def test_raw_record_isolated(self):
  raw=b'{"page":1}';self.assertEqual(h.read_record(plistlib.dumps({C.KEY:raw,'other':b'private'}),C.KEY),raw)
  for body in ({C.KEY:'string'},{'wrong-key':raw},{C.KEY:b''}):
   with self.assertRaises(ValueError):h.read_record(plistlib.dumps(body),C.KEY)
  duplicate=b'<?xml version="1.0"?><plist version="1.0"><dict><key>reader.sample.mist</key><data>YQ==</data><key>reader.sample.mist</key><data>Yg==</data></dict></plist>'
  with self.assertRaises(ValueError):h.read_record(duplicate,C.KEY)
 def test_replay_actual_protocol_shape(self):
  x,log=fixture()
  self.assertEqual(h.replay(C,x,log,U,15,70,74)['fixedPage'],2)
  for fail in ('device','request','bad-ack','container','checkpoint','timestamp','ui','taps','missing','stop'):
   y=copy.deepcopy(x);l=log;stop=74
   if fail=='device':y['device']=D
   elif fail=='request':y['requests']['fixed-before']['request']=C.blob(b'{"phase":"wrong","epoch":20}')
   elif fail=='bad-ack':y['requests']['flow-before']['ack']='a'*64
   elif fail=='container':y['rows'][0]['container']=U
   elif fail=='checkpoint':y['rows'][2]['second']=C.blob(b'bad')
   elif fail=='timestamp':y['rows'][1]['secondReadEnd']=99
   elif fail=='ui':l=l.replace(b'normal-final 67',b'normal-final 69').replace(b'fixed-open 27',b'fixed-open 35')
   elif fail=='taps':l=l.replace(b'flow-focus ',b'wrong ')
   elif fail=='missing':del y['requests']['record-end']
   else:stop=76
   with self.subTest(fail=fail),self.assertRaises(ValueError):h.replay(C,y,l,U,15,70,stop)
if __name__=='__main__':unittest.main()
