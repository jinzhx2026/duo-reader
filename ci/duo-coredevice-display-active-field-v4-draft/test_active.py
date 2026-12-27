"""Synthetic exact field variant and full preserved identity/boot replay, no native."""
import copy,json,sys,tempfile,types,unittest
from pathlib import Path
import diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()
FIX='ci/duo-coredevice-display-boot-observation-v3-draft/test_boot.py';FIX_SHA='9dc5924aa90a53421c294232e330e4f55f840d4702c6fdce80c0e0e99720460f'
def fixture():
 v3,_,_,_=d.previous(REPO,REF);raw=(REPO/FIX).read_bytes();d.need(d.sha(raw)==FIX_SHA and raw==d.git(REPO,'show',d.FREEZE+':'+FIX),'exact V3 synthetic fixture')
 text=raw.decode();text=d.once(text,'import diagnostic as d\n','');text=d.once(text,"REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()\n",'')
 m=types.ModuleType('exact_v3_active_fixture');m.__file__=str(REPO/FIX);m.__dict__.update(d=v3,REPO=REPO,REF=REF);exec(compile(text,m.__file__,'exec'),m.__dict__)
 f=m.fixture();g=f.synthetic.__func__.__globals__;g['d'].NAME=d.NAME;f.native=d.load(REPO,REF);f.m=f.native.modules(REPO,REF)
 return f,g
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.f,cls.g=fixture();cls.n=cls.f.native;cls.m=cls.f.m;cls.old=v2=d.previous(REPO,REF)[1]
 def test_exact_v3_native_and_evaluator_scope(self):
  old,v2,text,segment=d.previous(REPO,REF);new=d.derive(text)
  self.assertEqual(new.replace(d.KIND,d.OLD_KIND).replace(d.NAME,d.OLD_NAME),text)
  changed=d.derive_display(segment)
  self.assertEqual(changed.count("active_keys=DISPLAY_KEYS|{'active'}"),1)
  self.assertEqual(changed.count("if active_variant:panels[n]['active']=r['active']"),1)
  for token in ('exact actual native geometry','exact actual display bounds','actual positive physical geometry proportions','actual integrated display type/scale/primary','actual observed display state vocabulary','canonical_uuid(r[\'framebufferMaskIdentifier\'])','distinct actual display numeric/unique identifiers','deviceSelfIdentifying=False','rawSHA256=row[\'json\'][\'sha256\']','one returned primary'):
   self.assertEqual(changed.count(token),segment.count(token),token)
  self.assertEqual(self.n.details_evidence.__code__.co_code,self.old.details_evidence.__code__.co_code)
 def test_legacy_unchanged_and_uniform_boolean_preserved_independently(self):
  row=self.g['row']('displays');self.assertEqual(self.n.display_evidence(row),self.old.display_evidence(row))
  mutate=self.g['change']
  def active(j):
   j['result']['displays'][0]['active']=False;j['result']['displays'][1]['active']=True
  r=mutate(row,active);self.assertEqual(self.old.display_evidence(r)[0],'unknown-schema')
  schema,obs=self.n.display_evidence(r);self.assertEqual(schema,'observed-v6-699.4-integrated-displays-active-field')
  self.assertEqual([(p['name'],p['active'],p['primary'],p['backlightState']) for p in obs['panels']],[('LCD',False,True,'activeOn'),('LCD-1',True,False,'off')])
  self.assertFalse(obs['deviceSelfIdentifying']);self.assertEqual(obs['rawSHA256'],r['json']['sha256'])
 def test_mixed_extra_nonboolean_or_changed_identity_geometry_rejected(self):
  row=self.g['row']('displays');mutate=self.g['change']
  for mode in ('mixed','extra','int','str','null','geometry','duplicate-id','duplicate-unique','mask','self-id','primary'):
   def alter(j):
    rows=j['result']['displays'];rows[0]['active']=True;rows[1]['active']=False
    if mode=='mixed':rows[1].pop('active')
    elif mode=='extra':rows[0]['unobserved']=False
    elif mode=='int':rows[0]['active']=1
    elif mode=='str':rows[0]['active']='true'
    elif mode=='null':rows[0]['active']=None
    elif mode=='geometry':rows[0]['nativeSize']=[1,2]
    elif mode=='duplicate-id':rows[1]['displayId']=rows[0]['displayId']
    elif mode=='duplicate-unique':rows[1]['uniqueId']=rows[0]['uniqueId']
    elif mode=='mask':rows[1]['framebufferMaskIdentifier']='invalid'
    elif mode=='self-id':j['result']['identifier']='synthetic'
    elif mode=='primary':rows[1]['primary']=True
   self.assertEqual(self.n.display_evidence(mutate(row,alter)),('unknown-schema',None),mode)
 def synthetic(self,variant='active',**kwargs):
  orig=self.g['displays']
  def displays(argv):
   j=orig(argv);rows=j['result']['displays']
   if variant!='legacy':
    rows[0]['active']=True;rows[1]['active']=False
   if variant=='mixed':rows[1].pop('active')
   if variant=='nonbool':rows[1]['active']=0
   return j
  try:
   self.g['displays']=displays;return self.f.synthetic(**kwargs)
  finally:self.g['displays']=orig
 def test_both_variants_full_bracket_and_boot_timeout_path_preserved(self):
  for variant,boot in (('legacy','success'),('active','success'),('active','timeout')):
   r,rows,_,cleaned,result,_=self.synthetic(variant,boot=boot)
   self.assertEqual([x['label'] for x in rows if x['label'].startswith('coredevice-')],['coredevice-details','coredevice-displays','coredevice-details-after'])
   self.assertEqual(result['displayAttribution'],'bracketed-same-simulated-uuid-not-self-identifying')
   self.assertEqual(result['bootstatusSucceeded'],boot=='success');self.assertTrue(result['strictCleanup']);self.assertFalse(result['capabilityPass']);self.assertFalse(result['mappingObserved']);self.assertFalse(result['displayObservation']['deviceSelfIdentifying'])
   self.assertEqual(result['displaySchema'],'observed-v6-699.4-integrated-displays'+('-active-field' if variant=='active' else ''))
   self.assertEqual(len(result['queryElapsedSeconds']),3);self.assertGreaterEqual(result['displayBracketSeconds'],0);self.assertEqual(len(cleaned),1)
 def test_unknown_or_after_mismatch_cannot_claim_bracket(self):
  for variant in ('mixed','nonbool'):
   r,rows,_,_,result,_=self.synthetic(variant)
   self.assertEqual(r['displaySchema'],'unknown-schema');self.assertEqual(r['detailsAfterIdentity'],'not-issued')
   self.assertFalse(any(x['label']=='coredevice-details-after' for x in rows));self.assertEqual(result['displayAttribution'],'not-established')
  r,rows,_,_,result,_=self.synthetic('active',after='wrong-hardware-id')
  self.assertEqual(r['displaySchema'],'observed-v6-699.4-integrated-displays-active-field');self.assertEqual(r['detailsAfterIdentity'],'different-returned-identity');self.assertEqual(result['displayAttribution'],'not-established')
  r,rows,_,_,result,_=self.synthetic('active',cleanup=False)
  self.assertEqual(result['classification'],'cleanup-unconfirmed-no-capability-proof');self.assertEqual(result['displayAttribution'],'not-confirmed-cleanup')
 def test_independent_authenticated_v4_replay_tamper_and_old_receiver_reject(self):
  r,rows,_,_,result,tool=self.synthetic('active');n=self.n
  for bad in ('active-reported','hash','fake-self-id','missing-after','fake-boot','mixed'):
   rr=copy.deepcopy(r);rs=copy.deepcopy(rows);i=next(i for i,x in enumerate(rs) if x['label']=='coredevice-displays')
   if bad=='active-reported':rr['displayObservation']['panels'][0]['active']=False
   elif bad=='hash':rs[i]['json']['sha256']='0'*64
   elif bad=='fake-self-id':rr['displayObservation']['deviceSelfIdentifying']=True
   elif bad=='missing-after':rs.pop(i+1)
   elif bad=='fake-boot':rr['bootstatusSucceeded']=False
   else:rs[i]=self.g['change'](rs[i],lambda j:j['result']['displays'][1].pop('active'))
   with self.assertRaises((RuntimeError,ValueError)):n.replay(self.m,rr,rs,tool)
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();contents={'checks.json':n.canon(r),'run.log':b''.join(n.canon(x)+b'\n' for x in rows+[{'coredeviceDisplay':r}]),'toolchain.txt':tool}
   for k,v in contents.items():(root/k).write_bytes(v)
   manifest=dict(version='D09-1',result='fail',run='12345',commit=REF,files={k:dict(bytes=len(v),sha256=d.sha(v)) for k,v in contents.items()},missing=sorted(n.D09-set(contents)))
   (root/'manifest.json').write_bytes(n.canon(manifest))
   x=n.classify(REPO,REF,root,'12345',REF);self.assertEqual(x['displayAttribution'],'bracketed-same-simulated-uuid-not-self-identifying');self.assertFalse(x['mappingObserved'])
   v3,*_=d.previous(REPO,REF);old=v3.load(REPO,REF)
   with self.assertRaises(RuntimeError):old.classify(REPO,REF,root,'12345',REF)
if __name__=='__main__':unittest.main()
