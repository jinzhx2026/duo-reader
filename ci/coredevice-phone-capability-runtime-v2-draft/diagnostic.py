"""Exact V1 ordinary phone capability with one narrowly admitted official 27.3 install."""
import hashlib,json,re,subprocess as sp
from pathlib import Path
V1_FOLDER='ci/coredevice-phone-capability-draft';V1_PATH=V1_FOLDER+'/diagnostic.py'
V1_FREEZE='b4c541907208512c46d2cf8b7443b64dff3ca5bd';V1_TREE='3accafd296e1d087ce3fc759d7706c20a07622d0'
V1_ACT='d601106a39f347e021070263860492222286c78d';V1_ACT_TREE='b637ce132643e19e6c95b2861361860477fd89c6'
V1_SHA='b6002d7a7b73677e0b1fffbe8563ae58e60c79d2ae3c5cb3d6083ecc296bf4a2'
V1_FILES={'README.md':'1c6706d51e626fdd8cf2f388886db1639fe961c40a4678a0ca79e2c6dc4c8807','diagnostic.py':V1_SHA,'pack_worker.py':'78fc48c00c802135ffba0c6b11b99f4cd1f3e3f5c0d02f2286ab75e0b7238675','receipt.py':'9657192ce29bd44d6e59c7b870d741640dbd619526bf1858870aa1a6c3e0af91','run.py':'914ab190a2f1e3288a9405f1c58a3e8bd6cdffe7b6b946f14f940010c177afdb','test_capability.py':'9e4dc61c63a581774bd19f3a00285d39c88e8dd07757c636bc945a071777af74'}
NEW_FOLDER='ci/coredevice-phone-capability-runtime-v2-draft';NEW_KIND='coredevice-phone-primary-capture-runtime-v2';NEW_VERSION='COREDEVICE-PHONE-CAP-2'
RT='com.apple.CoreSimulator.SimRuntime.iOS-27-3';MODEL_TYPE='com.apple.CoreSimulator.SimDeviceType.iPhone-17'
RT_LIST=['xcrun','simctl','list','runtimes','-j'];RT_INSTALL=['xcodebuild','-downloadPlatform','iOS','-buildVersion','27.3'];RT_TIMEOUT=540
def _need(ok,msg):
 if not ok:raise ValueError(msg)
def _sha(b):return hashlib.sha256(b).hexdigest()
def _git(r,*a):return sp.check_output(['git','--no-replace-objects','-C',str(r),*a],timeout=120)
def _one(s,a,b):
 _need(s.count(a)==1,'exact immutable V1 transform anchor');return s.replace(a,b)
def v1_provenance(repo,ref):
 repo=Path(repo).resolve();_need(_git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked-out V2 source')
 for c,t in ((V1_FREEZE,V1_TREE),(V1_ACT,V1_ACT_TREE)):
  _need(_git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact previous freeze/actual tree');_git(repo,'merge-base','--is-ancestor',c,ref)
 _need(_git(repo,'ls-tree','-r',ref,'--',V1_FOLDER)==_git(repo,'ls-tree','-r',V1_FREEZE,'--',V1_FOLDER),'exact immutable V1 package tree')
 _need(set(_git(repo,'ls-tree','-r','--name-only',ref,'--',V1_FOLDER).decode().splitlines())=={V1_FOLDER+'/'+n for n in V1_FILES},'exact previous package inventory')
 for n,h in V1_FILES.items():
  name=V1_FOLDER+'/'+n;p=repo/name;b=p.read_bytes()
  _need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and _sha(b)==h and b==_git(repo,'show',ref+':'+name)==_git(repo,'show',V1_FREEZE+':'+name),'exact previous source '+n)
 return (repo/V1_PATH).read_bytes()
def checked_runtime(rtm,data):
 # Unknown/malformed/conflicting evidence is never evidence of absence.
 _need(type(data) is dict and type(data.get('runtimes')) is list,'complete runtime inventory')
 seen=set();target=None
 for row in data['runtimes']:
  _need(type(row) is dict and type(row.get('identifier')) is str and bool(row['identifier']) and type(row.get('version')) is str and bool(row['version']) and type(row.get('buildversion')) is str and bool(row['buildversion']) and type(row.get('isAvailable')) is bool,'unknown runtime row')
  i=row['identifier'];_need(i not in seen,'duplicate runtime identity');seen.add(i)
  if i==RT:target=row
  else:_need(row['version']!='27.3' and not i.startswith(RT) and row.get('name')!='iOS 27.3','conflicting 27.3 runtime entry')
 state=rtm.runtime_state(data)
 _need(state in ('missing','unavailable','ready') and (state=='missing')==(target is None),'exact official runtime classifier')
 return state,target
def model_supported(row):
 records=row.get('supportedDeviceTypes')
 _need(type(records) is list and all(type(x) is dict and type(x.get('identifier')) is str and bool(x['identifier']) for x in records),'unknown runtime device support')
 ids=[x['identifier'] for x in records];_need(len(ids)==len(set(ids)) and ids.count(MODEL_TYPE)==1,'exact runtime ordinary phone model unsupported')
 return True
def runtime_admit(s,cmd,js,report):
 rtm=s.m.rt
 _need(rtm.LIST==RT_LIST and rtm.INSTALL==RT_INSTALL and rtm.TIMEOUT==RT_TIMEOUT,'exact historical official provision command')
 data=js('runtimes',list(RT_LIST),45);state,row=checked_runtime(rtm,data);report['runtimeInitialStatus']=state
 if state=='missing':
  report['runtimeInstallAttempted']=True
  cmd('runtime-install',list(RT_INSTALL),RT_TIMEOUT)
  data=js('runtimes-post-install',list(RT_LIST),45);state,row=checked_runtime(rtm,data);report['runtimePostStatus']=state
 else:
  _need(state=='ready','existing exact runtime unavailable; no install')
  report['runtimePostStatus']='not-needed'
 _need(state=='ready' and row is not None,'exact post-install iOS27.3/24C64 ready required')
 report['runtimeModelSupported']=model_supported(row);report['runtimeReady']=True
def derive(raw):
 _need(_sha(raw)==V1_SHA,'exact immutable V1 native source')
 s=raw.decode()
 s=_one(s,"FOLDER='ci/coredevice-phone-capability-draft';KIND='coredevice-phone-primary-capture-capability-v1';VERSION='COREDEVICE-PHONE-CAP-1'","FOLDER='"+NEW_FOLDER+"';KIND='"+NEW_KIND+"';VERSION='"+NEW_VERSION+"'")
 a="repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref and re.fullmatch('[a-f0-9]{40}',ref),'exact checked-out source')"
 s=_one(s,a,a+";v1_provenance(repo,ref)")
 s=_one(s,"recordingAttempted=False,readinessEstablished=False,cleanupConfirmed=None,detailsBefore=None","recordingAttempted=False,readinessEstablished=False,runtimeInitialStatus='unknown',runtimePostStatus='unknown',runtimeInstallAttempted=False,runtimeReady=False,runtimeModelSupported=False,cleanupConfirmed=None,detailsBefore=None")
 s=_one(s,"  runtime=js('runtimes',SIM+['list','runtimes','-j'],45);need(s.m.rt.runtime_state(runtime)=='ready','exact installed runtime required; no download')","  runtime_admit(s,cmd,js,r)")
 return s
# Exact immutable old capture, identity, cleanup, replay mechanics.
_repo=Path(__file__).resolve().parents[2]
_raw=v1_provenance(_repo,_git(_repo,'rev-parse','HEAD').decode().strip())
exec(compile(derive(_raw),str(_repo/V1_PATH),'exec'),globals())
