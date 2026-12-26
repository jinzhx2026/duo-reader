"""Dormant distinct A03-GEO-1 stream sealer and private offline receiver."""
import argparse,hashlib,importlib.util,io,json,math,os,pathlib,re,stat,subprocess as sp,sys,tarfile,tempfile,zipfile
CI=pathlib.Path(__file__).resolve().parents[1]
VERSION='A03-GEO-1'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
EXPERIMENT='actual-a03-rtl-geometry-v1';GENERATED='7348890820a1c117a8c2a39a6497f941e0c4b4a2b0d2482b1129c452c082ddde'
CLIPS=('01-ltr','02-rtl')
CASES={'phone':'DuoReaderUITests/A03GeometryTests/testAsymmetricPhoneLTRAndRTL','fold':'DuoReaderUITests/A03GeometryTests/testAsymmetricFoldLTRAndRTLNotes'}
MIB=1<<20;MAX_TOTAL=4*1024*MIB;MAX_MANIFEST=64<<10
LIMITS={**{n+'.mp4':1024*MIB for n in CLIPS},'run.log':8*MIB,'toolchain.txt':1024,'phone.json':4096,'displays.txt':256<<10,'clips.jsonl':128<<10,'checks.json':16<<10,'summary.json':2*MIB,'pts.txt':4*MIB}
ALLOWED=set(LIMITS)
PINS={'a03-geometry-host-draft/capture.py':'88d5f850d8dca809e115d6fc2c7e1ebc94d79128a3df7848f9d8abce2d54277e','receipt/verify.py':'3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1','d09_original_gate.py':'fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a','d09/d09.py':'af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22','original_sample_table.py':'85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5','a03-geometry-native-draft/A03GeometryTests.swift':'2d4075edaba86d10ff7b4a6577444df5416ee94ecb4405f0d909c008789db16e','record_phone_layout.py':'66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9'}
class ReceiptError(ValueError):pass
def need(ok,msg):
    if not ok:raise ReceiptError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pairs(items):
    x={}
    for k,v in items:
        need(k not in x,'duplicate JSON key');x[k]=v
    return x
def parse(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ReceiptError('nonfinite JSON')))
def canonical(obj):return json.dumps(obj,sort_keys=True,allow_nan=False,separators=(',',':'))
def same(a,b):return canonical(a)==canonical(b)
def identity(mode,run,commit):
    need(mode in CASES and isinstance(run,str) and re.fullmatch(r'[0-9]{1,20}',run) and isinstance(commit,str) and re.fullmatch(r'[0-9a-f]{40}',commit),'invalid exact receipt identity')
    return dict(version=VERSION,run=run,commit=commit,case=CASES[mode],experiment=EXPERIMENT,generatedTest=GENERATED)
def load(name,path):
    file=CI/path;need(file.is_file() and not file.is_symlink() and sha(file.read_bytes())==PINS[path],'reviewed dependency drift')
    spec=importlib.util.spec_from_file_location(name,file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def native_modules():
    for path,digest in PINS.items():
        file=CI/path;need(file.is_file() and not file.is_symlink() and sha(file.read_bytes())==digest,'reviewed dependency drift '+path)
    cap=load('isolated_a03_capture','a03-geometry-host-draft/capture.py');d09,_,_,old=cap.modules()
    need(cap.CASES==CASES and cap.CLIPS==CLIPS and cap.EXPERIMENT==EXPERIMENT and cap.GENERATED_SHA==GENERATED,'host admission identity drift')
    return cap,d09,old

def native_binding(root,mode):
    """Recompute actual unchanged sample gate and strict A03 binding; no write."""
    cap,d09,old=native_modules();root=pathlib.Path(root);case=CASES[mode]
    need(d09.absent(root/'manifest.json'),'historical manifest may not be relabelled')
    log=d09.evidence_file(root/'run.log',LIMITS['run.log']).decode('utf-8','strict');lines=log.splitlines()
    def unique(prefix):
        rows=[(i,x[len(prefix):]) for i,x in enumerate(lines) if x.startswith(prefix)]
        need(len(rows)==1,'missing or duplicate '+prefix);return rows[0]
    exp_i,exp=unique('A03_CAPTURE_EXPERIMENT ')
    need(exp==EXPERIMENT+' '+GENERATED and sha(cap.generate((cap.DRAFT/'A03GeometryTests.swift').read_text()).encode())==GENERATED,'generated test mismatch')
    create_i,created=unique('A03_CREATED ');boot_i,boot=unique('A03_BOOT ');case_i,actual=unique('A03_CAPTURE_CASE ');cleanup_i,closed=unique('A03_CLEANUP ');gate_i,gate=unique('A03 ORIGINAL SAMPLE GATE OK ')
    need(actual==case and exp_i<create_i<boot_i<case_i<cleanup_i<gate_i,'actual stage chronology/case')
    need(not any(x.startswith('A03 ORIGINAL SAMPLE GATE REJECTED') for x in lines),'native original gate rejected')
    for i,line in enumerate(lines):
        if line.startswith('A03_CAPTURE_ARM '):need(case_i<i<cleanup_i,'arm outside actual case')
    arms=cap.arm_rows(log,case)
    events=[parse(x) for x in d09.evidence_file(root/'clips.jsonl',LIMITS['clips.jsonl']).decode().splitlines()]
    selected=[(e['clip'],'start' if e['phase']=='request' else 'end',e['runner']) for e in events if e['phase'] in ('request','result')]
    need(arms==selected,'arm/recorder mismatch')
    created,boot,closed,gate=map(parse,(created,boot,closed,gate))
    need(boot.get('stage')=='boot-freshness','actual boot freshness missing')
    steps=boot.get('bootSteps',[]);names=[x.get('step') for x in steps]
    need(names in (['command','status','list','model','runtime','freshness'],['command','status','list','list-retry','model','runtime','freshness']),'actual boot stages missing')
    for step in steps:
        want='timeout' if step['step']=='list' and 'list-retry' in names else 'ok'
        need(step.get('status')==want or step['step']=='command' and step.get('status')=='nonzero','failed actual boot step')
    phone=d09.read_json(root/'phone.json',LIMITS['phone.json'])
    uid=dict(uuid=phone['udid'].lower(),runtime=phone['runtime'],experiment=EXPERIMENT)
    need(same(created,uid) and set(closed)==set(uid)|{'report'} and all(closed[k]==v for k,v in uid.items()),'fresh native UUID mismatch')
    report={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
    need(same(closed['report'],report),'strict native cleanup failed')
    checks=dict(experiment=EXPERIMENT,case=case,syntheticGeometry=True,sensorEvidence=False,filesIngressEvidence=False,strictCleanup=True)
    need(same(d09.read_json(root/'checks.json',LIMITS['checks.json']),checks),'wrong actual admission checks')
    # New adapter process only; historical verifier source and allowed kinds stay untouched.
    old.CASES=set(CASES.values());old.CLIPS=CLIPS;old.MEMBERS=ALLOWED
    recomputed=old.verify(root,case=case)
    need(recomputed['mode']=='pre-seal' and same(gate,dict(experiment=EXPERIMENT,case=case,originals=recomputed['originals'])),'strict original sample gate/marker mismatch')
    return dict(uuid=uid['uuid'],runtime=uid['runtime'],arms=[dict(clip=a,phase=b,epoch=t) for a,b,t in arms],originals=recomputed['originals'],syntheticGeometry=True,sensorEvidence=False,filesIngressEvidence=False,strictCleanup=True)

def hash_stream(stream,limit,target=None):
    h=hashlib.sha256();count=0
    while True:
        b=stream.read(MIB)
        if not b:break
        count+=len(b);need(count<=limit,'member bound');h.update(b)
        if target is not None:target.write(b)
    return dict(bytes=count,sha256=h.hexdigest())
def open_member(fd,name):
    f=os.fdopen(os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd),'rb')
    try:
        st=os.fstat(f.fileno());need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=LIMITS[name],'unsafe evidence member')
        return f,st
    except BaseException:f.close();raise
def stable(a,b):return (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns,b.st_ctime_ns)
def inventory(fd):
    files={}
    for name in sorted(ALLOWED):
        try:f,st=open_member(fd,name)
        except FileNotFoundError:continue
        with f:
            if not st.st_size:continue
            item=hash_stream(f,LIMITS[name]);need(item['bytes']==st.st_size and stable(st,os.fstat(f.fileno())),'member changed during hash');files[name]=item
    return files

def pack(root,stream,result,mode,run,commit):
    ident=identity(mode,run,commit);need(result in ('pass','fail'),'invalid result')
    root=pathlib.Path(root);fd=os.open(root,os.O_RDONLY|os.O_NOFOLLOW|os.O_DIRECTORY)
    try:
        st=os.fstat(fd);need(st.st_uid==os.getuid() and not st.st_mode&0o077,'proof root must be private')
        files=inventory(fd);missing=sorted(ALLOWED-set(files));need(files and (result=='fail' or not missing),'missing pass member')
        native=native_binding(root,mode) if result=='pass' else None
        need(inventory(fd)==files,'proof changed across native binding')
        manifest=dict(ident,result=result,files=files,missing=missing,native=native)
        raw=canonical(manifest).encode();need(len(raw)<=MAX_MANIFEST,'manifest size bound')
        with tarfile.open(fileobj=stream,mode='w|') as tar:
            for name,item in sorted(files.items()):
                f,st=open_member(fd,name)
                with f:
                    need(hash_stream(f,LIMITS[name])==item and stable(st,os.fstat(f.fileno())),'member drift before pack')
                    f.seek(0);entry=tarfile.TarInfo(name);entry.size=item['bytes'];tar.addfile(entry,f)
                    need(stable(st,os.fstat(f.fileno())),'member changed during pack')
            entry=tarfile.TarInfo('manifest.json');entry.size=len(raw);tar.addfile(entry,io.BytesIO(raw))
    finally:os.close(fd)

def check_bundle(stream,mode,run,commit):
    ident=identity(mode,run,commit);files={};seen=set();manifest=None;total=0
    # Dedicated private replay scratch only, never an output path or repository.
    with tempfile.TemporaryDirectory(prefix='a03-private-replay-') as folder:
        root=pathlib.Path(folder)
        offset=0
        with tarfile.open(fileobj=stream,mode='r|') as tar:
            for entry in tar:
                name=entry.name;need(name in ALLOWED or name=='manifest.json','unexpected A03 TAR entry')
                need(name not in seen and entry.type==tarfile.REGTYPE and not entry.linkname and not entry.pax_headers and not entry.sparse,'duplicate or unsafe TAR entry');seen.add(name)
                need(entry.offset==offset and entry.offset_data==offset+512,'unexpected TAR metadata/header')
                offset+=512+((entry.size+511)//512)*512
                limit=MAX_MANIFEST if name=='manifest.json' else LIMITS[name]
                need(0<entry.size<=limit,'member size bound');total+=entry.size;need(total<=MAX_TOTAL,'total size bound')
                f=tar.extractfile(entry);need(f is not None,'unreadable member')
                if name=='manifest.json':
                    raw=f.read(MAX_MANIFEST+1);need(len(raw)==entry.size,'truncated manifest');manifest=parse(raw)
                else:
                    with (root/name).open('xb') as target:item=hash_stream(f,limit,target)
                    need(item['bytes']==entry.size,'truncated member');files[name]=item
        # Our bounded sealer emits canonical 512-byte headers and 10240-byte
        # records. Reject concatenated archives or hidden nonzero trailing data.
        expected=((offset+1024+10239)//10240)*10240
        stream.seek(offset)
        trailer=stream.read(expected-offset+1)
        need(len(trailer)==expected-offset and not any(trailer),'unexpected TAR trailing data')
        need(isinstance(manifest,dict) and files,'missing evidence/manifest')
        need(set(manifest)==set(ident)|{'result','files','missing','native'} and all(manifest[k]==v for k,v in ident.items()),'A03 manifest identity mismatch')
        need(manifest['result'] in ('pass','fail'),'bad outcome')
        missing=manifest['missing'];need(isinstance(missing,list) and missing==sorted(ALLOWED-set(files)),'invalid exact coverage')
        need(same(manifest['files'],files),'manifest member hash mismatch')
        if manifest['result']=='pass':
            need(not missing and same(manifest['native'],native_binding(root,mode)),'native pass binding mismatch')
        else:need(manifest['native'] is None,'failure must not carry native pass binding')
        return manifest['result']

def verify_zip(path,zip_sha,cipher_sha,mode,run,commit,identity_path,age):
    identity(mode,run,commit)
    old=load('isolated_receipt_zip','receipt/verify.py')
    with tempfile.TemporaryFile(buffering=0) as cipher,tempfile.TemporaryFile(buffering=0) as plain:
        old.validate_zip(path,zip_sha,cipher_sha,'object.age',cipher)
        p=sp.run([age,'--decrypt','-i',str(identity_path)],stdin=cipher,stdout=plain,stderr=sp.DEVNULL,timeout=180)
        need(p.returncode==0 and 0<plain.tell()<=MAX_TOTAL,'authentication/plaintext bound failed')
        plain.seek(0);return check_bundle(plain,mode,run,commit)

def main():
    a=argparse.ArgumentParser(description=__doc__);sub=a.add_subparsers(dest='action',required=True)
    for name in ('pack','verify'):
        p=sub.add_parser(name);p.add_argument('--mode',choices=CASES,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True)
        if name=='pack':p.add_argument('--proof',type=pathlib.Path,default=pathlib.Path('citation-proof'));p.add_argument('--result',choices=('pass','fail'),required=True)
        else:
            p.add_argument('archive');p.add_argument('--zip-sha',required=True);p.add_argument('--cipher-sha',required=True);p.add_argument('--identity',required=True);p.add_argument('--age',default='age')
    x=a.parse_args()
    try:
        if x.action=='pack':
            need(os.environ.get('GITHUB_RUN_ID')==x.run and os.environ.get('GITHUB_SHA')==x.commit and sp.check_output(['git','rev-parse','HEAD'],text=True,timeout=15).strip()==x.commit,'actual run/checkout identity not bound')
            pack(x.proof,sys.stdout.buffer,x.result,x.mode,x.run,x.commit)
        else:print('PRIVATE A03 RECEIPT VERIFIED',verify_zip(x.archive,x.zip_sha,x.cipher_sha,x.mode,x.run,x.commit,x.identity,x.age))
    except (ValueError,RuntimeError,OSError,TypeError,KeyError,EOFError,IndexError,AttributeError,tarfile.TarError,zipfile.BadZipFile,sp.SubprocessError):
        print('PRIVATE A03 RECEIPT REJECTED',file=sys.stderr);return 1
    return 0
if __name__=='__main__':raise SystemExit(main())
