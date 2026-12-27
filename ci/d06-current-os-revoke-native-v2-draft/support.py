"""Exact actual V1 helper adapter, new V2 receipt namespace only."""
import hashlib,subprocess as sp,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];PRIOR='ci/d06-current-os-revoke-native-draft';NEXT='ci/d06-current-os-revoke-native-v2-draft'
ACT='70c9938bfcc5ff219068bedd01dc14c4b28e79cb';AT='505a441ae441d9450c64762a3453e3aa9687652e'
FREEZE='83dd5c37bb1f2f880bc0d08688d04786336e34f0';TREE='9d3c258427dc09c80ec2b9d3fe31943949a0cc22';FIX='ci/d06-current-os-help-stream-draft/transform.py';FIX_SHA='a18e159ce8361569fd8b2b85e459de207d50920451251950861236b57b6e324e'
PRIOR_PINS={'support.py':'6c9693fbf716e4d03cb3ca151e86bc9a12140e51c2a665c2fe1cc2f9f93aaf1f','invoke.py':'b9cbc6a78ff9e9de678cf57232a4f3cd2b924f44af6d742d1bfe1b7d4ec8c4be','receipt.py':'e74ae9844e64aca83b9291db7e6ed956204e847c99ae0bb372e6ec302c63f2ec','transaction.py':'7b524eaa898b2ef230873514895f64fe03c00d2acf6698ff135cc6f03c12a2d8','replay.py':'7f675a270329da2833f027b6b8f6cc0d41212e44e9dc50d45fd9c8b6fe078d47','test_native.py':'07dc1376523deae785764f1e155bbbbcde8b57108f3b3a0edc49fadaabde9d8e'}
OLD_SCHEMA='D06-CURRENT-OS-REVOKE-STATE-1';NEW_SCHEMA='D06-CURRENT-OS-REVOKE-STATE-2'
def exact_source(path,h,ref):
 p=ROOT/path;raw=p.read_bytes();git=lambda *a:sp.check_output(['git','--no-replace-objects','-C',str(ROOT),*a],timeout=120)
 if not (p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and hashlib.sha256(raw).hexdigest()==h and raw==git('show',ref+':'+path)==git('show','HEAD:'+path)):raise ValueError('exact V2 predecessor input')
 return raw
for ref,tree in ((ACT,AT),(FREEZE,TREE)):
 def g(*a):return sp.check_output(['git','--no-replace-objects','-C',str(ROOT),*a],timeout=120)
 if g('rev-parse',ref+'^{tree}').decode().strip()!=tree:raise ValueError('exact V2 source freeze')
 g('merge-base','--is-ancestor',ref,'HEAD')
def old(name):return exact_source(PRIOR+'/'+name,PRIOR_PINS[name],ACT)
def once(raw,a,b):
 if raw.count(a)!=1:raise ValueError('exact V2 source anchor')
 return raw.replace(a,b)
def derived(name):
 raw=old(name)
 if name in ('transaction.py','replay.py'):
  m=types.ModuleType('exact_d06_help_fix');exec(compile(exact_source(FIX,FIX_SHA,FREEZE),FIX,'exec'),m.__dict__);raw=m.derive(name,raw)
  h={'transaction.py':'d46c057f8fcccb208dddb2b59934f8f96bb5996220d9feb4ef10c93410fce73d','replay.py':'ab4951cb18b8f32d6a6f3b7bdc7a1e1c73628142b3b1e7f0e8d03099b411e67e'}[name]
  if hashlib.sha256(raw).hexdigest()!=h:raise ValueError('exact V2 transformed help source')
 if name in ('invoke.py','replay.py'):raw=once(raw,OLD_SCHEMA.encode(),NEW_SCHEMA.encode())
 return raw
raw=once(old('support.py'),("DIR='"+PRIOR+"'").encode(),("DIR='"+NEXT+"'").encode())
raw=once(raw,b"PREFIX='DuoD06CurrentOS-'",b"PREFIX='DuoD06CurrentOSV2-'")
exec(compile(raw,__file__,'exec'),globals())
