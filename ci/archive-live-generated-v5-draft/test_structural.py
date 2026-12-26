import io,json,tempfile,unittest,uuid,sys
from pathlib import Path
import structural as s
REPO=Path(sys.argv.pop(1)).resolve()
class Offline(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.out=Path(self.tmp.name).resolve();self.u=str(uuid.uuid4()).upper();self.name='DuoArchive-'+str(uuid.uuid4())
  self.phone=dict(udid=self.u,name=self.name);self.counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
  self.summary=dict(result='Passed',totalTestCount=1,**self.counts,devicesAndConfigurations=[dict(**self.counts,device=dict(deviceId=self.u,deviceName=self.name,modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator'))])
  self.node=dict(nodeType='Test Case',nodeIdentifier=s.CASE.split('/',1)[1]+'()',result='Passed')
  self.tree=dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[self.node])])
 def test_actual_case_schema_synthetic(self):self.assertEqual(s.actual_tests(s.canonical(self.tree),self.summary,self.phone),self.node['nodeIdentifier'])
 def test_wrong_case_device_or_duplicate(self):
  self.node['nodeIdentifier']='Wrong/test()'
  with self.assertRaises(ValueError):s.actual_tests(s.canonical(self.tree),self.summary,self.phone)
  self.node['nodeIdentifier']=s.CASE.split('/',1)[1];self.tree['testNodes'][0]['children'].append(self.node)
  with self.assertRaises(ValueError):s.actual_tests(s.canonical(self.tree),self.summary,self.phone)
  self.tree['testNodes'][0]['children'].pop();self.summary['devicesAndConfigurations'][0]['device']['deviceId']=str(uuid.uuid4())
  with self.assertRaises(ValueError):s.actual_tests(s.canonical(self.tree),self.summary,self.phone)
 def test_unknown_tree_fails(self):
  self.tree['testNodes'][0]['nodeType']='unknown'
  with self.assertRaises(ValueError):s.actual_tests(s.canonical(self.tree),self.summary,self.phone)
 def test_fail_stream_roundtrip(self):
  (self.out/'lifecycle.json').write_bytes(b'{}');out=io.BytesIO();m=s.pack_stream(self.out,out,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertEqual(m['result'],'fail');self.assertIn('archive-state.json',m['missing']);out.seek(0)
  self.assertEqual(s.check_tar(out,'1','a'*40)['result'],'fail');out.seek(0)
  with self.assertRaises(ValueError):s.check_tar(out,'2','a'*40)
 def test_noncomplete_structural_rejected(self):
  (self.out/'lifecycle.json').write_bytes(b'{}');r=dict(version=s.VERSION,case=s.CASE,commit='a'*40,scope='structural-native-only',visualReview='pending')
  with self.assertRaises(ValueError):s.pack_stream(self.out,io.BytesIO(),'1','a'*40,report=r)
 def test_symlink_rejected(self):
  p=self.out/'lifecycle.json';p.symlink_to('/dev/null')
  with self.assertRaises(OSError):s.pack_stream(self.out,io.BytesIO(),'1','a'*40,report=None,reason='native-lifecycle-incomplete')
 def test_reviewed_support_pins(self):
  h,l,p,o=s.modules(REPO);self.assertEqual(h.CASE,s.CASE);self.assertEqual(o.STEM,'01-archive');self.assertEqual(p.FORMAT,'D10-ARCHIVE-STATE-1')
if __name__=='__main__':unittest.main()
