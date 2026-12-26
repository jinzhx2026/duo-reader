"""Dormant Share-only exact UUID cleanup and identical precompiled HEVC decoder."""
import hashlib,importlib.util,json,math,os,re,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(CI/'share-persistence-draft'),str(CI/'exact-uuid-cleanup-v2-draft')]
import persistence as p
import cleanup as c
EXPERIMENT='actual-share-txt-cold-cleanup-decoder-v1'
CASE='DuoReaderUITests/NativeShareTests/testFilesShareTXTAndRead'
PRE='d29d61f48bf4e1bffb66a03fb39465d4152e78f478ae38c4aad76324c892be81'
POST='845af48d8092f47d20a966770f5b27d586e22cd0cdd85e0da10d800c394ad948'
DECODER_SHA='8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5'
HELPER_SHA='26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710'
V2_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
CREATE='PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)\nexport PHONE_UDID'
OLD='''import json, os, sys
sys.path.insert(0, "ci/start-ab")
import ab
r={}
ab.cleanup_device(os.environ["PHONE_UDID"],r)
print("D09_CLEANUP",json.dumps(r,sort_keys=True),flush=True)
raise SystemExit(0 if r.get("cleanupConfirmed") is True else 1)'''
NEW='''import os, sys
sys.path.insert(0, "ci/share-native-resilience-draft")
import share_resilience
share_resilience.finish(os.environ["PHONE_UDID"])'''
OLD_DECODE='''python3 -I -B - <<'DECODE_HEVC'
import pathlib, subprocess, tempfile
with tempfile.TemporaryDirectory(prefix="share-d09-decoder-") as folder:
    decoder = pathlib.Path(folder) / "decode"
    subprocess.run(["xcrun", "swiftc", "-O", "ci/phone_decode.swift", "-o", str(decoder)],
                   check=True, timeout=120)
    with open("citation-proof/pts.txt", "xb") as out:
        subprocess.run([str(decoder)], stdout=out, check=True, timeout=420)
DECODE_HEVC
'''
COMPILE='python3 -I -B ci/share-native-resilience-draft/share_resilience.py decoder compile\n'
DECODE='python3 -I -B ci/share-native-resilience-draft/share_resilience.py decoder decode\n'
REGISTER='python3 -I -B ci/share-native-resilience-draft/share_resilience.py created "$PHONE_UDID"\n'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):p.need(ok,msg)
def once(s,a,b):need(s.count(a)==1,'exact runner anchor drift');return s.replace(a,b,1)
def emit():
    s=p.emit_run();need(sha(s.encode())==PRE,'exact prior Share/Open runner drift')
    s=once(s,'case "$route" in share|open) ;; *) exit 2;; esac','case "$route" in share) ;; *) exit 2;; esac')
    s=once(s,OLD,NEW)
    s=once(s,'trap cleanup EXIT\nargs=','trap cleanup EXIT\n'+REGISTER+'args=')
    s=once(s,CREATE,COMPILE+CREATE+'\nreadonly PHONE_UDID')
    s=once(s,OLD_DECODE,DECODE)
    need(sha(s.encode())==POST,'exact derived Share runner drift')
    return s

def helper():
    path=CI/'cancel-decoder-preflight-draft/decoder.py'
    need(path.resolve()==path and path.is_file() and sha(path.read_bytes())==HELPER_SHA,'exact compiled decoder helper drift')
    spec=importlib.util.spec_from_file_location('share_reviewed_decoder',path);d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
    need(d.SOURCE_SHA==DECODER_SHA and d.SOURCE==Path('ci/phone_decode.swift') and d.COMPILE_TIMEOUT==300 and d.DECODE_TIMEOUT==420,'identical HEVC decoder contract')
    return d
def decoder(mode):
    d=helper();root=Path.cwd().resolve();folder=d.folder_from_env()
    if mode=='compile':d.compile_decoder(root,folder)
    elif mode=='decode':d.decode_originals(root,folder)
    else:raise ValueError('invalid decoder action')
def created(udid):
    print('SHARE_CLEANUP_CREATED',json.dumps(dict(experiment=EXPERIMENT,uuid=c.identity(udid),runtime=c.RUNTIME),sort_keys=True),flush=True)
def finish(udid):
    need(sha((CI/'exact-uuid-cleanup-v2-draft/cleanup.py').read_bytes())==V2_SHA,'exact cleanup source drift')
    result=c.cleanup(udid)
    print('SHARE_CLEANUP_RESULT',json.dumps(dict(experiment=EXPERIMENT,uuid=c.identity(udid),runtime=c.RUNTIME,report=result),sort_keys=True),flush=True)
    print('D09_CLEANUP',json.dumps(dict(cleanupConfirmed=result['cleanupConfirmed'],exactUUIDEvidence=True),sort_keys=True),flush=True)
    raise SystemExit(0 if result['cleanupConfirmed'] is True else 1)
def validate(log,phone,toolchain):
    lines=log.splitlines()
    def unique(prefix,plain=False):
        rows=[(i,x[len(prefix):]) for i,x in enumerate(lines) if x.startswith(prefix)]
        need(len(rows)==1,'missing or duplicate '+prefix)
        i,raw=rows[0];return i,raw if plain else json.loads(raw,object_pairs_hook=c.pairs)
    exp,experiment=unique('PERSIST_EXPERIMENT ',True)
    begin,blank=unique('D09 DECODER_PREFLIGHT_BEGIN',True)
    compiled,db=unique('D09 DECODER_PREFLIGHT_OK ')
    create,created=unique('SHARE_CLEANUP_CREATED ')
    boot,boot_report=unique('D09_BOOT ')
    cold,cold_text=unique('PERSIST_COLD ',True)
    source,source_mark=unique('D09 source-bytes-confirmed ',True)
    decode,decoded=unique('D09 PREFLIGHT_DECODER_EXECUTED ')
    end,result=unique('SHARE_CLEANUP_RESULT ')
    legacy,old=unique('D09_CLEANUP ')
    gate,_=unique('D09 ORIGINAL SAMPLE GATE OK ')
    need(not any(x.startswith('D09 ORIGINAL SAMPLE GATE REJECTED') for x in lines),'strict original sample gate rejected')
    need(experiment==p.EXPERIMENT+' share '+p.TEST_SHA+' '+p.OBSERVERS['share'][1] and blank=='' and cold_text=='share no-reader-process','exact Share route evidence and decoder preflight marker')
    need(exp<begin<compiled<create<boot<cold<source<decode<end<legacy<gate,'actual Share decoder/cleanup/original chronology')
    need(type(db) is dict and set(db)=={'source_sha256','toolchain_sha256','binary_sha256'} and all(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) for v in db.values()),'decoder binding schema')
    need(db==decoded and db['source_sha256']==DECODER_SHA and db['toolchain_sha256']==sha(toolchain) and toolchain.decode().splitlines()==['Xcode 27.3','Build version 27C47','27.3'],'identical precompiled decoder/toolchain binding')
    identity=dict(experiment=EXPERIMENT,uuid=c.identity(phone['udid']),runtime=c.RUNTIME)
    need(phone['runtime']==c.RUNTIME and phone['case']==CASE and p.m.case('share','txt')==CASE,'wrong actual Share native case/device')
    need(created==identity and set(result)==set(identity)|{'report'} and all(result[k]==v for k,v in identity.items()),'fresh UUID/runtime/experiment drift')
    need(boot_report.get('stage')=='boot-freshness','actual boot freshness required')
    names=[x.get('step') for x in boot_report.get('bootSteps',[])]
    need(names in (['command','status','list','model','runtime','freshness'],['command','status','list','list-retry','model','runtime','freshness']),'actual boot sequence')
    for x in boot_report['bootSteps']:
        expected='timeout' if x['step']=='list' and 'list-retry' in names else 'ok';need(x.get('status')==expected or x['step']=='command' and x.get('status')=='nonzero','actual boot stage failed')
    want={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
    need(json.dumps(result['report'],sort_keys=True)==json.dumps(want,sort_keys=True),'strict cleanup not complete first-try success')
    need(old=={'cleanupConfirmed':True,'exactUUIDEvidence':True} and all(type(v) is bool for v in old.values()),'incorrect historic cleanup marker')
    return dict(identity,cleanup=result['report'],decoder=db,case=CASE,route='share')
def bound(log,phone,toolchain):
    r=validate(log,phone,toolchain)
    lines=log.splitlines();rows=[(i,x[len('SHARE_CAPTURE_BINDING '):]) for i,x in enumerate(lines) if x.startswith('SHARE_CAPTURE_BINDING ')]
    gate=[i for i,x in enumerate(lines) if x.startswith('D09 ORIGINAL SAMPLE GATE OK ')]
    need(len(rows)==len(gate)==1 and gate[0]<rows[0][0] and json.dumps(json.loads(rows[0][1],object_pairs_hook=c.pairs),sort_keys=True)==json.dumps(r,sort_keys=True),'missing or mismatched exact private capture binding')
    return r
def bind():
    proof=Path('citation-proof');log=p.d09.evidence_file(proof/'run.log',8<<20).decode(errors='replace')
    phone=p.d09.read_json(proof/'phone.json');tool=p.d09.evidence_file(proof/'toolchain.txt',1024)
    r=validate(log,phone,tool);need(not any(x.startswith('SHARE_CAPTURE_BINDING ') for x in log.splitlines()),'duplicate capture binding')
    print('SHARE_CAPTURE_BINDING',json.dumps(r,sort_keys=True),flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['emit-run']:sys.stdout.write(emit())
    elif len(sys.argv)==3 and sys.argv[1]=='created':created(sys.argv[2])
    elif len(sys.argv)==3 and sys.argv[1]=='decoder':decoder(sys.argv[2])
    elif sys.argv[1:]==['bind']:bind()
    else:raise SystemExit(2)
