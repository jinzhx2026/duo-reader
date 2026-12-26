"""Synthetic simulator command routes plus actual harmless subprocess output bounds."""
import io,json,subprocess as sp,sys,tempfile,tarfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent));import host_hardened as h;import diagnostic as d
sys.path.insert(0,str(h.CI/'duo-devicectl-cap-probe-draft'));import test_probe as t
U=t.U
class Tests(unittest.TestCase):
    def simulate(self,preexisting=None,postduplicate=False):
        owned=False;calls=[];boots=[];cleans=[]
        def execute(argv,limit):
            nonlocal owned
            calls.append(argv)
            if argv[-3:]==['list','devicetypes','-j']:return 0,json.dumps({'devicetypes':[{'identifier':h.probe.TYPE,'name':'iPhone Duo'}]}),''
            if argv[-3:]==['list','devices','-j']:
                if not owned:return 0,json.dumps({'devices':preexisting if preexisting is not None else {h.RUNTIME:[]}}),''
                if postduplicate:
                    _,raw,_=t.cmd(argv,limit);x=json.loads(raw);x['devices']['other']=[{'udid':U.lower(),'name':'other','state':'Shutdown'}];return 0,json.dumps(x),''
            if 'create' in argv:owned=True;return 0,U,''
            return t.cmd(argv,limit)
        def boot(r,label,argv,timeout):boots.append(argv);r.setdefault('bootSteps',[]).append({'step':label,'status':'ok'})
        def cleanup(uid,r):cleans.append(uid);r['cleanupReport']=d.STRICT;r['cleanupConfirmed']=True
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/'citation-proof';report=h.run(out=root,execute=execute,boot=boot,cleanup=cleanup,system='Darwin',arch='arm64')
            self.assertFalse(report['physicalDeviceEvidence']);self.assertFalse(report['fullEvidencePass']);self.assertTrue(all('install' not in x and 'build' not in x and ('screen-record' not in x or x[-1]=='--help') for x in calls))
            files={p.name:{'bytes':p.stat().st_size,'sha256':h.sha(p.read_bytes())} for p in root.iterdir()};(root/'manifest.json').write_text(json.dumps(dict(version='D09-1',result='fail',run='1',commit='a'*40,files=files,missing=sorted(d.D09-set(files)))))
            classification=d.classify(root,'1','a'*40)
            changed=json.loads((root/'checks.json').read_text());changed['physicalDeviceEvidence']=1;(root/'checks.json').write_text(json.dumps(changed))
            with self.assertRaises(ValueError):d.classify(root,'1','a'*40)
            return report,calls,boots,cleans,classification
    def test_exact_readonly_success_never_product_or_physical_pass(self):
        r,c,b,x,label=self.simulate();self.assertEqual(r['stage'],'schema-review-required');self.assertEqual(label,'schema-review-required-cleanup-confirmed');self.assertEqual(x,[U]);self.assertEqual(len(b),2);self.assertEqual(sum('--json-output' in a for a in c),2)
    def test_preexisting_canonical_uuid_never_boot_or_cleanup(self):
        r,c,b,x,label=self.simulate({h.RUNTIME:[{'udid':U.lower(),'name':'unrelated','state':'Booted'}]});self.assertFalse(r['deviceCreated']);self.assertEqual(b,[]);self.assertEqual(x,[]);self.assertFalse(r['cleanupConfirmed']);self.assertEqual(label,'blocked-no-capability-proof')
    def test_incomplete_or_duplicate_inventory_before_create(self):
        for inv in ({'other':[]},{h.RUNTIME:[{'udid':U,'state':'Unknown','name':'x'}]},{h.RUNTIME:[{'udid':U,'state':'Shutdown','name':'x'}],'other':[{'udid':U.lower(),'state':'Shutdown','name':'y'}]}):
            r,c,b,x,label=self.simulate(inv);self.assertFalse(any('create' in a for a in c));self.assertEqual(b,[]);self.assertEqual(x,[])
    def test_postboot_duplicate_blocks_coredevice_queries(self):
        r,c,b,x,label=self.simulate(postduplicate=True);self.assertFalse(any('--json-output' in a for a in c));self.assertEqual(x,[U]);self.assertEqual(label,'blocked-no-capability-proof')
    def test_live_output_bound_and_neutral_cleanup_failure(self):
        with self.assertRaises(h.v2.OutputLimit):h.bounded_execute([sys.executable,'-c','import sys;sys.stdout.write("x"*(3*1024*1024))'],10)
        with self.assertRaises(UnicodeError):h.bounded_execute([sys.executable,'-c','import os;os.write(1,b"\\xff")'],10)
        with patch.object(h.v2,'cleanup',return_value={'cleanupConfirmed':False,'cleanupAbsenceConfirmed':True}):
            report={'udid':U,'deviceCreated':True};h.strict_cleanup(U,report);self.assertFalse(report['cleanupConfirmed']);self.assertTrue(report['cleanupReport']['cleanupAbsenceConfirmed'])
if __name__=='__main__':unittest.main()
