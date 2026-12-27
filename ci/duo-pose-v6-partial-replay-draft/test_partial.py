"""Synthetic-only V6 partial row evidence gate and exact historical identity."""
import copy,importlib.util,json,sys,types,unittest
from pathlib import Path
import partial as p
REPO=Path(sys.argv.pop(1)).resolve()
TEST_SHA='c523d7ecdc3058b84b1c975b410d941e021e113f63a1c896a10ec97710b0fbb1'
RUN_SHA='215106d4476a08e9fd0cd62fe360b69ddd64bb37bf1dc7ba5566169dc442980e'
def exact(name,sha):
 path=REPO/p.SOURCE/name;raw=path.read_bytes()
 p.need(raw==p.git(REPO,'show',p.FREEZE+':'+p.SOURCE+'/'+name) and p.sha(raw)==sha,'exact V6 synthetic fixture input')
 return path,raw
def module(name,path,raw):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.m=p.load(REPO);r=module('v6_partial_synthetic_run',*exact('run.py',RUN_SHA));d=module('v6_partial_synthetic_diag',*exact('diagnostic.py',p.DIAG_SHA))
  path,raw=exact('test_window.py',TEST_SHA);text=raw.decode()
  text=p.once(text,'import run as r,diagnostic as d\n','')
  text=p.once(text,"REPO=Path(sys.argv.pop(1)).resolve();REF=r.git(REPO,'rev-parse','HEAD').decode().strip()\n",'')
  old=types.ModuleType('v6_exact_synthetic_fixture');old.__file__=str(path);old.__dict__.update(r=r,d=d,REPO=REPO,REF=p.git(REPO,'rev-parse','HEAD').decode().strip());exec(compile(text,old.__file__,'exec'),old.__dict__)
  old.Tests.setUpClass();cls.f=old.Tests()
 def fixture(self):
  report,rows=self.f.receipt(True,False,True)
  first=report['rows'][0];inner=report['rows'][1]['raw']
  first['raw']+=inner;first['ports']['LCD-1']='3'
  report['rows']=[first]
  for k in ('closedBothBefore','closedBothAfter','portsConsistent'):report.pop(k)
  report.update(nativeHingeVerified=False,mappingObserved=False,blocker='TimeoutError: native marker deadline')
  cut=next(i for i,x in enumerate(rows) if 'pose' in x)
  rows[cut-1]['stdout']=first['raw'];rows[cut]['pose']=copy.deepcopy(first)
  rows=rows[:cut+1]+[{'diagnostic':copy.deepcopy(report)}]
  return report,rows
 def contents(self,report,rows,interrupt=True):
  rows[-1]['diagnostic']=copy.deepcopy(report);contents=self.f.rawfixture.pack(report,rows)
  if interrupt:
   lines=contents['run.log'].splitlines();contents['run.log']=b'\n'.join(lines[:-1]+[b'** BUILD INTERRUPTED **',lines[-1]])+b'\n'
  return contents
 def replay(self,report,rows,interrupt=True):
  return self.m.partial_closed(self.contents(report,rows,interrupt),*self.m.sources(REPO))
 def test_one_row_only_and_prior_complete_not_promoted(self):
  a,b=self.fixture();r=self.replay(a,b)
  self.assertEqual(r['classification'],'authenticated-closed-before-row-only-failed');self.assertEqual(r['completedPoseRows'],1)
  self.assertTrue(r['closedBeforeBothLCDObserved']);self.assertTrue(r['cleanupConfirmed'])
  self.assertFalse(any(r[x] for x in ('nativeHingeVerified','mappingObserved','pairedMappingPrerequisiteObserved','fullXCTestResultObserved','openedObserved','closedAfterObserved','productEvidence','recordingAttempted')))
  self.assertEqual(self.m.positive(self.contents(a,b),*self.m.sources(REPO))['classification'],'blocked-or-incomplete-no-pose-proof')
  full,rows=self.f.receipt(True,False,True)
  with self.assertRaises((RuntimeError,ValueError)):self.replay(full,rows)
 def test_wrong_raw_identity_order_and_promotion(self):
  for bad in ('wrong-device','wrong-ports','wrong-raw','wrong-angle','stale-ack','long-query','wrong-case','cleanup','promoted','extra-row','duplicate-query','missing-interrupt','missing-blocker','wrong-kind'):
   a,b=self.fixture();item=a['rows'][0];query=next(x for x in b if x.get('label')=='pose-closed-before');row=next(x for x in b if 'pose' in x)
   if bad=='wrong-device':query['argv'][3]='another-device'
   elif bad=='wrong-ports':item['ports']['LCD-1']='8'
   elif bad=='wrong-raw':query['stdout']+='wrong'
   elif bad=='wrong-angle':item['end']['post'][0]['radians']=3.14
   elif bad=='stale-ack':item['ackEpoch']=66.;item['end']['post'][0]['epoch']=67.;item['end']['post'][1]['epoch']=68.
   elif bad=='long-query':item['queryEnd']=item['queryStart']+40.1;item['ackEpoch']=item['queryEnd']+1;item['end']['post'][0]['epoch']=item['ackEpoch']+1;item['end']['post'][1]['epoch']=item['ackEpoch']+2
   elif bad=='wrong-case':next(x for x in b if 'exactInvocation' in x)['exactInvocation'][-1]='-only-testing:wrong'
   elif bad=='cleanup':a['cleanupConfirmed']=False
   elif bad=='promoted':a['mappingObserved']=True
   elif bad=='extra-row':a['rows'].append(copy.deepcopy(item))
   elif bad=='duplicate-query':b.insert(b.index(query),copy.deepcopy(query))
   elif bad=='missing-blocker':a.pop('blocker')
   elif bad=='wrong-kind':a['kind']='duo-native-pose-mapping-open-stage-v7'
   row['pose']=copy.deepcopy(item)
   with self.subTest(bad=bad),self.assertRaises((RuntimeError,ValueError,KeyError)):self.replay(a,b,bad!='missing-interrupt')
 def test_exact_historical_identity_rejected_before_proof_read(self):
  for run,commit in (('1',p.ACT),(p.RUN,'0'*40)):
   with self.assertRaises(ValueError):p.classify(Path('/never/read'),run,commit,REPO)
if __name__=='__main__':unittest.main()
