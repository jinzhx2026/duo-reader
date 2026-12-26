import copy,json,subprocess,unittest
from unittest.mock import patch
import open_cleanup as o
U='12345678-1234-1234-1234-123456789abc'
class Tests(unittest.TestCase):
    def fixture(self):
        identity=dict(experiment=o.EXPERIMENT,uuid=U,runtime=o.c.RUNTIME)
        report={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
        result=dict(identity,report=report)
        boot={'stage':'boot-freshness','bootSteps':[dict(step=x,status='ok') for x in ('command','status','list','model','runtime','freshness')]}
        rows=[('OPEN_CLEANUP_CREATED ',identity),('D09_BOOT ',boot),('OPEN_CLEANUP_RESULT ',result),('D09_CLEANUP ',{'cleanupConfirmed':True,'exactUUIDEvidence':True}),('D09 ORIGINAL SAMPLE GATE OK ',{}),('OPEN_CLEANUP_BINDING ',result)]
        phone=dict(udid=U,runtime=o.c.RUNTIME,case=o.p.m.case('open','txt'))
        return rows,phone
    def log(self,rows):return ''.join(a+json.dumps(b)+'\n' for a,b in rows)
    def test_runner_exact_only_route_cleanup_and_create_registration(self):
        raw=o.emit();prior=o.p.emit_run()
        self.assertEqual(raw.count('PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)'),1)
        self.assertIn('readonly PHONE_UDID',raw);self.assertIn('case "$route" in open)',raw)
        self.assertLess(raw.index('trap cleanup EXIT'),raw.index('open_cleanup.py created'));self.assertLess(raw.index('open_cleanup.py created'),raw.index('xcodegen generate'))
        self.assertEqual(raw.replace('case "$route" in open)','case "$route" in share|open)').replace(o.NEW,o.OLD).replace('\nreadonly PHONE_UDID','').replace('python3 -I -B ci/os-open-cleanup-draft/open_cleanup.py created "$PHONE_UDID"\n',''),prior)
        subprocess.run(['bash','-n'],input=raw,text=True,check=True)
    def test_strict_binding(self):
        rows,phone=self.fixture();self.assertEqual(o.bound(self.log(rows),phone),rows[-1][1])
        for index in range(len(rows)):
            for negative in (rows[:index]+rows[index+1:],rows+[rows[index]]):
                with self.assertRaises(RuntimeError):o.bound(self.log(negative),phone)
        for key,value in [('udid','22345678-1234-1234-1234-123456789abc'),('runtime','wrong'),('case',o.p.m.case('share','txt'))]:
            with self.assertRaises(RuntimeError):o.bound(self.log(rows),dict(phone,**{key:value}))
        for key,value in [('shutdownConfirmed',False),('cleanupConfirmed',False),('cleanupAbsenceConfirmed',False),('steps',{'shutdown':'TimeoutExpired','delete':'ok','cleanupVerify':'ok'}),('observations',{'cleanupVerify':'unknown'})]:
            changed=copy.deepcopy(rows);changed[2][1]['report'][key]=value
            with self.assertRaises(RuntimeError):o.bound(self.log(changed),phone)
        for changed in (rows[:3]+[rows[4],rows[3],rows[5]],rows[:1]+[rows[2],rows[1]]+rows[3:]):
            with self.assertRaises(RuntimeError):o.bound(self.log(changed),phone)
    def test_finish_failure_never_relabels_neutral_absence(self):
        import io,contextlib
        with patch.object(o.c,'cleanup',return_value={'cleanupConfirmed':False,'cleanupAbsenceConfirmed':True}),contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as err:o.finish(U)
            self.assertEqual(err.exception.code,1);self.assertIn('"cleanupAbsenceConfirmed": true',out.getvalue());self.assertIn('"cleanupConfirmed": false',out.getvalue())
if __name__=='__main__':unittest.main()
