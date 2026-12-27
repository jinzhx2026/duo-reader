import copy,json,sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import bind,diagnostic,receipt
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.mods,cls.loc=bind.load(REPO);cls.head=bind.git(REPO,'rev-parse','HEAD').decode().strip()
 def test_exact_sender(self):
  d=self.mods['diagnostic'];old=d.derive(self.mods['support'].prior_bytes('diagnostic.py',d.SHA))
  new=diagnostic.derive(self.mods)
  self.assertEqual(new.replace('localize.install(repo,s,b,h,life);','').replace('runnerFailureOriginVersion=V6_VERSION,',''),old)
  compile(new,'synthetic','exec')
 def fallback(self):
  return dict(schema='F02-F03-FILES-MIGRATION-NATIVE-STATE-1',runtimeAdmissionVersion='F02-F03-RUNTIME-ABSENT-V3',metalAdmissionVersion='F02-F03-METAL-PREFIX-V4',bootInventoryVersion='F02-F03-BOOT-INVENTORY-V5',runnerFailureOriginVersion=bind.VERSION,run='123',commit=self.head,scope='actual-ordinary-phone-files-migration-structural-state-only-no-optical',productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=False,blocker='UnexpectedInvocationExit')
 def test_original_replay_and_marker(self):
  def run(x):return receipt.parse(json.dumps(x,sort_keys=True,separators=(',',':')).encode(),'123',self.head,REPO,self.mods,self.loc)
  data=self.fallback();old=self.mods['receipt'].parse(json.dumps(data,sort_keys=True,separators=(',',':')).encode(),'123',self.head,REPO);new=run(data)
  self.assertEqual(new,{**old,'failureLocalization':[]})
  for k,v in [('runnerFailureOriginVersion','wrong'),('productEvidence',True),('bootInventoryVersion','wrong'),('failureOrigin',{}),('diagnosticCompleted',True)]:
   x=dict(data,**{k:v})
   with self.subTest(k=k),self.assertRaises(Exception):run(x)
 def test_failure_only(self):
  u=str(uuid.uuid4()).upper();root=Path('/private/synthetic')/u/'data';ob=self.loc.Observer(u,root,{})
  p=dict(phase='legacy',complete=False,blocker='ValueError',start=0,failureOrigin=ob.failure(ValueError(),object()))
  data=dict(self.fallback(),device=u,deviceRoot=str(root),phases=[p]);self.assertEqual(receipt.additional(data,self.loc)[0]['queryCount'],0)
  for kind in ('missing','complete','global','phase','foreign'):
   x=copy.deepcopy(data)
   if kind=='missing':x['phases'][0].pop('failureOrigin')
   elif kind=='complete':x['phases'][0]['complete']=True
   elif kind=='global':x['diagnosticCompleted']=True
   elif kind=='phase':x['phases'][0]['phase']='candidate'
   else:x['deviceRoot']='/foreign/data'
   with self.subTest(kind=kind),self.assertRaises(Exception):receipt.additional(x,self.loc)
  x=dict(data,phases=[dict(phase='legacy',complete=True)]);self.assertEqual(receipt.additional(x,self.loc),[])
if __name__=='__main__':unittest.main()
