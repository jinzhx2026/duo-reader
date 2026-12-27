import copy, hashlib, json, math, os, sys, tempfile, unittest
from pathlib import Path
import diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve();RUN='52044899999';COMMIT='a'*40
UID='12345678-9ABC-4DEF-8012-3456789ABCDE'
def js(x):return json.dumps(x,sort_keys=True).encode()
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.r,cls.v,cls.rec=d.sources(REPO)
    def pack(self,report,rows):
        return {'checks.json':js(report),'run.log':b'native xcodebuild diagnostic line\n'+b'\n'.join(js(x) for x in rows)+b'\n','toolchain.txt':('\n'.join(self.r.SDK)+'\n').encode()}
    def fixture(self):
        r=self.r;rows=[]
        def cmd(label,argv,stdout=''):
            if type(stdout) is not str:stdout=js(stdout).decode()
            rows.append(dict(label=label,argv=argv,code=0,stdout=stdout,stderr=''))
        sim=r.SIM
        cmd('xcode',['xcodebuild','-version'],'Xcode 27.3\nBuild version 27C47\n')
        cmd('sdk',['xcrun','--sdk','iphonesimulator','--show-sdk-version'],'27.3\n')
        cmd('runtimes',sim+['list','runtimes','-j'],{'runtimes':[dict(identifier=r.RT,isAvailable=True,version='27.3',buildversion='24C64')]})
        cmd('types',sim+['list','devicetypes','-j'],{'devicetypes':[dict(identifier=r.KIND,name='iPhone Duo')]})
        cmd('before-create',sim+['list','devices','-j'],{'devices':{r.RT:[]}})
        cmd('create',sim+['create',r.NAME,r.KIND,r.RT],UID+'\n')
        cmd('boot',sim+['boot',UID]);cmd('bootstatus',sim+['bootstatus',UID,'-b'])
        cmd('after-boot',sim+['list','devices','-j'],{'devices':{r.RT:[dict(udid=UID,state='Booted',name=r.NAME,isAvailable=True,deviceTypeIdentifier=r.KIND,dataPath='/tmp/Devices/'+UID+'/data')]}})
        cmd('model',sim+['getenv',UID,'SIMULATOR_MODEL_IDENTIFIER'],'iPhone19,4')
        cmd('runtime-version',sim+['getenv',UID,'SIMULATOR_RUNTIME_VERSION'],'27.3')
        cmd('fresh-apps',sim+['listapps',UID],'{}')
        cmd('xcodegen',['xcodegen','generate'])
        cmd('build',['xcodebuild','build-for-testing','-quiet','-scheme','DuoReader','-project','DuoReader.xcodeproj','-derivedDataPath','build','-destination','platform=iOS Simulator,id='+UID,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=','DUO_HINGE_FLAG=HAS_XCUI_HINGE'])
        plan='/tmp/repo/build/Build/Products/DuoReader-1.xctestrun';bundle='/tmp/repo/Pose.xcresult'
        rows.append(dict(exactInvocation=['xcodebuild','test-without-building','-quiet','-xctestrun',plan,'-destination','platform=iOS Simulator,id='+UID,'-parallel-testing-enabled','NO','-resultBundlePath',bundle,'-only-testing:'+r.CASE]))
        poses=[]
        outer='(1) LCD:\n Screen ID: 1\n Pixel Size: {1398, 2034}\n';inner='(3) LCD-1:\n Screen ID: 3\n Pixel Size: {2007, 2853}\n'
        for i,phase in enumerate(r.PHASES):
            t=10+i*20;op=i==1;fr=math.pi if i==2 else 0;a=math.pi if op else 0
            raw=inner if op else outer
            ports={'LCD-1':'3'} if op else {'LCD':'1'}
            def marker(q):return dict(epoch=q,radians=a,width=951 if op else 466,height=669 if op else 678)
            p=dict(phase=phase,request=dict(phase=phase,requestEpoch=t,fromRadians=fr,toRadians=a,pre=[marker(t+1),marker(t+2)]),queryStart=t+3,queryEnd=t+4,raw=raw,ports=ports,ackEpoch=t+5,end=dict(phase=phase,post=[marker(t+6),marker(t+7)]))
            poses.append(p);cmd('pose-'+phase,sim+['io',UID,'enumerate'],raw);rows.append(dict(pose=copy.deepcopy(p)))
        cnt=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
        device=dict(deviceId=UID,deviceName=r.NAME,architecture='arm64',osBuildNumber='24C64',osVersion='27.3',platform='iOS Simulator',modelName='iPhone')
        cmd('summary',['xcrun','xcresulttool','get','test-results','summary','--path',bundle],dict(totalTestCount=1,result='Passed',startTime=9,finishTime=58,devicesAndConfigurations=[dict(cnt,device=device)],**cnt))
        cmd('exact-tests',['xcrun','xcresulttool','get','test-results','tests','--path',bundle],dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=r.CASE.split('/',1)[1]+'()',result='Passed')])]))
        report=dict(kind='duo-native-pose-mapping-preflight-v1',recordingAttempted=False,productEvidence=False,physicalDeviceEvidence=False,sameCaseEvidence=False,fullEvidencePass=False,nativeHingeVerified=True,mappingObserved=True,deviceCreated=True,udid=UID,cleanupConfirmed=True,cleanupReport=copy.deepcopy(d.STRICT),rows=poses,closedBothBefore=False,closedBothAfter=False,portsConsistent=True)
        rows.append(dict(diagnostic=copy.deepcopy(report)));return report,rows
    def replay(self,report,rows):return d.positive(self.pack(report,rows),self.r,self.v,self.rec)
    def test_actual_shape_synthetic_and_gate(self):
        report,rows=self.fixture();actual=self.replay(report,rows)
        self.assertEqual(actual['classification'],'native-pose-mapping-observed-cleanup-confirmed');self.assertFalse(actual['closedBothBefore']);self.assertFalse(actual['productEvidence'])
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);content=self.pack(report,rows)
            for p,b in content.items():(root/p).write_bytes(b)
            m=dict(version='D09-1',result='fail',run=RUN,commit=COMMIT,files={p:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest()) for p,b in content.items()},missing=sorted(d.D09-set(content)))
            (root/'manifest.json').write_bytes(js(m));self.assertEqual(d.classify(root,RUN,COMMIT,REPO),actual)
            (root/'run.log').write_bytes(b'changed')
            with self.assertRaises(ValueError):d.classify(root,RUN,COMMIT,REPO)
    def test_command_and_pose_adversarial(self):
        for change in ('missing','duplicate','other-device','raw-drift','ack-before','wrong-frame','wrong-angle','cleanup','wrong-summary','wrong-case','claimed-inactive'):
            report,rows=self.fixture()
            if change=='missing':rows.pop(15)
            elif change=='duplicate':rows.insert(15,copy.deepcopy(rows[15]))
            elif change=='other-device':rows[15]['argv'][3]='another-device'
            elif change=='raw-drift':rows[15]['stdout']+='different'
            elif change=='ack-before':report['rows'][0]['ackEpoch']=10
            elif change=='wrong-frame':report['rows'][1]['request']['pre'][0]['height']=1
            elif change=='wrong-angle':report['rows'][1]['request']['pre'][0]['radians']=0
            elif change=='cleanup':report['cleanupConfirmed']=False
            elif change=='wrong-summary':rows[-3]['stdout']=rows[-3]['stdout'].replace(UID,'bad')
            elif change=='wrong-case':rows[-2]['stdout']=rows[-2]['stdout'].replace('testNativePoseMapping','testWrong')
            elif change=='claimed-inactive':report['closedBothBefore']=True
            if change in ('ack-before','wrong-frame','wrong-angle'):rows[16+2*(change!='ack-before')]['pose']=copy.deepcopy(report['rows'][0 if change=='ack-before' else 1])
            rows[-1]['diagnostic']=copy.deepcopy(report)
            with self.subTest(change=change),self.assertRaises((ValueError,RuntimeError)):self.replay(report,rows)
    def test_negative_never_promotion(self):
        report,rows=self.fixture();report.update(nativeHingeVerified=False,mappingObserved=False,blocker='RuntimeError: no actual pose')
        self.assertEqual(self.replay(report,rows)['classification'],'blocked-or-incomplete-no-pose-proof')
        report['mappingObserved']=True
        with self.assertRaises(ValueError):self.replay(report,rows)
if __name__=='__main__':unittest.main()
