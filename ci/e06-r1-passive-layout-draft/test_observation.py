"""Independent synthetic shape/cap/identity negatives; not real runtime evidence."""
import copy,json,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_observation as v
NONCE='12345678-1234-1234-1234-123456789abc';PID=123
def raw(x):return json.dumps(x,separators=(',',':')).encode()
def fixture():
 r=dict(x=10,y=20,width=80,height=30)
 c={k:False for k in v.FLAGS};c.update(viewportWidth=402,viewportHeight=874,foldInset=0,dim=0,points=20,revision=1,readerGlobal=r)
 sample=dict(context=c,observerGlobal=r,issues=[],rows=[dict(paragraph=3,truncated=False,originX=0,originY=0,lineRects=[r],runRects=[r],slices=4)])
 return dict(schema='E06-R1-LAYOUT-OBSERVATION-1',nonce=NONCE,fixture=v.FIXTURE,pid=PID,capped=False,completedOnDisappear=True,events=[
  dict(sequence=0,uptime=1,epoch=100,type='layout',sample=sample),
  dict(sequence=1,uptime=2,epoch=101,type='scroll',oldPhase='idle',newPhase='interacting',offsetX=0,offsetY=10),
  dict(sequence=2,uptime=3,epoch=102,type='scroll',oldPhase='interacting',newPhase='idle',offsetX=0,offsetY=100)])
class Tests(unittest.TestCase):
 def test_never_claim_source_or_reading(self):
  r=v.replay(raw(fixture()),NONCE,PID)
  self.assertEqual(r['classification'],'layout-observations-only')
  self.assertEqual(r['taggedParagraphs'],[3]);self.assertTrue(r['sawInteractingAndIdle'])
  for x in ('sourceRangeProof','readingProof','chapterEndProof','authenticated'):self.assertFalse(r[x])
  for key,value in (('capped',True),('completedOnDisappear',False)):
   x=fixture();x[key]=value;self.assertEqual(v.replay(raw(x),NONCE,PID)['classification'],'incomplete-layout-observations')
 def test_unknown_and_bounds_fail_closed(self):
  for what in ('range','duplicate','bad-rect','nan','extra','wrong-nonce','wrong-pid','wrong-fixture','order','phase','too-many-events','bad-slice'):
   x=fixture();row=x['events'][0]['sample']['rows'][0]
   if what=='range':row['sourceRange']=[0,12]
   if what=='duplicate':x['events'][0]['sample']['rows'].append(copy.deepcopy(row))
   if what=='bad-rect':row['lineRects'][0]['width']=-1
   if what=='nan':row['originY']=float('nan')
   if what=='extra':x['actualReading']=True
   if what=='wrong-nonce':x['nonce']='other'
   if what=='wrong-pid':x['pid']=12
   if what=='wrong-fixture':x['fixture']='0'*64
   if what=='order':x['events'][1]['uptime']=0
   if what=='phase':x['events'][1]['newPhase']='invented'
   if what=='too-many-events':x['events']*=33
   if what=='bad-slice':row['slices']=2049
   with self.subTest(what=what),self.assertRaises(ValueError):v.replay(raw(x),NONCE,PID)
 def test_issue_only_kept_incomplete(self):
  x=fixture();s=x['events'][0]['sample'];s['rows']=[];s['issues']=['no-tagged-layout']
  r=v.replay(raw(x),NONCE,PID);self.assertEqual(r['classification'],'incomplete-layout-observations');self.assertEqual(r['diagnosticIssueCount'],1)
if __name__=='__main__':unittest.main()
