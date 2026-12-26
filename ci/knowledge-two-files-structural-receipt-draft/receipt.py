"""K2 structural-only private stream contract; no native/age/CLI invocation."""
import hashlib,io,json,os,re,stat,subprocess as sp,sys,tarfile,tempfile,types,uuid
from pathlib import Path
VERSION='K2-STRUCTURAL-1';KIND='knowledge-two-files-structural';CASE='DuoReaderUITests/KnowledgeTwoFilesTests/testTwoFilesKnowledgeReturn'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
DIR='ci/knowledge-two-files-build-revision-draft'
PINS={'README.md':'a91941c98e9e0dfc2803d4d68f17edbc9c1bdae9304190f07e85caf30ba916cd', 'generated.py':'644e9f2c57b31af38cbe551d0af012a64df27027847e84c0fe3621815d53e712','revision.py':'7c229de1d897395a868e9727853da5febff6f7ae39cb8fc575e7652e7f5db8c9','test_revision.py':'995d903278f33b0747be3717548309952c809977a8af875eab84db452b3e949f'}
LIFECYCLE_SHA='71403cdfc0e681beae75eade42b83aa1ae45d61e9a3da4ed4562d9330af145cd'
TOP={'source-manifest.json':2<<20,'binary-pins.json':4<<20,'phone.json':4<<20,'summary.json':4<<20,'cleanup.json':4<<20,'displays.txt':256<<10,'events.jsonl':256<<10,'record.log':4<<20,'xctest.log':32<<20,'pts.txt':64<<20,'decoder.json':4<<20,'01-knowledge.mp4':1<<30,'generated-before.json':2<<20,'generated-after.json':2<<20}
MAX_STATE=96<<20;META=1<<20;BLOCK=512;CHUNK=1<<20
SCOPE='structural-original-state-generated-only';RESULT='structural-only';VISUAL='not-evaluated'

def need(ok,why):
    if not ok:raise ValueError(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def unique(rows):
    out={}
    for k,v in rows:need(k not in out,'duplicate receipt JSON');out[k]=v
    return out
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def obj(raw):return json.loads(raw,object_pairs_hook=unique)
def private(root):need(root.is_absolute() and root.resolve()==root and root.is_dir() and root.stat().st_mode&0o077==0,'private canonical directory required')
def stamp(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def check_ids(run,commit,udid):
    need(type(run) is str and re.fullmatch(r'[0-9]{1,20}',run) and type(commit) is str and re.fullmatch(r'[a-f0-9]{40}',commit),'exact receipt run/commit')
    need(type(udid) is str and str(uuid.UUID(udid)).upper()==udid,'canonical expected device UUID')
def modules(repo,commit):
    root=Path(repo).resolve();need(sp.check_output(['git','--no-replace-objects','-C',str(root),'rev-parse','HEAD'],text=True).strip()==commit,'wrong checked out source commit')
    loaded={};prior=sys.modules.get('generated')
    try:
        for name in ('generated.py','revision.py'):
            path=root/DIR/name;raw=path.read_bytes();need(path.resolve()==path and path.is_file() and sha(raw)==PINS[name],'exact revised K2 source drift '+name)
            m=types.ModuleType('k2_receipt_'+path.stem);m.__file__=str(path)
            if name=='generated.py':sys.modules['generated']=m
            exec(compile(raw,str(path),'exec'),m.__dict__);loaded[name]=m
        for name,digest in PINS.items():
            path=root/DIR/name
            need(path.resolve()==path and path.is_file() and sha(path.read_bytes())==digest,'exact frozen K2 source '+name)
            tracked=sp.check_output(['git','--no-replace-objects','-C',str(root),'show',commit+':'+DIR+'/'+name]);need(sha(tracked)==digest,'untracked K2 source '+name)
    finally:
        if prior is None:sys.modules.pop('generated',None)
        else:sys.modules['generated']=prior
    rev=loaded['revision.py'];need(rev.POST==LIFECYCLE_SHA,'wrong K2 revised lifecycle')
    return rev

def inventory(repo,rev):
    state,comp,_=rev.bound(repo);host=state.load_host(repo);specs=host.State(repo).specs
    originals=[sha(raw)+ext for raw,_,ext,_ in specs]
    need(len(originals)==2 and len(set(originals))==2,'K2 exact donor identities')
    allow={n:(limit,False) for n,limit in TOP.items()}
    allow['state-evidence/integration.json']=(state.MAX_META,False)
    for index,stage in enumerate(state.STAGES,1):
        prefix='state-evidence/%02d-%s/'%(index,stage)
        names=['request.bin','state.json','ack.bin','ack.json']
        if not stage.endswith('-export-confirmed'):
            names+=['catalog.bin','prefs.bin']+originals[:1 if stage=='txt-import-returned' else 2]
        for name in names:allow[prefix+name]=state.limits(name)
    need(len(state.STAGES)==13,'K2 exact checkpoint inventory')
    return allow

def header(name,size):
    item=tarfile.TarInfo(name);item.size=size;item.mode=0o600;item.mtime=0;item.uid=item.gid=0;item.uname=item.gname='';item.type=tarfile.REGTYPE
    return item.tobuf(format=tarfile.USTAR_FORMAT,encoding='ascii',errors='strict')
def padding(size):return (-size)%BLOCK
def read_exact(stream,n):
    data=bytearray()
    while len(data)<n:
        raw=stream.read(n-len(data));need(type(raw) is bytes and raw,'truncated private tar');data.extend(raw)
    return bytes(data)
def write_all(stream,raw):
    n=stream.write(raw);need(n==len(raw),'incomplete private stream write')
def desc(size,hashvalue):return dict(bytes=size,sha256=hashvalue)
def source_file(root,name,limit,empty,stream=None):
    path=root/name;need(path.is_relative_to(root) and path.resolve()==path,'unsafe private evidence path')
    # Verify all intermediate directories are private (including stage dirs).
    for parent in path.parents:
        if parent==root:break
        private(parent)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_mode&0o077==0 and (0 if empty else 1)<=a.st_size<=limit,'unsafe private evidence '+name)
        if stream is not None:write_all(stream,header(name,a.st_size))
        d=hashlib.sha256();count=0
        for raw in iter(lambda:f.read(CHUNK),b''):
            count+=len(raw);need(count<=a.st_size,'changed evidence '+name);d.update(raw)
            if stream is not None:write_all(stream,raw)
        need(count==a.st_size and stamp(a)==stamp(os.fstat(f.fileno()))==stamp(path.lstat()),'changed evidence '+name)
    if stream is not None and padding(count):write_all(stream,b'\0'*padding(count))
    return desc(count,d.hexdigest())
def small_member(stream,name,raw):
    need(0<len(raw)<=META,'receipt metadata limit');write_all(stream,header(name,len(raw)));write_all(stream,raw)
    if padding(len(raw)):write_all(stream,b'\0'*padding(len(raw)))
    return desc(len(raw),sha(raw))
def descriptors(out,allow,stream=None):
    # Exclude only the two known actual lifecycle diagnostics from transport;
    # any unexpected top-level entry, especially an explicit failure marker,
    # blocks a structural-only positive. Raw xcresult is not packed.
    expected=set(TOP)|{"state-evidence"};found={p.name for p in out.iterdir()}
    need(expected<=found<=expected|{"build.log","Phone.xcresult"},"unexpected or missing structural proof inventory")
    files={};state_total=0
    for name,(limit,empty) in sorted(allow.items()):
        files[name]=source_file(out,name,limit,empty,stream)
        if name.startswith('state-evidence/'):
            state_total+=files[name]['bytes'];need(state_total<=MAX_STATE,'checkpoint aggregate bound')
    return files

def report_value(result):
    need(type(result) is dict and result.get('scope')=='source-identity-event-and-original-sample-metadata-only' and result.get('checkpoints')==13 and result.get('nativeVisualAcceptance')==VISUAL and result.get('receipt')=='not-created','wrong original evaluator scope')
    state=result.get('stateSnapshotReplay');need(type(state) is dict and (state.get('checkpoints'),state.get('stateSnapshots'),state.get('prerequisiteSnapshots'),state.get('callbackEvents'),state.get('visual'))==(13,7,4,6,VISUAL),'incomplete K2 state replay')
    generated=result.get('generatedPlistAudit');need(type(generated) is dict and generated.get('scope')=='exact-generated-plist-source-audit','missing generated audit')
    return dict(version=VERSION,kind=KIND,scope=SCOPE,visualReview=VISUAL,result=RESULT,evaluator=result)
def metadata(run,commit,udid,files):
    return dict(version=VERSION,kind=KIND,case=CASE,run=run,commit=commit,udid=udid,result=RESULT,scope=SCOPE,visualReview=VISUAL,files=files)

def pack(repo,out,stream,*,run,commit,udid):
    """Future caller pipes to exact age recipient; never writes a plaintext tar."""
    check_ids(run,commit,udid);repo=Path(repo).resolve();out=Path(out).resolve();private(out)
    need(not out.is_relative_to(repo) and not repo.is_relative_to(out),'evidence disjoint from source')
    rev=modules(repo,commit);allow=inventory(repo,rev)
    # No failed/incomplete forensic receipt here: mandatory strict gate must
    # succeed once before streaming; exact bytes are rehashed afterward. Sender discards
    # any ciphertext on exception, no result can be labelled native pass.
    before=descriptors(out,allow);report=report_value(rev.evaluate(repo,out,commit=commit,expected_udid=udid))
    written=descriptors(out,allow,stream);need(written==before,'changed structural evidence during stream')
    need(descriptors(out,allow)==before,'structural evidence changed after stream')
    written['structural.json']=small_member(stream,'structural.json',canonical(report))
    manifest=metadata(run,commit,udid,written);small_member(stream,'manifest.json',canonical(manifest));write_all(stream,b'\0'*(2*BLOCK))
    return manifest

def receive(repo,stream,out,*,run,commit,udid):
    """Private strict extraction; caller owns verified ciphertext/age process."""
    check_ids(run,commit,udid);repo=Path(repo).resolve();out=Path(out).resolve();private(out);need(not list(out.iterdir()),'fresh private replay output required')
    need(not out.is_relative_to(repo) and not repo.is_relative_to(out),'replay disjoint from source')
    rev=modules(repo,commit);allow=inventory(repo,rev);expected=[*sorted(allow),'structural.json','manifest.json'];files={};state_total=0;report=manifest=None
    for name in expected:
        rawhead=read_exact(stream,BLOCK)
        # Compare raw canonical USTAR header; reject pax/longname/types,
        # path rewriting, hidden alternate headers and noncanonical metadata.
        item=tarfile.TarInfo.frombuf(rawhead,encoding='ascii',errors='strict');size=item.size
        limit,empty=allow.get(name,(META,False))
        need((0 if empty else 1)<=size<=limit and rawhead==header(name,size),'unexpected or unsafe structural tar member '+name)
        if name.startswith('state-evidence/'):
            state_total+=size;need(state_total<=MAX_STATE,'checkpoint aggregate bound')
        if name in ('structural.json','manifest.json'):
            raw=read_exact(stream,size);value=obj(raw);need(canonical(value)==raw,'noncanonical receipt metadata')
            if name=='structural.json':report=value;files[name]=desc(size,sha(raw))
            else:manifest=value
        else:
            path=out/name;need(path.is_relative_to(out) and path.resolve()==path,'unsafe replay path')
            for parent in reversed([p for p in path.parents if p!=out and p.is_relative_to(out)]):
                parent.mkdir(mode=0o700,exist_ok=True);private(parent)
            fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600);d=hashlib.sha256();remaining=size
            with os.fdopen(fd,'wb') as f:
                while remaining:
                    raw=read_exact(stream,min(remaining,CHUNK));write_all(f,raw);remaining-=len(raw);d.update(raw)
            files[name]=desc(size,d.hexdigest())
        if padding(size):need(read_exact(stream,padding(size))==b'\0'*padding(size),'noncanonical member padding')
    need(read_exact(stream,2*BLOCK)==b'\0'*(2*BLOCK) and stream.read(1)==b'','trailing or missing tar termination')
    need(manifest==metadata(run,commit,udid,files),'receipt manifest identity or hash mismatch')
    need(report_value(rev.evaluate(repo,out,commit=commit,expected_udid=udid))==report,'independent structural replay mismatch')
    need(descriptors(out,allow)=={k:v for k,v in files.items() if k!='structural.json'},'replay evidence changed')
    return dict(version=VERSION,kind=KIND,result=RESULT,scope=SCOPE,visualReview=VISUAL,semanticReplay='verified',manifest=manifest)
