"""Synthetic cleanup/decoder admission tests only; no actual Share or Mac."""
import copy,hashlib,io,json,contextlib,subprocess,unittest
from unittest.mock import patch
import share_resilience as s
U='12345678-1234-1234-1234-123456789abc'
TOOL=b'Xcode 27.3\nBuild version 27C47\n27.3\n'
class Tests(unittest.TestCase):
    def fixture(self):
        ident=dict(experiment=s.EXPERIMENT,uuid=U,runtime=s.c.RUNTIME)
        cleanup={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
        result=dict(ident,report=cleanup);boot={'stage':'boot-freshness','bootSteps':[dict(step=x,status='ok') for x in ('command','status','list','model','runtime','freshness')]}
        db=dict(source_sha256=s.DECODER_SHA,toolchain_sha256=s.sha(TOOL),binary_sha256='b'*64)
        final=dict(ident,cleanup=cleanup,decoder=db,case=s.CASE,route='share')
        enc=lambda x:json.dumps(x,sort_keys=True)
        rows=['PERSIST_EXPERIMENT '+s.p.EXPERIMENT+' share '+s.p.TEST_SHA+' '+s.p.OBSERVERS['share'][1],'D09 DECODER_PREFLIGHT_BEGIN','D09 DECODER_PREFLIGHT_OK '+enc(db),'SHARE_CLEANUP_CREATED '+enc(ident),'D09_BOOT '+enc(boot),'PERSIST_COLD share no-reader-process','D09 source-bytes-confirmed 100','D09 PREFLIGHT_DECODER_EXECUTED '+enc(db),'SHARE_CLEANUP_RESULT '+enc(result),'D09_CLEANUP '+enc({'cleanupConfirmed':True,'exactUUIDEvidence':True}),'D09 ORIGINAL SAMPLE GATE OK {}','SHARE_CAPTURE_BINDING '+enc(final)]
        phone=dict(udid=U,runtime=s.c.RUNTIME,case=s.CASE)
        return rows,phone,final
    def test_exact_runner_reversible_route_and_preflight(self):
        raw=s.emit();prior=s.p.emit_run()
        self.assertEqual(raw.count('PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)'),1)
        self.assertIn('readonly PHONE_UDID',raw);self.assertIn('case "$route" in share)',raw)
        self.assertLess(raw.index(s.COMPILE),raw.index(s.CREATE));self.assertLess(raw.index('trap cleanup EXIT'),raw.index(s.REGISTER));self.assertLess(raw.index(s.REGISTER),raw.index('xcodegen generate'))
        self.assertLess(raw.index('persistence.py record'),raw.index(s.DECODE));self.assertEqual(raw.count(s.COMPILE),1);self.assertEqual(raw.count(s.DECODE),1)
        reverse=raw.replace('case "$route" in share)','case "$route" in share|open)').replace(s.NEW,s.OLD).replace('\nreadonly PHONE_UDID','').replace(s.REGISTER,'').replace(s.COMPILE,'').replace(s.DECODE,s.OLD_DECODE)
        self.assertEqual(reverse,prior);subprocess.run(['bash','-n'],input=raw,text=True,check=True)
        self.assertEqual(s.helper().SOURCE_SHA,s.DECODER_SHA)
    def test_synthetic_binding_and_all_missing_duplicate_negatives(self):
        rows,phone,want=self.fixture();log='\n'.join(rows)+'\n';self.assertEqual(s.bound(log,phone,TOOL),want)
        for i in range(len(rows)):
            for x in (rows[:i]+rows[i+1:],rows+[rows[i]]):
                with self.assertRaises(RuntimeError):s.bound('\n'.join(x)+'\n',phone,TOOL)
        for key,v in [('case',s.p.m.case('open','txt')),('udid','22345678-1234-1234-1234-123456789abc'),('runtime','wrong')]:
            with self.assertRaises(RuntimeError):s.bound(log,dict(phone,**{key:v}),TOOL)
        for a,b in ((2,3),(6,7),(7,8),(9,10),(10,11)):
            x=rows.copy();x[a],x[b]=x[b],x[a]
            with self.assertRaises(RuntimeError):s.bound('\n'.join(x)+'\n',phone,TOOL)
        with self.assertRaises(RuntimeError):s.bound(log,phone,TOOL+b'\n')
        changed=rows.copy();changed[7]=changed[7].replace('b'*64,'c'*64)
        with self.assertRaises(RuntimeError):s.bound('\n'.join(changed)+'\n',phone,TOOL)
        with self.assertRaises(RuntimeError):s.bound(log+'D09 ORIGINAL SAMPLE GATE REJECTED\n',phone,TOOL)
    def test_capture_binding_requires_exact_json_types(self):
        rows,phone,want=self.fixture()
        for key,value in (('cleanupConfirmed',1),('shutdownStateObserved',0),('deleteConfirmed',1.0)):
            changed=copy.deepcopy(want);changed['cleanup'][key]=value
            self.assertEqual(changed,want) # Python equality alone is insufficient.
            with self.assertRaises(RuntimeError):s.bound('\n'.join(rows[:-1]+['SHARE_CAPTURE_BINDING '+json.dumps(changed)])+'\n',phone,TOOL)
    def test_cleanup_neutral_absence_never_passes(self):
        rows,phone,want=self.fixture();result=json.loads(rows[8].split(' ',1)[1]);result['report']['steps']['shutdown']='TimeoutExpired';result['report']['shutdownConfirmed']=False;result['report']['cleanupConfirmed']=False;rows[8]='SHARE_CLEANUP_RESULT '+json.dumps(result)
        with self.assertRaises(RuntimeError):s.bound('\n'.join(rows)+'\n',phone,TOOL)
        with patch.object(s.c,'cleanup',return_value={'cleanupConfirmed':False,'cleanupAbsenceConfirmed':True}),contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as err:s.finish(U)
            self.assertEqual(err.exception.code,1);self.assertIn('"cleanupAbsenceConfirmed": true',out.getvalue());self.assertIn('"cleanupConfirmed": false',out.getvalue())
if __name__=='__main__':unittest.main()
