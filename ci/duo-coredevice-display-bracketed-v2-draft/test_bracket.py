"""Synthetic V2 exact schema/identity bracket replay checks; no native."""
import copy,json,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()
UID='12345678-9ABC-4DEF-8012-3456789ABCDE';OTHER='12345678-9ABC-4DEF-8012-3456789ABCD0'
def help(leaf):return 'USAGE: devicectl device info '+leaf+' --device <uuid|ecid|serial_number|udid|name|dns_name> [--verbose] [--json-output <path>]\n  -d, --device <uuid|ecid|serial_number|udid|name|dns_name>  Identifier.\n  -j, --json-output <path>  JSON result path.'
def envelope(leaf,argv,result):return dict(info=dict(arguments=argv[1:],commandType='devicectl.device.info.'+leaf,environment={},jsonVersion=6,outcome='success',version='699.4'),result=result)
def detail(argv):
 h=dict(cpuType={},deviceType='iPhone',hardwareModel='synthetic-model',marketingName='iPhone Duo',osPlatform='iOS',platform='iOS',productFamily='synthetic-family',productType='iPhone19,4',reality='simulated',supportedCPUTypes=[],udid=UID)
 v=dict(bootState='booted',ddiServicesAvailable=True,hasInternalOSBuild=False,name=d.NAME,osBuildUpdate='24C64',osVersionNumber='27.3',provider=d.PROVIDER)
 c={k:'synthetic' for k in d.CONNECTION_KEYS-{'isMobileDeviceOnly','potentialHostnames'}};c.update(isMobileDeviceOnly=False,potentialHostnames=[])
 r=dict(_deprecationNotice={},capabilities=[],connectionProperties=c,deviceProperties=v,hardwareProperties=h,identifier=UID,properties={},propertyDisplayNames=None,visibilityClass='synthetic')
 return envelope('details',argv,r)
def displays(argv):
 rows=[]
 for i,n in enumerate(('LCD','LCD-1')):
  s=d.PANELS[n]
  rows.append(dict(backlightState='activeOn' if i==0 else 'off',bounds=[[0,0],s],chromeIdentifier='synthetic',currentOrientation='rot0' if i==0 else 'rot90',displayId=5+i,framebufferMaskIdentifier='12345678-9ABC-4DEF-8012-3456789ABCDF',name=n,nativeOrientation='rot0',nativeSize=s,physicalSize=[s[0]/400,s[1]/400],pointScale=3,primary=i==0,type={'integrated':{}},uniqueId=['12345678-9ABC-4DEF-8012-3456789ABCD1','12345678-9ABC-4DEF-8012-3456789ABCD2'][i]))
 return envelope('displays',argv,dict(backlightState='activeOn',displays=rows,orientation=dict(currentDeviceNonFlatOrientation='portrait',currentDeviceOrientation='portrait',currentDeviceOrientationLocked=False)))
def row(leaf,result=None):
 argv=['xcrun','devicectl','device','info',leaf,'--device',UID,'--json-output','/tmp/duo-coredevice-'+leaf+'-synthetic/output.json']
 raw=json.dumps((detail(argv) if leaf=='details' else displays(argv)) if result is None else result)
 return dict(label='coredevice-'+leaf,argv=argv,timeoutSeconds=30,status='returned',code=0,stdout='',stderr='',jsonState='observed',json=dict(raw=raw,bytes=len(raw.encode()),sha256=d.sha(raw.encode())))
def change(r,fn):
 r=copy.deepcopy(r);j=json.loads(r['json']['raw']);fn(j);raw=json.dumps(j);r['json']=dict(raw=raw,bytes=len(raw.encode()),sha256=d.sha(raw.encode()));return r
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.native=d.load(REPO,REF);cls.m=cls.native.modules(REPO,REF)
 def synthetic(self,*,before='same',display='same',after='same',missing=False,retry=False,cleanup=True):
  m=self.m;n=self.native;rows=[];calls=[];cleaned=[];counts={'runtime':0,'inv':0,'details':0}
  def proc(argv,timeout,**kw):
   calls.append((argv,timeout));stdout='';code=0
   if argv==['xcodebuild','-version']:stdout='\n'.join(n.SDK[:2])
   elif argv==['xcrun','--sdk','iphonesimulator','--show-sdk-version']:stdout=n.SDK[2]
   elif argv in (n.DEV+['details','--help'],n.DEV+['displays','--help']):stdout=help(argv[-2])
   elif argv==n.SIM+['list','runtimes','-j']:
    counts['runtime']+=1;stdout=json.dumps({'runtimes':[] if missing and counts['runtime']==1 else [{'identifier':n.RUNTIME,'version':'27.3','buildversion':'24C64','isAvailable':True}]})
   elif argv==['xcodebuild','-downloadPlatform','iOS','-buildVersion','27.3']:pass
   elif argv==n.SIM+['list','devicetypes','-j']:stdout=json.dumps({'devicetypes':[dict(identifier=n.TYPE,name='iPhone Duo')]})
   elif argv==n.SIM+['list','devices','-j']:
    counts['inv']+=1
    if retry and counts['inv']==2:raise sp.TimeoutExpired(argv,timeout)
    items=[dict(udid=UID,name=d.NAME,deviceTypeIdentifier=n.TYPE,state='Booted',isAvailable=True,dataPath='/tmp/Devices/'+UID+'/data')] if counts['inv']>1 else []
    stdout=json.dumps({'devices':{n.RUNTIME:items}})
   elif argv==n.SIM+['create',d.NAME,n.TYPE,n.RUNTIME]:stdout=UID
   elif argv in (n.SIM+['boot',UID],n.SIM+['bootstatus',UID,'-b']):pass
   elif argv==n.SIM+['getenv',UID,'SIMULATOR_MODEL_IDENTIFIER']:stdout='iPhone19,4'
   elif argv==n.SIM+['getenv',UID,'SIMULATOR_RUNTIME_VERSION']:stdout='27.3'
   elif argv[:4]==n.DEV:
    leaf=argv[4];self.assertEqual(argv[:-1],n.DEV+[leaf,'--device',UID,'--json-output']);self.assertEqual(timeout,30)
    if leaf=='details':
     counts['details']+=1;mode=before if counts['details']==1 else after;j=detail(argv)
     if mode=='wrong-id':j['result']['identifier']=OTHER
     elif mode=='wrong-hardware-id':j['result']['hardwareProperties']['udid']=OTHER
     elif mode=='provider':j['result']['deviceProperties']['provider']='synthetic-wrong'
     elif mode=='echo-only':j['result'].pop('identifier')
     elif mode=='wrong-version':j['info']['jsonVersion']=7
    else:
     mode=display;j=displays(argv)
     if mode=='extra-id':j['result']['identifier']=UID
     elif mode=='duplicate':j['result']['displays'][1]['uniqueId']=j['result']['displays'][0]['uniqueId']
     elif mode=='geometry':j['result']['displays'][0]['nativeSize']=[1,2]
    if mode=='nonzero':code=1;j={'info':{'outcome':'error'}}
    if mode!='absent':Path(argv[-1]).write_text(json.dumps(j))
   else:raise AssertionError('unexpected outer command')
   return sp.CompletedProcess(argv,code,stdout.encode(),b'')
  def clean(uid):cleaned.append(uid);return copy.deepcopy(n.STRICT) if cleanup else dict(n.STRICT,cleanupConfirmed=False)
  with tempfile.TemporaryDirectory() as t:
   out=Path(t).resolve()/'citation-proof';out.mkdir()
   with patch.object(m,'strict_run',side_effect=proc),patch.object(m.clean,'cleanup',side_effect=clean):
    report=n.plan(m,n.Actual(m,out,rows.append),True)
  tool=('\n'.join(n.SDK)+'\n').encode() if n.toolchain(rows) else None
  result=n.replay(m,report,rows,tool);return report,rows,calls,cleaned,result,tool
 def test_exact_v1_source_transform_scope(self):
  raw=d.previous(REPO,REF);s=d.derive(raw)
  old=raw.decode()
  self.assertEqual(s.split('def plan(',1)[1].split('  # One explicit owned UUID',1)[0],old.split('def plan(',1)[1].split("  for leaf in ('details','displays'):\n   report['stage']='coredevice-'+leaf",1)[0])
  a=s.index(' except Exception as exc:\n  report[\'blocker\']=',s.index('def plan('));b=old.index(' except Exception as exc:\n  report[\'blocker\']=',old.index('def plan('))
  self.assertEqual(s[a:s.index('class Actual:',a)],old[b:old.index('class Actual:',b)])
  self.assertEqual(s.count("DEV+['details' if leaf=='details-after' else leaf,'--device'"),2)
  self.assertEqual(s.count("for leaf in ('details','displays','details-after')"),1)
 def test_strict_actual_schema_raw_returned_identity_not_echo(self):
  r=row('details');state,e=d.details_evidence(r,UID);self.assertEqual(state,'same-returned-simulated-uuid');self.assertEqual(e['identifier'],UID)
  for fn in (lambda j:j['result'].pop('identifier'),lambda j:j['info'].update(jsonVersion=7),lambda j:j['info'].update(version='other'),lambda j:j['info']['arguments'].append('echo')):
   self.assertEqual(d.details_evidence(change(r,fn),UID)[0],'unknown-schema')
  self.assertEqual(d.details_evidence(change(r,lambda j:j['result']['hardwareProperties'].update(udid=OTHER)),UID)[0],'different-returned-identity')
  self.assertEqual(d.details_evidence(change(r,lambda j:j['result']['deviceProperties'].update(provider='other')),UID)[0],'unexpected-simulator-properties')
  q=row('displays');schema,o=d.display_evidence(q);self.assertEqual(schema,'observed-v6-699.4-integrated-displays');self.assertFalse(o['deviceSelfIdentifying']);self.assertTrue(o['uniqueIdsDistinct'])
  for fn in (lambda j:j['result'].update(identifier=UID),lambda j:j['result']['displays'][1].update(uniqueId=j['result']['displays'][0]['uniqueId']),lambda j:j['result']['displays'][1].update(displayId=j['result']['displays'][0]['displayId']),lambda j:j['result']['displays'][1].update(nativeSize=[1,2]),lambda j:j['result']['displays'][0].update(primary=False),lambda j:j['result']['displays'][0].update(type={'external':{}}),lambda j:j['result']['displays'][0].update(pointScale=True)):
   self.assertEqual(d.display_evidence(change(q,fn))[0],'unknown-schema')
 def test_actual_one_display_two_details_bracket_and_cleanup(self):
  for missing,retry in ((False,False),(True,True)):
   report,rows,calls,cleaned,result,_=self.synthetic(missing=missing,retry=retry)
   self.assertEqual([x['label'] for x in rows if x['label'].startswith('coredevice-')],['coredevice-details','coredevice-displays','coredevice-details-after'])
   leafs=[c for c,t in calls if c[:4]==self.native.DEV];self.assertEqual([c[4] for c in leafs if '--device' in c],['details','displays','details'])
   self.assertEqual(len({c[-1] for c in leafs if '--device' in c}),3)
   self.assertEqual(cleaned,[UID]);self.assertTrue(result['strictCleanup']);self.assertEqual(report['displaysIdentity'],'not-self-identifying')
   self.assertEqual(result['displayAttribution'],'bracketed-same-simulated-uuid-not-self-identifying');self.assertFalse(result['mappingObserved']);self.assertFalse(result['capabilityPass'])
   self.assertEqual(len(report['queryTimings']),3);self.assertEqual(result['displayBracketSeconds'],report['queryTimings'][2]['hostEndMonotonic']-report['queryTimings'][0]['hostStartMonotonic']);self.assertGreaterEqual(result['displayBracketSeconds'],sum(x['seconds'] for x in result['queryElapsedSeconds']))
   self.assertEqual(report['runtimeInstallAttempted'],missing);self.assertEqual(report['afterBootInventoryAttempts'],2 if retry else 1)
 def test_no_display_after_bad_details_no_bracket_after_bad_after(self):
  for mode in ('wrong-id','wrong-hardware-id','provider','echo-only','wrong-version','nonzero','absent'):
   report,rows,_,cleaned,result,_=self.synthetic(before=mode);self.assertEqual(report['displaysIdentity'],'not-issued');self.assertEqual(report['detailsAfterIdentity'],'not-issued');self.assertEqual(cleaned,[UID]);self.assertEqual(result['displayAttribution'],'not-established')
  for mode in ('extra-id','duplicate','geometry','nonzero','absent'):
   report,rows,_,_,result,_=self.synthetic(display=mode);self.assertEqual(report['detailsAfterIdentity'],'not-issued');self.assertEqual(result['displayAttribution'],'not-established')
  for mode in ('wrong-id','wrong-hardware-id','provider','wrong-version','nonzero','absent'):
   report,rows,_,_,result,_=self.synthetic(after=mode);self.assertEqual(report['displaysIdentity'],'not-self-identifying');self.assertEqual(result['displayAttribution'],'not-established')
  report,_,_,_,result,_=self.synthetic(cleanup=False);self.assertEqual(result['classification'],'cleanup-unconfirmed-no-capability-proof');self.assertEqual(result['displayAttribution'],'not-confirmed-cleanup')
 def test_exact_replay_order_and_provenance_tamper(self):
  report,rows,_,_,_,tool=self.synthetic();n=self.native
  for bad in ('duplicate','missing-after','wrong-after-uid','reused-file','hash','reported-attribution','scope','bad-clock','overlap-clock','reported-span'):
   r=copy.deepcopy(report);rs=copy.deepcopy(rows);a=next(i for i,v in enumerate(rs) if v['label']=='coredevice-details-after')
   if bad=='duplicate':rs.insert(a,copy.deepcopy(rs[a-1]))
   elif bad=='missing-after':rs.pop(a)
   elif bad=='wrong-after-uid':rs[a]['argv'][6]=OTHER
   elif bad=='reused-file':rs[a]['argv'][-1]=rs[a-2]['argv'][-1]
   elif bad=='hash':rs[a-1]['json']['sha256']='0'*64
   elif bad=='reported-attribution':r['displayAttribution']='self-identifying'
   elif bad=='bad-clock':rs[a]['timing']['hostEndMonotonic']=rs[a]['timing']['hostStartMonotonic']-1
   elif bad=='overlap-clock':rs[a]['timing']['hostStartMonotonic']=rs[a-1]['timing']['hostStartMonotonic']
   elif bad=='reported-span':r['displayBracketSeconds']=r['displayBracketSeconds']+1
   else:r['capabilityPass']=True
   with self.assertRaises((RuntimeError,ValueError)):n.replay(self.m,r,rs,tool)
 def test_auth_manifest_only_v2_distinct_kind(self):
  report,rows,_,_,_,tool=self.synthetic();n=self.native
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();contents={'checks.json':n.canon(report),'run.log':b''.join(n.canon(x)+b'\n' for x in rows+[{'coredeviceDisplay':report}]),'toolchain.txt':tool}
   for k,v in contents.items():(root/k).write_bytes(v)
   manifest=dict(version='D09-1',result='fail',run='12345',commit=REF,files={k:dict(bytes=len(v),sha256=d.sha(v)) for k,v in contents.items()},missing=sorted(n.D09-set(contents)))
   (root/'manifest.json').write_bytes(n.canon(manifest))
   self.assertEqual(n.classify(REPO,REF,root,'12345',REF)['displayAttribution'],'bracketed-same-simulated-uuid-not-self-identifying')
   with self.assertRaises(RuntimeError):n.classify(REPO,REF,root,'99999',REF)
   old=__import__('types').ModuleType('v1');old.__file__=str(REPO/d.OLD);exec(compile(d.previous(REPO,REF),old.__file__,'exec'),old.__dict__)
   with self.assertRaises(RuntimeError):old.classify(REPO,REF,root,'12345',REF)
if __name__=='__main__':unittest.main()
