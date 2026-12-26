import base64,copy,io,json,os,pathlib,subprocess,tarfile,tempfile,types,unittest,uuid
from unittest.mock import patch
import structural as s
HERE=pathlib.Path(__file__).resolve().parent
REPO=pathlib.Path(os.environ.get('D10_REPO',HERE.parent/'d10-review-repo'))
COMMIT='b3ad938dc1978f110277209fa1833790e3e6681b'
def load_source(name):
    p=REPO/name
    raw=subprocess.check_output(['git','-C',str(REPO),'show',COMMIT+':'+name])
    m=types.ModuleType('d10_review_'+p.stem);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
old=load_source('ci/archive-live-structural-draft/structural.py')
h=load_source('ci/archive-live-host-draft/host.py')
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.out=pathlib.Path(self.temp.name).resolve()
        self.phone=dict(udid=str(uuid.uuid4()).upper(),name='DuoArchive-'+str(uuid.uuid4()))
        self.device=dict(deviceId=self.phone['udid'],deviceName=self.phone['name'],modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator')
        self.config=dict(configurationId='1',configurationName='Test Scheme Action')
        counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
        self.summary=dict(result='Passed',totalTestCount=1,**counts,devicesAndConfigurations=[dict(**counts,device=self.device,testPlanConfiguration=self.config)],testFailures=[])
        self.case=dict(nodeType='Test Case',nodeIdentifier=s.CASE.split('/',1)[1]+'()',result='Passed')
        self.bundle=dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[self.case])
        self.tree=dict(testNodes=[dict(nodeType='Test Plan',name='DuoReader',children=[self.bundle])],devices=[self.device],testPlanConfigurations=[self.config])
    def prove_old_rejected_new(self,tree=None,summary=None):
        tree=tree if tree is not None else self.tree;summary=summary if summary is not None else self.summary
        self.assertEqual(old.actual_tests(old.canonical(tree),summary,self.phone),self.case['nodeIdentifier'])
        with self.assertRaises(ValueError):s.actual_tests(s.canonical(tree),summary,self.phone)
    def test_exact_target_and_independent_fields(self):
        self.assertEqual(s.actual_tests(s.canonical(self.tree),self.summary,self.phone),self.case['nodeIdentifier'])
        tree=copy.deepcopy(self.tree);tree['testNodes'][0]['name']='DuoReaderUITests';tree['testNodes'][0]['children'][0]['name']='OtherUITests'
        self.prove_old_rejected_new(tree=tree)
        tree=copy.deepcopy(self.tree);tree['testNodes'][0]['children'][0]['nodeType']='Unit test bundle'
        self.prove_old_rejected_new(tree=tree)
        tree=copy.deepcopy(self.tree);tree['testNodes'][0]['children'][0]['nodeIdentifier']='WrongTarget'
        self.prove_old_rejected_new(tree=tree)
        tree=copy.deepcopy(self.tree);tree['devices'][0]['deviceId']=str(uuid.uuid4()).upper()
        self.prove_old_rejected_new(tree=tree)
        tree=copy.deepcopy(self.tree);tree['devices'][0]['osBuildNumber']='wrong'
        self.prove_old_rejected_new(tree=tree)
        tree=copy.deepcopy(self.tree);tree['testPlanConfigurations'][0]['configurationId']='2'
        self.prove_old_rejected_new(tree=tree)
        summary=copy.deepcopy(self.summary);summary['testFailures']=[{'testName':'unexpected'}]
        self.prove_old_rejected_new(summary=summary)
    def test_unknown_shapes_fail_closed(self):
        for field,bad in [('devices',[]),('devices',[self.device,self.device]),('testPlanConfigurations',{}),('testPlanConfigurations',[{}])]:
            tree=copy.deepcopy(self.tree);tree[field]=bad
            with self.assertRaises(ValueError):s.actual_tests(s.canonical(tree),self.summary,self.phone)
        tree=copy.deepcopy(self.tree);tree['testNodes'][0]['children'][0]['children'][0]['children']=[{'nodeType':'Repetition','result':'Passed'}]
        with self.assertRaises(ValueError):s.actual_tests(s.canonical(tree),self.summary,self.phone)
    def raw(self,p,raw):
        p.write_bytes(raw);p.chmod(0o600)
    def test_partial_raw_no_semantic_claim(self):
        root=self.out/'archive-state';root.mkdir(mode=0o700)
        self.raw(root/'session.json',b'{"real":"synthetic-test-only"}')
        folder=root/'01-imported';folder.mkdir(mode=0o700)
        self.raw(folder/'request.bin',b'actual test bytes');self.raw(folder/'prefs.bin',b'')
        raw=s.partial_state(h,self.out);data=json.loads(raw)
        self.assertEqual(data['version'],'D10-ARCHIVE-PARTIAL-1')
        self.assertEqual(data['scope'],'raw-diagnostic-only')
        self.assertEqual(base64.b64decode(data['entries']['01-imported/prefs.bin']['base64']),b'')
        self.assertNotIn('stateReplay',data);self.assertNotIn('checkpoints',data)
        self.raw(folder/'unexpected',b'bad')
        with self.assertRaises(ValueError):s.partial_state(h,self.out)
    def test_failure_only_allowlist_and_pass_exclusion(self):
        self.raw(self.out/'build.log',b'actual synthetic build diagnostic')
        self.raw(self.out/'archive-partial-state.json',b'{"scope":"raw-diagnostic-only"}')
        stream=io.BytesIO();m=s.pack_stream(self.out,stream,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
        self.assertEqual(m['result'],'fail');self.assertEqual(set(m['files']),{'build.log','archive-partial-state.json'})
        stream.seek(0);self.assertEqual(s.check_tar(stream,'1','a'*40)['semanticReplay'],'not-claimed')
        for n in s.ALLOW:
            if n!='structural.json':self.raw(self.out/n,b'synthetic test only')
        report=dict(version=s.VERSION,case=s.CASE,commit='a'*40,scope='structural-native-only',visualReview='pending')
        stream=io.BytesIO();m=s.pack_stream(self.out,stream,'1','a'*40,report=report)
        self.assertEqual(set(m['files']),set(s.ALLOW));self.assertNotIn('build.log',m['files']);self.assertNotIn('archive-partial-state.json',m['files'])
        stream.seek(0);self.assertEqual(s.check_tar(stream,'1','a'*40)['semanticReplay'],'required')
        # Even a structurally plausible rewritten pass manifest cannot carry
        # failure-only bytes. Test creates only synthetic tar in memory.
        stream.seek(0);members={}
        with tarfile.open(fileobj=stream,mode='r:') as tar:
            for e in tar:members[e.name]=tar.extractfile(e).read()
        merged=json.loads(members['manifest.json']);extra=b'diagnostic'
        members['build.log']=extra;merged['files']['build.log']={'bytes':len(extra),'sha256':s.sha(extra)}
        members['manifest.json']=s.canonical(merged);tampered=io.BytesIO()
        with tarfile.open(fileobj=tampered,mode='w') as tar:
            for n,b in members.items():
                item=tarfile.TarInfo(n);item.size=len(b);tar.addfile(item,io.BytesIO(b))
        tampered.seek(0)
        with self.assertRaises(ValueError):s.check_tar(tampered,'1','a'*40)
    def test_actual_failed_result_capture_mock(self):
        bundle=self.out/'Phone.xcresult';bundle.mkdir()
        root=self.out/'archive-state';root.mkdir(mode=0o700)
        self.raw(root/'session.json',b'raw synthetic session')
        with patch.object(s,'modules',return_value=(h,None,None,None)),patch.object(s.sp,'check_output',side_effect=[b'{"result":"Failed"}',b'{"testNodes":[]}']) as native:
            s.capture_failure(None,self.out)
        self.assertEqual(native.call_count,2)
        self.assertEqual((self.out/'native-summary.json').read_bytes(),b'{"result":"Failed"}')
        self.assertEqual((self.out/'native-tests.json').read_bytes(),b'{"testNodes":[]}')
        self.assertEqual(json.loads((self.out/'archive-partial-state.json').read_bytes())['scope'],'raw-diagnostic-only')
        self.assertEqual((self.out/'archive-partial-state.json').stat().st_mode&0o777,0o600)
        self.assertFalse((self.out/'structural.json').exists())
        self.assertFalse((self.out/'archive-state.json').exists())
    def test_failure_capture_never_fabricates_missing_output(self):
        with patch.object(s,'modules',return_value=(h,None,None,None)),patch.object(s.sp,'check_output') as native:
            s.capture_failure(None,self.out)
        native.assert_not_called();self.assertEqual(list(self.out.iterdir()),[])
if __name__=='__main__':unittest.main(verbosity=2)
