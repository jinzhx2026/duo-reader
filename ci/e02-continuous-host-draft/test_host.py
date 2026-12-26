"""Actual source preparation plus synthetic host/receipt negative controls; no native evidence."""
import base64,copy,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent));import host as h;import receipt as r
SOURCE=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def test_actual_prepared_and_recording_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(root)],check=True);sp.run(['git','-C',str(root),'checkout','-q','--detach',REF],check=True)
            folder=root/'ci/e02-continuous-host-draft';folder.mkdir(exist_ok=True)
            for n in ('README.md','host.py','capture_signal.swift.txt','run.sh','receipt.py','seal.sh','test_host.py'):shutil.copyfile(HERE/n,folder/n)
            if sp.check_output(['git','-C',str(root),'status','--porcelain','--untracked-files=all','--',str(folder)]):
                sp.run(['git','-C',str(root),'add','--',str(folder)],check=True);sp.run(['git','-C',str(root),'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','offline E02 recording preparation'],check=True)
            ref=sp.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip()
            sp.run(['python3','-I','-B','ci/combined35-compile-draft/run.py','prepare','--ref',ref],cwd=root,check=True)
            result=sp.run(['python3','-I','-B','ci/e02-continuous-host-draft/host.py','prepare',ref],cwd=root,text=True,capture_output=True);self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(result.stdout.splitlines()[-1],f'E02_CAPTURE_EXPERIMENT {h.EXPERIMENT} {h.GENERATED}')
            src=(root/'ci/e02-continuous-native-draft/E02ContinuousNoteTests.swift').read_bytes();self.assertEqual((root/'DuoReaderUITests/E02ContinuousNoteTests.swift').read_bytes(),h.generate(src))
            gen=h.generate(src).decode();sig=(HERE/'capture_signal.swift.txt').read_text();gen=gen.replace(sig,'').replace('        print("E02_CAPTURE_CASE", "'+h.CASE+'")\n        let folder = try captureFolder()\n        try signal(folder, "01-note", "start")\n','').replace('\n        try signal(folder, "01-note", "end")\n        try signal(folder, "02-reopen", "start")','').replace('\n        try signal(folder, "02-reopen", "end")','');self.assertEqual(gen.encode(),src)
            self.assertEqual(h.sha((root/'ci/record_shelf76.py').read_bytes()),h.REC_POST);self.assertEqual(h.sha((root/'ci/phone_decode.swift').read_bytes()),h.DEC_POST)
            with self.assertRaises(ValueError):h.generate(src+b'\n')
            for n in ('run.sh','seal.sh'):sp.run(['bash','-n',str(HERE/n)],check=True)
            run=(HERE/'run.sh').read_text();self.assertLess(run.index('"$adapter" compile'),run.index('PHONE_UDID='));self.assertLess(run.index('"$adapter" record-binding'),run.index('"$adapter" decode'));self.assertLess(run.rindex('"$adapter" cleanup'),run.index('"$adapter" gate'))
    def synthetic(self,root):
        p,v=h.source_modules();uid='00000000-0000-0000-0000-000000000001';identity=dict(uuid=uid,runtime=h.RUNTIME,experiment=h.EXPERIMENT)
        dump=lambda name,obj:(root/name).write_text(json.dumps(obj,sort_keys=True))
        for name in h.LIMITS:(root/name).write_bytes(b'synthetic-checker-only')
        (root/'toolchain.txt').write_text('Xcode 27.3\nBuild version 27C47\n27.3\n')
        phone=dict(udid=uid,name='PhoneLayout',case=h.CASE,runtime=h.RUNTIME,ios='27.3',state='Booted');dump('phone.json',phone);dump('created.json',identity)
        counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0);device=dict(deviceId=uid,deviceName='PhoneLayout',modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator')
        dump('summary.json',dict(result='Passed',totalTestCount=1,devicesAndConfigurations=[dict(device=device,**counts)],**counts));dump('native-tests.json',dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=h.CASE.split('/',1)[1],result='Passed')])]))
        record=dict(continuous=True,page=0,flowPoints=22,flowPosition=base64.b64encode(json.dumps(v.MARK).encode()).decode(),annotations={'0':dict(text=v.NOTE,quote=v.QUOTE,important=False)});raw=json.dumps(record).encode();(root/'record.json').write_bytes(raw)
        record_result=v.validate_record(plistlib.dumps({v.KEY:raw}));dump('e02-record-binding.json',dict(experiment=h.EXPERIMENT,case=h.CASE,commit=REF,uuid=uid,runtime=h.RUNTIME,**record_result));dump('checks.json',h.check_values())
        compiled=dict(source_sha256=h.DEC_POST,toolchain_sha256=h.sha((root/'toolchain.txt').read_bytes()),binary_sha256='a'*64)
        boot=dict(uuid=uid,runtime=h.RUNTIME,stage='boot-freshness',bootSteps=[dict(step=n,status='ok',code=0,seconds=1) for n in ('command','status','list','model','runtime','freshness')])
        gate=dict(experiment=h.EXPERIMENT,case=h.CASE,originals={'synthetic-only':1})
        line=lambda prefix,obj:prefix+' '+json.dumps(obj,sort_keys=True)
        rows=[line('E02_SOURCE_BINDING',p.source_binding(REF)),f'E02_CAPTURE_EXPERIMENT {h.EXPERIMENT} {h.GENERATED}','D09 DECODER_PREFLIGHT_BEGIN',line('D09 DECODER_PREFLIGHT_OK',compiled),line('E02_CREATED',identity),line('E02_BOOT',boot),'E02_CAPTURE_CASE '+h.CASE,'E02_CAPTURE_ARM 01-note start 1',v.MARKERS[0],v.MARKERS[1],'E02_CAPTURE_ARM 01-note end 2','E02_CAPTURE_ARM 02-reopen start 3',v.MARKERS[2],v.MARKERS[3],'E02_CAPTURE_ARM 02-reopen end 4','E02_ACTUAL_RECORD_BINDING_OK',line('D09 PREFLIGHT_DECODER_EXECUTED',compiled),line('E02_CLEANUP',dict(identity,report=h.REPORT)),line('E02 ORIGINAL SAMPLE GATE OK',gate)]
        (root/'run.log').write_text('\n'.join(rows)+'\n')
        (root/'clips.jsonl').write_text('\n'.join(json.dumps(dict(clip=n,phase=phase,runner=t)) for n,phase,t in [('01-note','request',1),('01-note','result',2),('02-reopen','request',3),('02-reopen','result',4)])+'\n')
        return rows,record
    def test_binding_and_actual_gate_call(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);rows,record=self.synthetic(root);_,_,_,old=h.modules(False)
            # Original MP4/sample evaluation is deliberately MOCKED only in
            # this checker unit test: no actual original movie or pass claim.
            with patch.object(old,'verify',return_value=dict(mode='pre-seal',originals={'synthetic-only':1})) as verify:
                binding,_=h.binding(root,REF,prepared=False,require_gate=True);self.assertEqual(binding['record']['offset'],12);verify.assert_called_once_with(root,case=h.CASE)
                log=root/'run.log';original=log.read_bytes()
                negatives=[rows[:7]+rows[8:],rows+rows[7:8],rows[:11]+rows[12:13]+rows[11:12]+rows[13:], [x.replace('"cleanupConfirmed": true','"cleanupConfirmed": 1') if x.startswith('E02_CLEANUP') else x for x in rows],[x.replace('"uuid": "00000000-0000-0000-0000-000000000001"','"uuid": "00000000-0000-0000-0000-000000000002"') if x.startswith('E02_BOOT') else x for x in rows],rows[:-1]]
                for bad in negatives:
                    log.write_text('\n'.join(bad)+'\n')
                    with self.assertRaises((ValueError,RuntimeError)):h.binding(root,REF,prepared=False,require_gate=True)
                log.write_bytes(original);(root/'record.json').write_text(json.dumps(dict(record,flowPoints=20)))
                with self.assertRaises(ValueError):h.binding(root,REF,prepared=False,require_gate=True)
    def test_distinct_encrypted_transport_plain_checker_only(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);self.synthetic(root);_,_,_,old=h.modules(False)
            with patch.object(old,'verify',return_value=dict(mode='pre-seal',originals={'synthetic-only':1})):
                # Receiver-mode transport on synthetic fixtures only, no sender
                # native process, age invocation, key or ciphertext fabrication.
                engine=r.engine(REF,False);self.assertEqual(engine.VERSION,'E02-CANVAS-1');self.assertEqual(engine.CASES,{'phone':h.CASE})
                stream=io.BytesIO();engine.pack(root,stream,'pass','phone','1',REF);stream.seek(0);self.assertEqual(r.check_bundle(stream,'1',REF),'pass')
                stream.seek(0);self.assertRaises(ValueError,r.check_bundle,stream,'2',REF)
                stream.seek(0);engine.VERSION='A03-GEO-1';self.assertRaises(ValueError,engine.check_bundle,stream,'phone','1',REF)
                (root/'record.json').unlink();engine=r.engine(REF,False);stream=io.BytesIO();self.assertRaises(ValueError,engine.pack,root,stream,'pass','phone','1',REF)
                stream=io.BytesIO();engine.pack(root,stream,'fail','phone','1',REF);stream.seek(0);self.assertEqual(r.check_bundle(stream,'1',REF),'fail')
if __name__=='__main__':unittest.main()
