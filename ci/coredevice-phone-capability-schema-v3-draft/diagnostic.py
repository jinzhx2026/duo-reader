"""V3 exact V2 ordinary phone, actual observed v6 phone orientation and native ID."""
import hashlib,subprocess as sp
from pathlib import Path
V3_PREV_FOLDER='ci/coredevice-phone-capability-runtime-v2-draft';V3_PREV_FREEZE='8d295cb83805a06a1823a984781165502069bf05';V3_PREV_TREE='ac21356596221ea38a2c86f3a2010defd3084e1f'
V3_PREV_ACT='4dd5adfe7eb78ade9a97adcf4f020a6500db8fcd';V3_PREV_ACT_TREE='710a9e50ffb015345306c7e9f9e04a6896102afc'
V3_PREV_PINS={'README.md':'8ba37eae166f64e58e8dbb74a2513d766e28aa9a846a5a879cc13040b6a862f0','diagnostic.py':'cdceb727244f297813599ca8f45657ffbf48dac209e47f80780083c6164d506f','test_capability.py':'5cd610f360e20e0ab5266f977b631718c7ebebe29dd3269a094e648469fdbba0','pack_worker.py':'78fc48c00c802135ffba0c6b11b99f4cd1f3e3f5c0d02f2286ab75e0b7238675','receipt.py':'9657192ce29bd44d6e59c7b870d741640dbd619526bf1858870aa1a6c3e0af91','run.py':'914ab190a2f1e3288a9405f1c58a3e8bd6cdffe7b6b946f14f940010c177afdb'}
V3_FOLDER='ci/coredevice-phone-capability-schema-v3-draft';V3_KIND='coredevice-phone-primary-capture-schema-v3';V3_VERSION='COREDEVICE-PHONE-CAP-3'
def v3_need(ok,msg):
 if not ok:raise ValueError(msg)
def v3_git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def v3_provenance(repo,ref):
 repo=Path(repo).resolve();v3_need(v3_git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked-out V3 source')
 for c,t in ((V3_PREV_FREEZE,V3_PREV_TREE),(V3_PREV_ACT,V3_PREV_ACT_TREE)):
  v3_need(v3_git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact prior V2 freeze/actual tree');v3_git(repo,'merge-base','--is-ancestor',c,ref)
 v3_need(set(v3_git(repo,'ls-tree','-r','--name-only',ref,'--',V3_PREV_FOLDER).decode().splitlines())=={V3_PREV_FOLDER+'/'+n for n in V3_PREV_PINS},'exact immutable V2 package')
 for n,h in V3_PREV_PINS.items():
  name=V3_PREV_FOLDER+'/'+n;p=repo/name;b=p.read_bytes()
  v3_need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and hashlib.sha256(b).hexdigest()==h and b==v3_git(repo,'show',ref+':'+name)==v3_git(repo,'show',V3_PREV_FREEZE+':'+name),'exact previous source '+n)
 return (repo/V3_PREV_FOLDER/'diagnostic.py').read_bytes()
def native_primary(mapping,n,size,v):
 # Native same-owned simctl map independently provides the LCD's unique
 # identifier, mask, Chrome and UI orientation. No external screen fallback.
 sections=re.split(r'(?m)^[ \t]*\((\d+)\) +([^\n:]+):[ \t]*$',mapping)
 rows=[(num,name.strip(),body) for num,name,body in zip(sections[1::3],sections[2::3],sections[3::3]) if re.search(r'(?m)^\s*Screen Type:\s*Integrated\s*$',body)]
 need(len(rows)==1 and rows[0][:2]==(n,'LCD') and n=='1' and size==PIXELS,'exact ordinary native integrated LCD')
 body=rows[0][2]
 def field(key):
  x=re.findall(r'(?m)^[ \t]*'+re.escape(key)+r':[ \t]*([^\n\r]+?)[ \t]*$',body)
  need(len(x)==1,'exact native LCD '+key);return x[0]
 need(field('Screen ID')==n and field('Name')=='LCD' and field('Device Name')=='primary' and field('Chrome ID')=='com.apple.dt.devicekit.chrome.phone11' and field('UI Orientation')=='Portrait' and field('Preferred UI Scale')=='3','exact native primary LCD metadata')
 return v.canonical_uuid(field('Unique ID')),v.canonical_uuid(field('Mask ID'))
def derive_v3(s):
 s=_one(s,"FOLDER='"+NEW_FOLDER+"';KIND='"+NEW_KIND+"';VERSION='"+NEW_VERSION+"'","FOLDER='"+V3_FOLDER+"';KIND='"+V3_KIND+"';VERSION='"+V3_VERSION+"'")
 s=_one(s,';v1_provenance(repo,ref)',';v1_provenance(repo,ref);v3_provenance(repo,ref)')
 # Exact observed phone report: unknown is retained, not normalized.
 # This transforms only the private phone projection, never Duo schema.
 anchor="v.PANELS={'LCD':PIXELS};exec(compile(s+'\\n'+s2,str(repo/V2),'exec'),v.__dict__)"
 s=_one(s,anchor,"s2=once(s2,\"orient['currentDeviceOrientation']=='portrait' and type(orient['currentDeviceOrientationLocked']) is bool\",\"orient['currentDeviceOrientation']=='unknown' and orient['currentDeviceOrientationLocked'] is False\");"+anchor)
 s=_one(s,"n,size=s.panel(native.stdout);need(size==PIXELS,'exact native ordinary phone geometry')","n,size=s.panel(native.stdout);need(size==PIXELS,'exact native ordinary phone geometry');native_unique,native_mask=native_primary(native.stdout,n,size,s.v)")
 s=_one(s,"need(sha(unique.encode())==p['uniqueIdSHA256'],'actual returned primary ID')","need(sha(unique.encode())==p['uniqueIdSHA256'] and unique==native_unique and s.v.canonical_uuid(raw['framebufferMaskIdentifier'])==native_mask and raw['chromeIdentifier']=='com.apple.dt.devicekit.chrome.phone11','actual returned native primary ID/mask/chrome agreement')")
 return s
_repo=Path(__file__).resolve().parents[2]
_v2raw=v3_provenance(_repo,v3_git(_repo,'rev-parse','HEAD').decode().strip())
_v2text=_v2raw.decode()
_marker="exec(compile(derive(_raw),str(_repo/V1_PATH),'exec'),globals())"
v3_need(_v2text.count(_marker)==1,'exact previous V2 adapter marker')
exec(compile(_v2text.replace(_marker,"exec(compile(derive_v3(derive(_raw)),str(_repo/V1_PATH),'exec'),globals())"),str(_repo/V3_PREV_FOLDER/'diagnostic.py'),'exec'),globals())
