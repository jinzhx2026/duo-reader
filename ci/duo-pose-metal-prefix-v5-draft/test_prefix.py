"""Exact V4 test harness rebound to V5 actual missing stderr shape, plus narrow negatives."""
import hashlib,sys,types,unittest
from pathlib import Path
import run as r,diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve()
native=r.adapter(REPO);receiver=d.adapter(REPO)
REF=r.git(REPO,'rev-parse','HEAD').decode().strip()
TEST='ci/duo-pose-metal-toolchain-draft/test_metal.py'
TEST_SHA='b6df5aad0ade675aed1594ffe69e844e137f4e4f255dab4b06d88564ac311740'
raw=r.exact(REPO,REF,TEST,TEST_SHA)
assert raw==r.git(REPO,'show',r.FREEZE+':'+TEST)
text=raw.decode()
text=r.once(text,'\nimport run as r,diagnostic as d\n','\n')
text=r.once(text,'\nREPO=Path(sys.argv.pop(1)).resolve()\n','\n')
text=r.once(text,"MISSING='error: '+r.MISSING+'\\n'","MISSING='error: error: '+r.MISSING+'\\n'")
text=r.once(text,"'kind':'duo-native-pose-mapping-metal-toolchain-v4'","'kind':'duo-native-pose-mapping-metal-prefix-v5'")
m=types.ModuleType('v4_full_ledger_harness_rebound_v5');m.__dict__.update(r=native,d=receiver,REPO=REPO)
exec(compile(text,str(REPO/TEST),'exec'),m.__dict__)
class FullLedger(m.Tests):
 pass
class ExactPrefix(unittest.TestCase):
 def test_actual_observed_delta_and_strict_negatives(self):
  old=types.ModuleType('unchanged_v4_classifier');old.__file__=str(REPO/r.OLD)
  exec(compile(r.exact(REPO,REF,r.OLD,r.OLD_SHA),old.__file__,'exec'),old.__dict__)
  self.assertEqual(old.metal_status(1,'',r.OBSERVED_LINE),'unknown')
  self.assertEqual(native.metal_status(1,'',r.OBSERVED_LINE),'missing')
  for code,stdout,stderr in ((0,'',r.OBSERVED_LINE),(-9,'',r.OBSERVED_LINE),(1,r.OBSERVED_LINE,''),(1,'noise',r.OBSERVED_LINE),(1,'',r.OBSERVED_LINE+'\n'),(1,'',r.OBSERVED_LINE+'extra\n'),(1,'','error: '+r.OBSERVED_LINE),(1,'',r.OBSERVED_LINE.rstrip('\n')),(1,'','error: error: missing component\n')):
   with self.subTest(code=code,stderr=stderr):self.assertEqual(native.metal_status(code,stdout,stderr),'unknown')
  for code,a,b in ((0,m.VERSION,''),(1,'',old.MISSING),(1,'','error: '+old.MISSING),(1,'','xcrun: error: '+old.MISSING),(1,'','unrelated')):
   self.assertEqual(native.metal_status(code,a,b),old.metal_status(code,a,b))
 def test_only_classifier_and_kind(self):
  old=r.exact(REPO,REF,r.OLD,r.OLD_SHA)
  changed=r.derive(old)
  self.assertEqual(changed.replace("KIND='"+r.KIND+"'","KIND='"+r.OLD_KIND+"'").replace(" if 1<=code<=255 and stdout=='' and stderr=='error: error: '+MISSING+'\\n':return 'missing'\n","").encode(),old)
  old=r.exact(REPO,REF,d.OLD,d.OLD_SHA)
  self.assertEqual(d.derive(old).replace("runtime=metal_prefix_adapter","spec=importlib.util.spec_from_file_location('metal_runtime',HERE/'run.py');runtime=importlib.util.module_from_spec(spec);spec.loader.exec_module(runtime)").replace("report.get('kind')=='duo-native-pose-mapping-metal-prefix-v5'","report.get('kind')=='duo-native-pose-mapping-metal-toolchain-v4'").encode(),old)
 def test_v4_actual_not_relabelled_as_v5(self):
  # V4 old actual unknown classification is intentionally rejected, even
  # though a future V5 with this identical probe can conditionally install.
  import copy
  f=FullLedger();f.setUpClass()
  report,rows=f.receipt(True,True,True)
  report['kind']=r.OLD_KIND;rows[-1]['diagnostic']=copy.deepcopy(report)
  with self.assertRaises(ValueError):f.replay(report,rows)
  report,rows=f.receipt(True,True,True);i=next(i for i,x in enumerate(rows) if x.get('label')=='metal-probe')
  rows[i]['stderr']=r.OBSERVED_LINE+'extra\n'
  rows[-1]['diagnostic']=copy.deepcopy(report)
  with self.assertRaises((ValueError,RuntimeError)):f.replay(report,rows)
if __name__=='__main__':unittest.main()
