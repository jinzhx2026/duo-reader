"""Exact V1 display-only route + strict actual v6 schema and identity bracket."""
import argparse,hashlib,json,math,os,re,subprocess as sp,time,types,uuid
from pathlib import Path
OLD='ci/duo-coredevice-display-readonly-draft/diagnostic.py';OLD_SHA='aa66453762d28e1cb436f84c3977e4f7cb3ca9bc3ddee29d7c8aada00ffc079c'
FREEZE='7ab7c7e8d523dcbd3c304a4416cbb45b8776287e';TREE='04f1211f9ce54167d827a585279dbea57415e2cb'
ACT='8b7d50238355bec276d8406e0c131e3f0290c5e0';ACT_TREE='eae77d9ad98063bd2a9f0e88f5f5b69f57ff45ce'
OLD_KIND='duo-coredevice-display-readonly-v1';KIND='duo-coredevice-display-bracketed-v2'
OLD_NAME='DuoCoreDeviceDisplayReadonly';NAME='DuoCoreDeviceDisplayBracketed'
VERSION='699.4';JSON_VERSION=6
UUID_RE=re.compile(r'[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}')
DISPLAY_KEYS={'backlightState','bounds','chromeIdentifier','currentOrientation','displayId','framebufferMaskIdentifier','name','nativeOrientation','nativeSize','physicalSize','pointScale','primary','type','uniqueId'}
DETAIL_KEYS={'_deprecationNotice','capabilities','connectionProperties','deviceProperties','hardwareProperties','identifier','properties','propertyDisplayNames','visibilityClass'}
HARDWARE_KEYS={'cpuType','deviceType','hardwareModel','marketingName','osPlatform','platform','productFamily','productType','reality','supportedCPUTypes','udid'}
DEVICE_KEYS={'bootState','ddiServicesAvailable','hasInternalOSBuild','name','osBuildUpdate','osVersionNumber','provider'}
CONNECTION_KEYS={'authenticationType','isMobileDeviceOnly','lastConnectionDate','pairingState','potentialHostnames','transportType','tunnelState'}
INFO_KEYS={'arguments','commandType','environment','jsonVersion','outcome','version'}
PANELS={'LCD':[1398,2034],'LCD-1':[2007,2853]}
PROVIDER='com.apple.CoreSimulator.SimulatorCoreDevicePlugin'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def pairs(rows):
 out={}
 for k,v in rows:need(k not in out,'duplicate observed JSON key');out[k]=v
 return out
def obj(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def canonical_uuid(v):
 need(type(v) is str and UUID_RE.fullmatch(v),'explicit returned UUID string')
 return str(uuid.UUID(v)).upper()
def fields(x,names):need(type(x) is dict and set(x)==names,'changed actual JSON field schema')
def integer(v):return type(v) is int
def finite(v):return type(v) in (int,float) and math.isfinite(v)
def bounded_string(v):return type(v) is str and 0<len(v.encode())<=256
def envelope(row,leaf):
 # Source ledger has already admitted exact issued argv and actual raw file
 # bytes/hash. Recheck the actual observed version and command echo, but
 # echo is NEVER returned device identity.
 need(type(row) is dict and row.get('status')=='returned' and type(row.get('code')) is int and row['code']==0 and row.get('jsonState')=='observed','actual successful returned file')
 j=row['json'];fields(j,{'raw','bytes','sha256'});need(type(j['raw']) is str and integer(j['bytes']) and 0<j['bytes']<=2<<20 and len(j['raw'].encode())==j['bytes'] and sha(j['raw'].encode())==j['sha256'],'exact actual JSON bytes')
 raw=obj(j['raw']);fields(raw,{'info','result'});i=raw['info'];fields(i,INFO_KEYS)
 need(i['version']==VERSION and integer(i['jsonVersion']) and i['jsonVersion']==JSON_VERSION and i['outcome']=='success' and i['commandType']=='devicectl.device.info.'+leaf,'changed actual CoreDevice v6/699.4 leaf envelope')
 need(type(i['environment']) is dict and type(i['arguments']) is list and i['arguments']==row['argv'][1:] and row['argv'][:5]==['xcrun','devicectl','device','info',leaf],'actual leaf argument echo mismatch')
 return raw['result']
def details_evidence(row,uid,name=NAME):
 """Recognize only actual observed simulator schema; no recursive alias search."""
 try:
  result=envelope(row,'details');fields(result,DETAIL_KEYS)
  h=result['hardwareProperties'];d=result['deviceProperties'];c=result['connectionProperties']
  fields(h,HARDWARE_KEYS);fields(d,DEVICE_KEYS);fields(c,CONNECTION_KEYS)
  # The exact returned direct identifier AND explicit actual returned
  # hardware UDID must agree with our owned CoreSimulator creation UUID.
  direct=canonical_uuid(result['identifier']);hardware=canonical_uuid(h['udid']);owned=canonical_uuid(uid)
  if direct!=owned or hardware!=owned:return 'different-returned-identity',None
  need(type(result['_deprecationNotice']) is dict and type(result['capabilities']) is list and type(result['properties']) is dict and result['propertyDisplayNames'] is None and bounded_string(result['visibilityClass']),'actual details result value types')
  need(type(h['cpuType']) is dict and type(h['supportedCPUTypes']) is list and all(bounded_string(h[k]) for k in HARDWARE_KEYS-{'cpuType','supportedCPUTypes'}),'actual hardware value types')
  need(all(type(d[k]) is bool for k in ('ddiServicesAvailable','hasInternalOSBuild')) and all(bounded_string(d[k]) for k in DEVICE_KEYS-{'ddiServicesAvailable','hasInternalOSBuild'}),'actual device property types')
  need(type(c['isMobileDeviceOnly']) is bool and type(c['potentialHostnames']) is list and all(bounded_string(c[k]) for k in CONNECTION_KEYS-{'isMobileDeviceOnly','potentialHostnames'}),'actual connection metadata types')
  if (h['deviceType'],h['marketingName'],h['osPlatform'],h['platform'],h['productType'],h['reality'],d['bootState'],d['name'],d['osBuildUpdate'],d['osVersionNumber'],d['provider'])!=('iPhone','iPhone Duo','iOS','iOS','iPhone19,4','simulated','booted',name,'24C64','27.3',PROVIDER):
   return 'unexpected-simulator-properties',None
  return 'same-returned-simulated-uuid',dict(identifier=direct,hardwareUDID=hardware,deviceType=h['deviceType'],marketingName=h['marketingName'],platform=h['platform'],productType=h['productType'],reality=h['reality'],bootState=d['bootState'],name=d['name'],osVersion=d['osVersionNumber'],osBuild=d['osBuildUpdate'],provider=d['provider'])
 except (ValueError,RuntimeError,TypeError,KeyError,UnicodeError):return 'unknown-schema',None
def display_evidence(row):
 """Observe exact v6 display schema and geometry; response has no device ID."""
 try:
  result=envelope(row,'displays');fields(result,{'backlightState','displays','orientation'})
  need(result['backlightState'] in ('activeOn','off'),'changed actual backlight vocabulary')
  orient=result['orientation'];fields(orient,{'currentDeviceNonFlatOrientation','currentDeviceOrientation','currentDeviceOrientationLocked'})
  need(orient['currentDeviceNonFlatOrientation']=='portrait' and orient['currentDeviceOrientation']=='portrait' and type(orient['currentDeviceOrientationLocked']) is bool,'changed actual orientation value schema')
  rows=result['displays'];need(type(rows) is list and len(rows)==2,'exact two observed integrated displays')
  panels={};ids=set();unique=set()
  for r in rows:
   fields(r,DISPLAY_KEYS);n=r['name'];need(type(n) is str and n in PANELS and n not in panels,'exact distinct actual LCD names')
   size=r['nativeSize'];need(type(size) is list and all(integer(x) for x in size) and size==PANELS[n],'exact actual native geometry')
   bounds=r['bounds'];need(type(bounds) is list and len(bounds)==2 and all(type(x) is list and len(x)==2 and all(integer(y) for y in x) for x in bounds) and bounds==[[0,0],size],'exact actual display bounds')
   physical=r['physicalSize'];need(type(physical) is list and len(physical)==2 and all(finite(x) and x>0 for x in physical) and math.isclose(physical[0]/physical[1],size[0]/size[1],rel_tol=.001),'actual positive physical geometry proportions')
   need(r['type']=={'integrated':{}} and integer(r['pointScale']) and r['pointScale']==3 and type(r['primary']) is bool,'actual integrated display type/scale/primary')
   need(r['backlightState'] in ('activeOn','off') and r['currentOrientation'] in ('rot0','rot90') and r['nativeOrientation']=='rot0','actual observed display state vocabulary')
   need(bounded_string(r['chromeIdentifier']),'actual chrome metadata');canonical_uuid(r['framebufferMaskIdentifier'])
   d=r['displayId'];u=canonical_uuid(r['uniqueId']);need(integer(d) and 0<d<2**31 and d not in ids and u not in unique,'distinct actual display numeric/unique identifiers')
   ids.add(d);unique.add(u)
   # Unique IDs are actual returned per-device data, never pinned literals;
   # report uses hashes while original unaltered JSON remains private.
   panels[n]=dict(name=n,displayId=d,uniqueIdSHA256=sha(u.encode()),nativeSize=size,bounds=bounds,physicalSize=physical,pointScale=r['pointScale'],primary=r['primary'],backlightState=r['backlightState'],currentOrientation=r['currentOrientation'],nativeOrientation=r['nativeOrientation'])
  need(set(panels)==set(PANELS) and sum(p['primary'] for p in panels.values())==1,'exact panels and one returned primary')
  return 'observed-v6-699.4-integrated-displays',dict(deviceSelfIdentifying=False,rawSHA256=row['json']['sha256'],backlightState=result['backlightState'],orientation=orient,panels=[panels[n] for n in ('LCD','LCD-1')],uniqueIdsDistinct=True)
 except (ValueError,RuntimeError,TypeError,KeyError,UnicodeError,ZeroDivisionError):return 'unknown-schema',None
def timing_observation(row):
 t=row.get('timing');fields(t,{'hostStartEpoch','hostEndEpoch','hostStartMonotonic','hostEndMonotonic'})
 need(all(finite(v) for v in t.values()) and 0<t['hostStartEpoch']<=t['hostEndEpoch'] and 0<=t['hostStartMonotonic']<=t['hostEndMonotonic'],'actual query timing bounds')
 return dict(label=row['label'],**t)
def once(s,a,b):need(s.count(a)==1,'exact V1 transform anchor');return s.replace(a,b,1)
def derive(raw):
 need(sha(raw)==OLD_SHA,'exact immutable V1 source')
 s=raw.decode();s=once(s,"KIND='"+OLD_KIND+"'","KIND='"+KIND+"'");s=once(s,"NAME = '"+OLD_NAME+"'","NAME = '"+NAME+"'") if "NAME = '"+OLD_NAME+"'" in s else once(s,"NAME='"+OLD_NAME+"'","NAME='"+NAME+"'")
 s=once(s,"detailsIdentity='not-issued',displaysIdentity='not-issued',","detailsIdentity='not-issued',detailsAfterIdentity='not-issued',displaysIdentity='not-issued',displaySchema='not-observed',displayAttribution='not-established',displayObservation=None,detailsBeforeEvidence=None,detailsAfterEvidence=None,queryTimings=[],displayBracketSeconds=None,")
 a="""  for leaf in ('details','displays'):
   report['stage']='coredevice-'+leaf
   row=driver.query(leaf,uid,30)
   p=outcome(row)
   # Even a nonzero result can leave a useful private error JSON. Never
   # use it for identity or advance to another target.
   if p.returncode!=0:
    report[leaf+'Identity']='command-failed';report['stage']=leaf+'-command-failed';break
   if row['jsonState']!='observed':
    report[leaf+'Identity']='json-unavailable';report['stage']=leaf+'-json-unavailable';break
   state=identity(m,row['json']['raw'],leaf,uid);report[leaf+'Identity']=state
   if state!='same-returned-uuid':
    report['stage']=leaf+'-schema-review-required' if state=='unknown-schema' else leaf+'-identity-mismatch';break
   if leaf=='displays':report['stage']='same-device-json-observed-schema-review-required'"""
 b="""  # One explicit owned UUID, one display query, and a distinct second
  # actual details result (not a retry or a cached result). No identity is
  # inferred from the non-self-identifying display response.
  for leaf in ('details','displays','details-after'):
   report['stage']='coredevice-'+leaf
   key='detailsAfterIdentity' if leaf=='details-after' else leaf+'Identity'
   row=driver.query(leaf,uid,30)
   timing=timing_observation(row)
   before=report['queryTimings']
   if before:
    need(before[-1]['hostEndMonotonic']<=timing['hostStartMonotonic'] and before[-1]['hostEndEpoch']<=timing['hostStartEpoch'],'actual ordered bracket query clocks')
   before.append(timing)
   p=outcome(row)
   if p.returncode!=0:
    report[key]='command-failed';report['stage']=leaf+'-command-failed';break
   if row['jsonState']!='observed':
    report[key]='json-unavailable';report['stage']=leaf+'-json-unavailable';break
   if leaf=='displays':
    state,observed=display_evidence(row);report['displaySchema']=state
    report['displaysIdentity']='not-self-identifying' if observed is not None else 'unknown-schema'
    report['displayObservation']=observed
    if observed is None:report['stage']='displays-schema-review-required';break
    report['stage']='display-schema-observed-attribution-pending'
   else:
    state,evidence=details_evidence(row,uid,NAME);report[key]=state
    report['detailsAfterEvidence' if leaf=='details-after' else 'detailsBeforeEvidence']=evidence
    if state!='same-returned-simulated-uuid':
     report['stage']=leaf+'-schema-review-required' if state=='unknown-schema' else leaf+'-identity-or-properties-rejected';break
    if leaf=='details-after':
     need(evidence==report['detailsBeforeEvidence'] and report['displayObservation'] is not None,'exact returned simulator identity bracket')
     report['displayAttribution']='bracketed-same-simulated-uuid-not-self-identifying'
     report['displayBracketSeconds']=report['queryTimings'][-1]['hostEndMonotonic']-report['queryTimings'][0]['hostStartMonotonic']
     report['stage']='bracketed-display-json-observed-schema-only'"""
 s=once(s,a,b)
 # Monotonic timings only around the already-issued queries and raw file
 # reads. No extra command, timeout extension or pose claim.
 s=once(s," fields={'label','argv','timeoutSeconds','status','code','stdout','stderr','jsonState','json'}"," fields={'label','argv','timeoutSeconds','status','code','stdout','stderr','jsonState','json'}\n if query:fields.add('timing')")
 s=once(s,"  need(row['jsonState'] in ('absent','invalid','observed'),'exact CoreDevice JSON file outcome')","  need(row['jsonState'] in ('absent','invalid','observed'),'exact CoreDevice JSON file outcome')\n  timing_observation(row)")
 s=once(s," def exchange(self,label,argv,timeout,path=None):\n  row=dict("," def exchange(self,label,argv,timeout,path=None):\n  timing=dict(hostStartEpoch=time.time(),hostStartMonotonic=time.monotonic()) if path is not None else None\n  row=dict(")
 s=once(s,"  valid_row(row,path is not None);self.emit(row);return row","  if timing is not None:\n   timing.update(hostEndMonotonic=time.monotonic(),hostEndEpoch=time.time());row['timing']=timing\n  valid_row(row,path is not None);self.emit(row);return row")
 s=once(s,"DEV+[leaf,'--device',uid,'--json-output',str(path)]","DEV+['details' if leaf=='details-after' else leaf,'--device',uid,'--json-output',str(path)]")
 s=once(s,"args[:-1]==DEV+[leaf,'--device',uid,'--json-output']","args[:-1]==DEV+['details' if leaf=='details-after' else leaf,'--device',uid,'--json-output']")
 a="return dict(classification='cleanup-unconfirmed-no-capability-proof' if report['deviceCreated'] and report['cleanupConfirmed'] is not True else report['stage'],observedStage=report['stage'],detailsIdentity=report['detailsIdentity'],displaysIdentity=report['displaysIdentity'],strictCleanup=report['cleanupConfirmed'] is True,mappingObserved=False,capabilityPass=False,productEvidence=False)"
 b="return dict(classification='cleanup-unconfirmed-no-capability-proof' if report['deviceCreated'] and report['cleanupConfirmed'] is not True else report['stage'],observedStage=report['stage'],detailsIdentity=report['detailsIdentity'],detailsAfterIdentity=report['detailsAfterIdentity'],displaysIdentity=report['displaysIdentity'],displaySchema=report['displaySchema'],observedDisplayAttribution=report['displayAttribution'],displayAttribution=report['displayAttribution'] if report['cleanupConfirmed'] is True else 'not-confirmed-cleanup',displayObservation=report['displayObservation'],displayBracketSeconds=report['displayBracketSeconds'],queryElapsedSeconds=[dict(label=t['label'],seconds=t['hostEndMonotonic']-t['hostStartMonotonic']) for t in report['queryTimings']],strictCleanup=report['cleanupConfirmed'] is True,mappingObserved=False,capabilityPass=False,productEvidence=False)"
 return once(s,a,b)
def previous(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref and re.fullmatch('[a-f0-9]{40}',ref),'exact checked-out source')
 for c,t in ((FREEZE,TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact V1 source/actual tree');git(repo,'merge-base','--is-ancestor',c,ref)
 folder=OLD.rsplit('/',1)[0];need(git(repo,'ls-tree','-r',ref,'--',folder)==git(repo,'ls-tree','-r',FREEZE,'--',folder),'exact immutable V1 package')
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and raw==git(repo,'show',ref+':'+OLD)==git(repo,'show',FREEZE+':'+OLD) and sha(raw)==OLD_SHA,'exact V1 source')
 return raw
def load(repo,ref):
 repo=Path(repo).resolve();raw=previous(repo,ref);text=derive(raw);m=types.ModuleType('coredevice_display_bracket_v2');m.__file__=str(repo/OLD);m.__dict__.update(details_evidence=details_evidence,display_evidence=display_evidence,timing_observation=timing_observation,time=time);exec(compile(text,m.__file__,'exec'),m.__dict__);return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077);m=load(a.repo,a.ref)
 if a.mode=='check':m.modules(a.repo,a.ref);print('DUO_COREDEVICE_DISPLAY_BRACKETED_V2_SOURCE_ONLY_OK')
 elif a.mode=='run':
  need(a.out is not None and os.environ.get('GITHUB_SHA')==a.ref and re.fullmatch('[1-9][0-9]*',os.environ.get('GITHUB_RUN_ID','')),'authorized exact native invocation required')
  m.run(a.repo,a.ref,a.out);raise SystemExit(2)
 else:print(m.canon(m.classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
