"""Synthetic typed packet shape and negative cases only; not an app observation."""
import copy,json,unittest
import verify_typed_observation as v
NONCE='12345678-1234-1234-1234-123456789abc';PID=123
def raw(x):return json.dumps(x,separators=(',',':')).encode()
def fixture():
    rect=dict(x=10,y=20,width=80,height=30)
    context={k:False for k in v.FLAGS}
    context.update(active=True,idle=True,leasePresent=True,progressPresent=True,
                   viewportWidth=402,viewportHeight=874,foldInset=0,revision=1,readerGlobal=rect)
    sample=dict(context=context,observerGlobal=rect,issues=[],rows=[
        dict(paragraph=3,truncated=False,originX=0,originY=0,lineRects=[rect],runRects=[rect],slices=4)])
    return dict(schema='E06-R1-TYPED-LAYOUT-OBSERVATION-1',nonce=NONCE,fixture=v.FIXTURE,pid=PID,capped=False,
                completedOnDisappear=True,events=[
        dict(sequence=0,uptime=1,epoch=100,type='layout',sample=sample),
        dict(sequence=1,uptime=2,epoch=101,type='scroll',oldPhase='idle',newPhase='interacting',offsetX=0,offsetY=10),
        dict(sequence=2,uptime=3,epoch=102,type='scroll',oldPhase='interacting',newPhase='idle',offsetX=0,offsetY=100)])
class Tests(unittest.TestCase):
    def test_shape_only_even_with_layout_and_real_shaped_scroll(self):
        r=v.replay(raw(fixture()),NONCE,PID)
        self.assertEqual(r['classification'],'typed-layout-packet-shape-only')
        self.assertEqual(r['taggedParagraphs'],[3]);self.assertTrue(r['sawInteractingAndIdle'])
        for k in ('sourceRangeProof','glyphVisibilityProof','occlusionProof','readingProof','chapterEndProof','nativeProof','authenticated'):
            self.assertIs(r[k],False)
    def test_actual_typed_state_fields_are_not_occlusion_assertions(self):
        x=fixture();c=x['events'][0]['sample']['context']
        c.update(noteBlocked=True,notePresented=True,lamp=True,lampOpening=True,historical=True,
                 failed=True,leasePresent=False,progressPresent=False)
        r=v.replay(raw(x),NONCE,PID)
        self.assertEqual(r['classification'],'typed-layout-packet-shape-only')
        self.assertFalse(r['occlusionProof']);self.assertFalse(r['readingProof'])
    def test_old_schema_or_missing_or_unrecognized_context_rejected(self):
        for what in ('old-schema','old-settings','old-annotation','old-dim','missing-lease','missing-progress',
                     'string-flag','scalar-bool','extra-ticket','extra-text','unknown'):
            x=fixture();c=x['events'][0]['sample']['context']
            if what=='old-schema':x['schema']='E06-R1-LAYOUT-OBSERVATION-1'
            elif what=='old-settings':c['settings']=False
            elif what=='old-annotation':c['annotation']=False
            elif what=='old-dim':c['dim']=0.0
            elif what=='missing-lease':del c['leasePresent']
            elif what=='missing-progress':del c['progressPresent']
            elif what=='string-flag':c['noteBlocked']='false'
            elif what=='scalar-bool':c['revision']=True
            elif what=='extra-ticket':c['leaseUUID']='private'
            elif what=='extra-text':c['paragraphText']='not allowed'
            else:c['fakeVisible']=True
            with self.subTest(what=what),self.assertRaises(ValueError):v.replay(raw(x),NONCE,PID)
    def test_incomplete_is_incomplete(self):
        for key,value in (('capped',True),('completedOnDisappear',False)):
            x=fixture();x[key]=value;self.assertEqual(v.replay(raw(x),NONCE,PID)['classification'],'incomplete-typed-layout-packet-shape')
        x=fixture();s=x['events'][0]['sample'];s['rows']=[];s['issues']=['no-tagged-layout']
        r=v.replay(raw(x),NONCE,PID)
        self.assertEqual(r['classification'],'incomplete-typed-layout-packet-shape')
        self.assertEqual(r['diagnosticIssueCount'],1)
    def test_identity_bounds_and_unknown_proof_rejected(self):
        for what in ('range','duplicate','bad-rect','nan','extra','wrong-nonce','wrong-pid','wrong-fixture','order','phase','too-many-events','bad-slice'):
            x=fixture();row=x['events'][0]['sample']['rows'][0]
            if what=='range':row['sourceRange']=[0,12]
            elif what=='duplicate':x['events'][0]['sample']['rows'].append(copy.deepcopy(row))
            elif what=='bad-rect':row['lineRects'][0]['width']=-1
            elif what=='nan':row['originY']=float('nan')
            elif what=='extra':x['actualReading']=True
            elif what=='wrong-nonce':x['nonce']='other'
            elif what=='wrong-pid':x['pid']=12
            elif what=='wrong-fixture':x['fixture']='0'*64
            elif what=='order':x['events'][1]['uptime']=0
            elif what=='phase':x['events'][1]['newPhase']='invented'
            elif what=='too-many-events':x['events']*=33
            else:row['slices']=2049
            with self.subTest(what=what),self.assertRaises(ValueError):v.replay(raw(x),NONCE,PID)
if __name__=='__main__':unittest.main()
