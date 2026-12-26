"""Exact historical PDF coordinator with bounded, strict independent absence admission only."""
import hashlib,importlib.util,json,base64,math,os,re,subprocess as sp,sys,time,types
from pathlib import Path
CI=Path(__file__).resolve().parents[1];OLD=CI/'pdf-deadline-coordinator-draft/coordinator.py';OLD_SHA='006c04077894846ea35bc58e329740a0bb1775859f00cff9a860411d78104ffe'
V2=CI/'exact-uuid-cleanup-v2-draft/cleanup.py';V2_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
DERIVED_SHA='564e8e2ffa9d1f0bcb2245690c920ceb35e89bda126afa29735292fa13bd52eb';CASE='DuoReaderUITests/PDFDualRootTests/testTwoBooksRemainIndependent';RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
MARK='D09 PDF_DEADLINE_INDEPENDENT_ABSENCE_V2 ';RECORDED='D09 PDF_DEADLINE_INDEPENDENT_ABSENCE_V2_RECORDED '
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(path,digest):
    need(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1,'unsafe exact independent inventory source');raw=path.read_bytes();need(sha(raw)==digest,'exact independent inventory source drift');return raw
def module(path,digest,name):
    raw=pin(path,digest);m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
v2=module(V2,V2_SHA,'pdf_exact_inventory_v2')
def canonical(obj):return json.dumps(obj,sort_keys=True,allow_nan=False,separators=(',',':'))
class Inventory(dict):
    """Exact bounded native stdout retained independently from parsed mapping."""
    def __init__(self,raw):
        need(type(raw) is bytes and 0<len(raw)<=v2.OUTPUT_LIMIT,'bounded inventory bytes required')
        obj=json.loads(v2.decode(raw),object_pairs_hook=v2.pairs,parse_constant=v2.reject_constant);need(type(obj) is dict,'complete inventory object required')
        super().__init__(obj);self.raw=raw

def fresh_inventory():
    p=v2.bounded_run(['xcrun','simctl','list','devices','-j'],timeout=60,check=True,capture_output=True,text=True)
    v2.decode(p.stderr);return Inventory(p.stdout)

def clock(v):need(type(v) in (int,float) and math.isfinite(v) and v>=0,'invalid absence clock');return float(v)
def absence_packet(inventory,device,started,returned,validated,end):
    need(isinstance(inventory,Inventory),'raw bounded independent inventory required')
    raw=inventory.raw;parsed=Inventory(raw);need(canonical(parsed)==canonical(inventory),'actual raw inventory changed after parse')
    need(v2.inventory_state(raw,device) is None,'strict complete exact UUID absence unconfirmed')
    started,returned,validated,end=map(clock,(started,returned,validated,end))
    need(started<=returned<=validated<=end and end==started+60,'independent inventory completion outside admitted 60s')
    return dict(uuid=v2.identity(device),runtime=RUNTIME,started=started,returned=returned,validated=validated,cutoff=end,inventory_sha256=sha(raw),inventory_b64=base64.b64encode(raw).decode('ascii'))

def once(s,a,b):need(s.count(a)==1,'exact original coordinator anchor drift');return s.replace(a,b,1)
def derive(raw):
    need(sha(raw)==OLD_SHA,'historical coordinator drift');s=raw.decode()
    old='''    timeline.admit("cleanup",t,60)
    inventory=query()
    cleanup=a.helper(root).cleanup_state("created_registered",device,inventory,RUNTIME)
    require(cleanup is a.helper(root).Cleanup.ABSENCE_CONFIRMED,"independent exact UUID absence unconfirmed")
    append_log(root,"D09 PDF_DEADLINE_INDEPENDENT_ABSENCE_CONFIRMED")'''
    new='''    query_end,_=timeline.admit("cleanup",t,60)
    inventory=query()
    returned=a.clock(now())
    require(t<=returned<=query_end,"independent inventory query returned outside admitted 60s")
    require(isinstance(inventory,Inventory) and v2.inventory_state(inventory.raw,device) is None,"strict complete exact UUID absence unconfirmed")
    validated=a.clock(now())
    packet=absence_packet(inventory,device,t,returned,validated,query_end)
    cleanup=a.helper(root).cleanup_state("created_registered",device,inventory,RUNTIME)
    require(cleanup is a.helper(root).Cleanup.ABSENCE_CONFIRMED,"independent exact UUID absence unconfirmed")
    packet_raw=canonical(packet)
    append_log(root,MARK+packet_raw)
    recorded=a.clock(now());require(validated<=recorded<=query_end,"independent inventory record outside admitted 60s")
    append_log(root,"D09 PDF_DEADLINE_INDEPENDENT_ABSENCE_CONFIRMED")
    confirmed=a.clock(now());require(recorded<=confirmed<=query_end,"independent absence marker outside admitted 60s")
    append_log(root,RECORDED+canonical(dict(sha256=sha(packet_raw.encode()),recorded=recorded,confirmed=confirmed)))
    after=a.clock(now());require(confirmed<=after<=query_end,"independent inventory final record outside admitted 60s")'''
    s=once(s,old,new)
    # Keep previous native runner/strict gate/ledger unchanged. Replace only the
    # read-only independent inventory query default with bounded exact output.
    old_query='''    raw=sp.check_output(["xcrun","simctl","list","devices","-j"],timeout=60)
    require(0<len(raw)<=8<<20,"invalid fresh inventory size")
    return json.loads(raw,object_pairs_hook=unique_pairs)'''
    s=once(s,old_query,'    return bounded_fresh_inventory()')
    out=s.encode();need(sha(out)==DERIVED_SHA,'exact V2 coordinator postimage drift');return out

def coordinator():
    raw=derive(pin(OLD,OLD_SHA));m=types.ModuleType('pdf_inventory_v2_coordinator');m.__file__=str(OLD)
    m.__dict__.update(Inventory=Inventory,v2=v2,absence_packet=absence_packet,canonical=canonical,MARK=MARK,RECORDED=RECORDED,bounded_fresh_inventory=fresh_inventory)
    exec(compile(raw,str(OLD),'exec'),m.__dict__);return m
if __name__=='__main__':raise SystemExit(coordinator().main())
