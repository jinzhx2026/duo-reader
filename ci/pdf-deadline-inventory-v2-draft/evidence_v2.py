"""Independent private actual inventory/old cooperative ledger replay; no native query or sample rerun."""
import base64,json,re,sys,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import coordinator_v2 as c
OLD=c.CI/'pdf-deadline-coordinator-draft/evidence.py';OLD_SHA='f5267ec49ceb8cd002f986abc640fd2122e3540e3333dc5e92c164bd1b0d5b75'
def need(ok,msg):c.need(ok,msg)
def verify(root):
    raw=c.pin(OLD,OLD_SHA);c.pin(c.OLD,c.OLD_SHA);m=types.ModuleType('pdf_original_cooperative_evidence');m.__file__=str(OLD);exec(compile(raw,str(OLD),'exec'),m.__dict__);need(m.verify(root),'historical ledger binder failed')
    old=m.c;a,p=old.modules(root);d=p.helper(root);log=d.regular(root/old.LOG,8<<20).decode('utf8','strict')
    def one(prefix):
        rows=[(i,x[len(prefix):]) for i,x in enumerate(log.splitlines()) if x.startswith(prefix)];need(len(rows)==1,'missing/duplicate exact absence evidence '+prefix);return rows[0]
    packet_i,raw_packet=one(c.MARK);absence_i,blank=one('D09 PDF_DEADLINE_INDEPENDENT_ABSENCE_CONFIRMED');recorded_i,raw_recorded=one(c.RECORDED)
    strict_i,_=one('D09 ORIGINAL SAMPLE GATE OK ');ledger_i,encoded=one('D09 PDF_DEADLINE_LEDGER ')
    need(blank=='' and packet_i<absence_i<recorded_i<strict_i<ledger_i,'independent inventory/strict marker order')
    packet=json.loads(raw_packet,object_pairs_hook=c.v2.pairs,parse_constant=c.v2.reject_constant);recorded=json.loads(raw_recorded,object_pairs_hook=c.v2.pairs,parse_constant=c.v2.reject_constant)
    need(type(packet) is dict and set(packet)=={'uuid','runtime','started','returned','validated','cutoff','inventory_sha256','inventory_b64'} and raw_packet==c.canonical(packet),'exact independent inventory packet schema')
    need(type(recorded) is dict and set(recorded)=={'sha256','recorded','confirmed'} and raw_recorded==c.canonical(recorded) and recorded['sha256']==c.sha(raw_packet.encode()),'exact recorded absence binding')
    actual=base64.b64decode(packet['inventory_b64'],validate=True);inventory=c.Inventory(actual)
    need(c.sha(actual)==packet['inventory_sha256'],'actual inventory digest mismatch')
    data=base64.b64decode(encoded,validate=True);rows=[json.loads(x,object_pairs_hook=a.unique_pairs) for x in data.decode().splitlines()]
    timeline,index,uid,denied,clean,last=a.replay(root,rows)
    need(clean and not denied and index==len(a.PHASES) and packet['uuid']==c.v2.identity(uid) and packet['runtime']==c.RUNTIME,'same actual registered UUID/runtime')
    expected=c.absence_packet(inventory,uid,packet['started'],packet['returned'],packet['validated'],packet['cutoff']);need(c.canonical(expected)==raw_packet,'strict complete inventory replay mismatch')
    cleanup=[x['now'] for x in rows if x['kind']=='cleanup_attempt'];admitted=[x['now'] for x in rows if x['kind']=='admitted' and x.get('phase')=='strict']
    r,confirmed=c.clock(recorded['recorded']),c.clock(recorded['confirmed'])
    need(len(cleanup)==len(admitted)==1 and cleanup[0]<=packet['started']<=packet['returned']<=packet['validated']<=r<=confirmed<=packet['cutoff']<=timeline.cleanup_end and confirmed<=admitted[0],'actual inventory allowance/strict chronology mismatch')
    return True
if __name__=='__main__':verify(Path.cwd())
