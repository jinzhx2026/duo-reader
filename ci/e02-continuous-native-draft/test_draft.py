"""Actual prepared source binding and synthetic rejection controls (not native proof)."""
import base64,copy,hashlib,json,plistlib,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import prepare as p;import verify_record as v
SOURCE=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
class Tests(unittest.TestCase):
    def test_exact_combined35_and_passive_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(root)],check=True);sp.run(['git','-C',str(root),'checkout','-q','--detach',REF],check=True)
            sp.run(['python3','-I','-B','ci/combined35-compile-draft/run.py','prepare','--ref',REF],cwd=root,check=True)
            raw=(root/p.SPREAD).read_bytes()
            r=sp.run(['python3','-I','-B',str(p.HERE/'prepare.py'),'--ref',REF],cwd=root,text=True,capture_output=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertEqual(r.stdout.splitlines(),['E02_SOURCE_BINDING '+json.dumps(p.source_binding(REF),sort_keys=True)])
            observed=(root/p.SPREAD).read_bytes();self.assertEqual(p.sha(observed),p.DIAGNOSTIC_SHA);self.assertEqual(p.sha((root/p.TEST).read_bytes()),p.TEST_SHA)
            # Removal of one modifier and appended diagnostic yields entire exact actual prepared production source.
            self.assertEqual(observed.removesuffix(b'\n'+p.read_source('canvas_probe.swift.txt')).replace(p.ADDITION,p.ANCHOR),raw)
            observer=p.read_source('canvas_probe.swift.txt').decode();self.assertNotIn('onOffset',observer);self.assertNotIn('annotationTarget',observer);self.assertNotIn('UserDefaults',observer);self.assertNotIn('onTapGesture',observer)
            self.assertIn('CTLineGetStringIndexForPosition',observer);self.assertIn('targetEnvironment(simulator)',observer)
            test=p.read_source('E02ContinuousNoteTests.swift').decode();self.assertIn('.doubleTap()',test);self.assertIn('app.terminate(); XCTAssertEqual(app.state, .notRunning)',test);self.assertIn('app.launchArguments = flags\n        app.launch()',test)
            self.assertNotIn('annotationTarget(',test);self.assertNotIn('UserDefaults',test)
            for name,h in p.PINS.items():
                if name!=p.SPREAD:self.assertEqual(p.sha((root/name).read_bytes()),h)
            with self.assertRaises(ValueError):p.transformed(raw+b'\n')
            repeat=sp.run(['python3','-I','-B',str(p.HERE/'prepare.py'),'--ref',REF],cwd=root,capture_output=True);self.assertNotEqual(repeat.returncode,0)
            verify='import sys;sys.path.insert(0,sys.argv[1]);import prepare;from pathlib import Path;prepare.verify_after(Path.cwd(),sys.argv[2])'
            command=['python3','-I','-B','-c',verify,str(p.HERE),REF]
            sp.run(command,cwd=root,check=True)
            drift=root/'DuoReader/ReadingRecord.swift';drift.write_bytes(drift.read_bytes()+b'\n')
            self.assertNotEqual(sp.run(command,cwd=root,capture_output=True).returncode,0)
    def record(self):return dict(continuous=True,page=0,flowPoints=22,flowPosition=base64.b64encode(json.dumps(v.MARK).encode()).decode(),annotations={'0':dict(text=v.NOTE,quote=v.QUOTE,important=False)})
    def encoded(self,value):return plistlib.dumps({v.KEY:json.dumps(value).encode()})
    def test_persisted_record_negatives(self):
        value=self.record();self.assertEqual(v.validate_record(self.encoded(value))['offset'],12)
        for change in ({'page':1},{'flowPoints':20},{'continuous':False},{'paragraphCount':1},{'flowPosition':base64.b64encode(json.dumps(dict(v.MARK,offset=13)).encode()).decode()},{'annotations':{'0':dict(text=v.NOTE,quote='wrong',important=False)}},{'annotations':{'0':dict(text='wrong',quote=v.QUOTE,important=False)}},{'annotations':{'0':dict(text=v.NOTE,quote=v.QUOTE,important=False,capturedRevision='fake')}},{'annotations':{'0':dict(text=v.NOTE,quote=v.QUOTE,important=False),'1':{}}}):
            with self.subTest(change=change),self.assertRaises((ValueError,KeyError)):v.validate_record(self.encoded(dict(value,**change)))
    def test_source_and_actual_marker_negative(self):
        rows=['E02_SOURCE_BINDING '+json.dumps(p.source_binding(REF),sort_keys=True)]+v.MARKERS
        raw=lambda r: ('\n'.join(r)+'\n').encode();v.check_log(raw(rows),REF)
        for wrong in (rows[1:],rows+rows[1:2],rows[:2]+rows[3:4]+rows[2:3]+rows[4:],rows[:1]+[rows[1].replace('offset=12','offset=13')]+rows[2:]):
            with self.assertRaises(ValueError):v.check_log(raw(wrong),REF)
        with self.assertRaises(ValueError):v.check_log(raw(rows),'0'*40)
    def test_exact_actual_xcresult_validator_scope(self):
        uid='00000000-0000-0000-0000-000000000001';phone=dict(udid=uid,name='synthetic')
        counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
        device=dict(deviceId=uid,deviceName='synthetic',modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator')
        summary=dict(result='Passed',totalTestCount=1,devicesAndConfigurations=[dict(device=device,**counts)],**counts)
        test=dict(nodeType='Test Case',nodeIdentifier=v.CASE.split('/',1)[1],result='Passed');tree=dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[test])])
        raw=lambda obj:json.dumps(obj).encode();self.assertEqual(v.actual_case(SOURCE,raw(tree),summary,phone),test['nodeIdentifier'])
        for change in ({'nodeIdentifier':'Wrong/testWrong'},{'result':'Failed'}):
            bad=copy.deepcopy(tree);bad['testNodes'][0]['children'][0].update(change)
            with self.assertRaises(ValueError):v.actual_case(SOURCE,raw(bad),summary,phone)
        with self.assertRaises(ValueError):v.actual_case(SOURCE,raw(tree),summary,dict(phone,udid='wrong'))
if __name__=='__main__':unittest.main()
