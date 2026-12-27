"""Synthetic command routing and receiver negative controls, no native execution."""
import copy,json,sys,tempfile,types,unittest,subprocess as sp
from pathlib import Path
from unittest.mock import patch
import diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()
UID='12345678-9ABC-4DEF-8012-3456789ABCDE';OTHER='12345678-9ABC-4DEF-8012-3456789ABCD0'
def help(leaf):
 return 'USAGE: devicectl device info '+leaf+' --device <uuid|ecid|serial_number|udid|name|dns_name> [--verbose] [--json-output <path>]\n  -d, --device <uuid|ecid|serial_number|udid|name|dns_name>  The identifier.\n  -j, --json-output <path>  An optional path to write a JSON file with command results.'
def runtime():
 return {'runtimes':[{'identifier':d.RUNTIME,'version':'27.3','buildversion':'24C64','isAvailable':True}]}
def inventory(booted):
 rows=[dict(udid=UID,name=d.NAME,deviceTypeIdentifier=d.TYPE,state='Booted',isAvailable=True,dataPath='/tmp/Devices/'+UID+'/data')] if booted else []
 return {'devices':{d.RUNTIME:rows}}
def data(leaf,ident=UID):
 return {'info':{'outcome':'success','commandType':'devicectl.device.info.'+leaf,'arguments':['--device',UID]},'result':{'identifier':ident}}
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.m=d.modules(REPO,REF)
 def synthetic(self,*,details='same',displays='same',missing=False,after_timeout=False,cleanup=True,wrong_help=False,preexisting=False):
  m=self.m;rows=[];calls=[];cleaned=[];counts={'runtimes':0,'inventory':0}
  def run(argv,timeout,**kw):
   calls.append((argv,timeout));stdout='';code=0
   if argv==['xcodebuild','-version']:stdout='\n'.join(d.SDK[:2])
   elif argv==['xcrun','--sdk','iphonesimulator','--show-sdk-version']:stdout=d.SDK[2]
   elif argv in (d.DEV+['details','--help'],d.DEV+['displays','--help']):
    stdout=help(argv[-2]);stdout=stdout.replace('--json-output','--other-output') if wrong_help else stdout
   elif argv==d.SIM+['list','runtimes','-j']:
    counts['runtimes']+=1;stdout=json.dumps({'runtimes':[]} if missing and counts['runtimes']==1 else runtime())
   elif argv==['xcodebuild','-downloadPlatform','iOS','-buildVersion','27.3']:pass
   elif argv==d.SIM+['list','devicetypes','-j']:stdout=json.dumps({'devicetypes':[{'identifier':d.TYPE,'name':'iPhone Duo'}]})
   elif argv==d.SIM+['list','devices','-j']:
    counts['inventory']+=1
    if after_timeout and counts['inventory']==2:raise sp.TimeoutExpired(argv,timeout)
    stdout=json.dumps(inventory(counts['inventory']>1 or preexisting))
    if preexisting and counts['inventory']==1:
     j=inventory(True);j['devices'][d.RUNTIME][0]['name']='Different';stdout=json.dumps(j)
   elif argv==d.SIM+['create',d.NAME,d.TYPE,d.RUNTIME]:stdout=UID
   elif argv in (d.SIM+['boot',UID],d.SIM+['bootstatus',UID,'-b']):pass
   elif argv==d.SIM+['getenv',UID,'SIMULATOR_MODEL_IDENTIFIER']:stdout='iPhone19,4'
   elif argv==d.SIM+['getenv',UID,'SIMULATOR_RUNTIME_VERSION']:stdout='27.3'
   elif argv[:4]==d.DEV:
    leaf=argv[4];mode=details if leaf=='details' else displays
    self.assertEqual(argv[:-1],d.DEV+[leaf,'--device',UID,'--json-output']);self.assertEqual(timeout,30)
    value=data(leaf)
    if mode=='echo':value['result']={}
    if mode=='mismatch':value=data(leaf,OTHER)
    if mode=='conflicting':value['result']['udid']=OTHER
    if mode=='unknown':value={'result':{'deviceIdentifier':UID}}
    if mode=='nonzero':code=1;value={'info':{'outcome':'error'},'error':{'message':'synthetic unavailable'}}
    if mode!='absent':Path(argv[-1]).write_text(json.dumps(value))
   else:raise AssertionError('unexpected command '+str(argv))
   return sp.CompletedProcess(argv,code,stdout.encode(),b'')
  def clean(uid):cleaned.append(uid);return copy.deepcopy(d.STRICT) if cleanup else dict(d.STRICT,cleanupConfirmed=False)
  with tempfile.TemporaryDirectory() as t:
   out=Path(t).resolve()/'citation-proof';out.mkdir()
   with patch.object(m,'strict_run',side_effect=run),patch.object(m.clean,'cleanup',side_effect=clean):
    report=d.plan(m,d.Actual(m,out,rows.append),True)
  tool=('\n'.join(d.SDK)+'\n').encode() if d.toolchain(rows) else None
  result=d.replay(m,report,rows,tool)
  return report,rows,calls,cleaned,result,tool
 def test_exact_history_and_help(self):
  for leaf in ('details','displays'):
   d.help_ok(help(leaf),leaf)
   for bad in (help(leaf).replace('info '+leaf,'capture screenrecording'),help(leaf).replace('--json-output','--foo'),help(leaf).replace('-d, --device','--device')):
    with self.assertRaises(RuntimeError):d.help_ok(bad,leaf)
  report,rows,calls,cleaned,result,_=self.synthetic(wrong_help=True)
  self.assertFalse(report['creationAttempted']);self.assertEqual(cleaned,[]);self.assertFalse(result['capabilityPass'])
  self.assertEqual([r['label'] for r in rows],['xcode','sdk','details-help'])
 def test_same_returned_uuid_only_with_exact_runtime_and_cleanup(self):
  for missing,after in ((False,False),(True,False),(True,True)):
   report,rows,calls,cleaned,result,_=self.synthetic(missing=missing,after_timeout=after)
   self.assertEqual(report['stage'],'same-device-json-observed-schema-review-required');self.assertTrue(result['strictCleanup']);self.assertEqual(cleaned,[UID])
   self.assertEqual(report['runtimeInstallAttempted'],missing);self.assertEqual(report['afterBootInventoryAttempts'],2 if after else 1)
   self.assertFalse(result['mappingObserved']);self.assertFalse(result['capabilityPass'])
   self.assertEqual([r['label'] for r in rows if r['label'].startswith('coredevice-')],['coredevice-details','coredevice-displays'])
   for command,_ in calls:
    self.assertNotIn('enumerate',command);self.assertNotIn('capture',command);self.assertNotIn('build-for-testing',command);self.assertNotIn('metal',command)
 def test_unrecognized_or_wrong_details_stops_display(self):
  for state in ('echo','unknown','mismatch','conflicting','nonzero','absent'):
   report,rows,calls,cleaned,result,_=self.synthetic(details=state)
   self.assertEqual(report['displaysIdentity'],'not-issued');self.assertFalse(any(r['label']=='coredevice-displays' for r in rows));self.assertEqual(cleaned,[UID]);self.assertFalse(result['capabilityPass'])
   if state=='nonzero':self.assertEqual(rows[-1]['jsonState'],'observed')
  report,rows,_,_,result,_=self.synthetic(displays='echo')
  self.assertEqual(report['detailsIdentity'],'same-returned-uuid');self.assertEqual(report['displaysIdentity'],'unknown-schema');self.assertFalse(result['mappingObserved'])
 def test_preexisting_uuid_and_cleanup_not_promoted(self):
  report,rows,calls,cleaned,result,_=self.synthetic(preexisting=True)
  self.assertTrue(report['creationAttempted']);self.assertFalse(report['deviceCreated']);self.assertEqual(cleaned,[]);self.assertFalse(any(r['label']=='boot' for r in rows))
  report,_,_,_,result,_=self.synthetic(cleanup=False)
  self.assertEqual(result['classification'],'cleanup-unconfirmed-no-capability-proof');self.assertFalse(result['strictCleanup'])
 def test_replay_tampered_order_alias_and_raw(self):
  report,rows,_,_,_,tool=self.synthetic()
  for bad in ('target','duplicate','raw','flag','identity','cleanup-type','extra-physical'):
   rr=copy.deepcopy(report);rs=copy.deepcopy(rows);q=next(r for r in rs if r['label']=='coredevice-details')
   if bad=='target':q['argv'][6]=OTHER
   elif bad=='duplicate':rs.append(copy.deepcopy(q))
   elif bad=='raw':q['json']['sha256']='0'*64
   elif bad=='flag':q['argv'][7]='--other-output'
   elif bad=='identity':rr['detailsIdentity']='unknown-schema'
   elif bad=='cleanup-type':rr['cleanupReport']['cleanupConfirmed']=1
   elif bad=='extra-physical':rr['physicalDeviceEvidence']=True
   with self.assertRaises((ValueError,RuntimeError)):d.replay(self.m,rr,rs,tool)
 def test_private_authenticated_manifest_members_only(self):
  report,rows,_,_,_,tool=self.synthetic(details='unknown')
  run='12345'
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve()
   contents={'checks.json':d.canon(report),'run.log':b''.join(d.canon(x)+b'\n' for x in rows+[{'coredeviceDisplay':report}]),'toolchain.txt':tool}
   manifest=dict(version='D09-1',result='fail',run=run,commit=REF,files={k:dict(bytes=len(v),sha256=d.sha(v)) for k,v in contents.items()},missing=sorted(d.D09-set(contents)))
   for n,b in contents.items():(root/n).write_bytes(b)
   (root/'manifest.json').write_bytes(d.canon(manifest))
   result=d.classify(REPO,REF,root,run,REF);self.assertEqual(result['classification'],'details-schema-review-required')
   with self.assertRaises(RuntimeError):d.classify(REPO,REF,root,'54321',REF)
   (root/'unrelated.txt').write_text('synthetic extra')
   with self.assertRaises(RuntimeError):d.classify(REPO,REF,root,run,REF)
   (root/'unrelated.txt').unlink();(root/'checks.json').write_bytes(contents['checks.json']+b' ')
   with self.assertRaises(RuntimeError):d.classify(REPO,REF,root,run,REF)
if __name__=='__main__':unittest.main()
