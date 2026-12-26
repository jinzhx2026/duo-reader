"""Exact XcodeGen-generated source exceptions and independently replayable raw evidence."""
import base64,hashlib,json,math,os,plistlib,re,stat,sys,time,types,uuid
from pathlib import Path
FORMAT='D10-GENERATED-PLISTS-1'
SPEC='2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82'
AUDIT='ci/modular-compile-final-audit-draft/audit.py'
GATE='ci/modular-compile-gate-draft/gate.py'
PINS={AUDIT:'17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927',GATE:'032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4'}
EXPECTED={'Config/Reader.plist':(1998,'eb93629964ec94edc29b1df5ac8f8b66aa31548703eab5dc6b616599dd0fabb4'),
          'Config/Share.plist':(1475,'d467bbf928863876c990eb66d9fa4598846aad35137852ab3459ddd8e94e19a2')}
BEFORE='generated-before.json';AFTER='generated-after.json'
STAGES={BEFORE:'post-xcodegen-before-build',AFTER:'post-xcodebuild'}
MAX_PBX=1<<20;MAX_RECORD=2<<20
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def unique(rows):
    out={}
    for k,v in rows:need(k not in out,'duplicate generated evidence key');out[k]=v
    return out
def regular(root,path,limit):
    p=root/path
    need(root.is_absolute() and root.resolve()==root and p.resolve()==p and p.is_relative_to(root),'unsafe generated path '+str(path))
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,'unsafe generated file '+str(path))
        raw=f.read(limit+1);b=os.fstat(f.fileno())
    need(len(raw)==a.st_size==b.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mtime_ns,b.st_ctime_ns),'changed generated file '+str(path))
    z=p.lstat();need((a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns),'generated file path changed '+str(path))
    return raw
def load_audit(repo):
    repo=Path(repo).resolve()
    mods={}
    for name in (GATE,AUDIT):
        raw=regular(repo,name,2<<20);need(sha(raw)==PINS[name],'exact reviewed audit source drift '+name)
        mods[name]=(raw,types.ModuleType('d10_generated_'+Path(name).stem));mods[name][1].__file__=str(repo/name)
    raw,gate=mods[GATE];exec(compile(raw,gate.__file__,'exec'),gate.__dict__)
    old=sys.modules.get('gate');sys.modules['gate']=gate
    try:
        raw,audit=mods[AUDIT];exec(compile(raw,audit.__file__,'exec'),audit.__dict__)
    finally:
        if old is None:sys.modules.pop('gate',None)
        else:sys.modules['gate']=old
    need(audit.SPEC==SPEC and set(audit.EXPECTED)==set(EXPECTED),'reviewed generated spec drift')
    for path,value in audit.EXPECTED.items():
        raw=audit.canonical(value);need((len(raw),sha(raw))==EXPECTED[path],'reviewed generated semantics/raw drift '+path)
    return audit
def pbx_tokens(text):
    """OpenStep lexical token stream: skip comments, never search inside strings."""
    i=0;n=len(text)
    while i<n:
        if text[i].isspace():i+=1;continue
        if text.startswith('/*',i):
            end=text.find('*/',i+2);need(end>=0,'unterminated generated project comment');i=end+2;continue
        if text.startswith('//',i):
            end=text.find('\n',i+2);i=n if end<0 else end+1;continue
        if text[i] in '=;{}(),':yield ('punct',text[i]);i+=1;continue
        if text[i]=='"':
            i+=1;value=[]
            while i<n and text[i]!='"':
                if text[i]=='\\':
                    need(i+1<n,'unterminated generated project escape')
                    # Preserve escaped content literally; required paths/keys
                    # are plain ASCII and do not rely on escape equivalence.
                    value.append(text[i:i+2]);i+=2
                else:value.append(text[i]);i+=1
            need(i<n,'unterminated generated project string');i+=1
            yield ('value',''.join(value));continue
        start=i
        while i<n and not text[i].isspace() and text[i] not in '=;{}(),"':
            if text.startswith('/*',i) or text.startswith('//',i):break
            i+=1
        need(i>start,'invalid generated project token');yield ('value',text[start:i])
def refs(pbx):
    from collections import deque
    window=deque(maxlen=4);found=set()
    for token in pbx_tokens(pbx.decode('utf-8')):
        window.append(token)
        if len(window)==4 and window[0]==('value','INFOPLIST_FILE') and window[1]==('punct','=') and window[2][0]=='value' and window[3]==('punct',';'):
            found.add(window[2][1])
    for name in EXPECTED:need(name in found,'generated project missing plist ref '+name)
def plist_bytes(path,raw,audit=None):
    need(raw.startswith(b'<?xml'),'unexpected generated plist format '+path)
    if audit is not None:
        observed=plistlib.loads(raw,fmt=plistlib.FMT_XML,dict_type=audit.UniqueDict)
        want=audit.EXPECTED[path]
        need(audit.canonical(observed)==audit.canonical(want),'unexpected generated plist semantics '+path+'; '+repr(audit.semantic_differences(want,observed)[:12])[:320])
    need((len(raw),sha(raw))==EXPECTED[path],'unexpected generated plist raw hash '+path)
def blob(raw):return dict(bytes=len(raw),sha256=sha(raw),base64=base64.b64encode(raw).decode('ascii'))
def decode_blob(obj,limit):
    need(type(obj) is dict and set(obj)=={'bytes','sha256','base64'} and type(obj['bytes']) is int and 0<obj['bytes']<=limit and type(obj['sha256']) is str and re.fullmatch(r'[0-9a-f]{64}',obj['sha256']) and type(obj['base64']) is str and len(obj['base64'])==4*((obj['bytes']+2)//3),'generated blob schema')
    raw=base64.b64decode(obj['base64'],validate=True)
    need(blob(raw)==obj,'generated blob identity');return raw
def created_event(e):
    need(type(e) is dict and set(e)=={'event','udid','name','epoch'} and e['event']=='created' and
         type(e['udid']) is str and str(uuid.UUID(e['udid'])).upper()==e['udid'] and
         type(e['name']) is str and e['name'].startswith('DuoArchive-') and str(uuid.UUID(e['name'].removeprefix('DuoArchive-')))==e['name'].removeprefix('DuoArchive-') and
         type(e['epoch']) in (int,float) and math.isfinite(e['epoch']),'generated created event identity')
    return e
def validate(raw,name,source_sha,prior=None,audit=None):
    need(name in STAGES and type(raw) is bytes and 0<len(raw)<=MAX_RECORD and type(source_sha) is str and re.fullmatch(r'[0-9a-f]{64}',source_sha),'generated stage binding')
    d=json.loads(raw,object_pairs_hook=unique)
    need(type(d) is dict and canonical(d)==raw and set(d)=={'version','stage','sourceManifestSHA256','projectSpecSHA256','plists','pbx','created','stageEpoch'} and
         d['version']==FORMAT and d['stage']==STAGES[name] and d['sourceManifestSHA256']==source_sha and d['projectSpecSHA256']==SPEC,'generated audit identity')
    created=created_event(d['created'])
    need(type(d['stageEpoch']) in (int,float) and math.isfinite(d['stageEpoch']) and d['stageEpoch']>=created['epoch'],'generated audit epoch')
    need(type(d['plists']) is dict and set(d['plists'])==set(EXPECTED),'generated exact two plist inventory')
    for path in EXPECTED:plist_bytes(path,decode_blob(d['plists'][path],32768),audit)
    refs(decode_blob(d['pbx'],MAX_PBX))
    if prior is not None:
        need(name==AFTER and prior['stage']==STAGES[BEFORE] and prior['sourceManifestSHA256']==source_sha and d['plists']==prior['plists'] and d['created']==prior['created'] and d['stageEpoch']>=prior['stageEpoch'],'generated plist/session changed during build')
    return d
def capture(repo,build,name,source_sha,created,prior=None):
    build=Path(build).resolve();audit=load_audit(repo)
    need(sha(regular(build,'project.yml',1<<20))==SPEC,'exact generated project spec drift')
    pbx=regular(build,'DuoReader.xcodeproj/project.pbxproj',MAX_PBX);refs(pbx)
    plists={}
    for path in EXPECTED:
        raw=regular(build,path,32768);plist_bytes(path,raw,audit);plists[path]=blob(raw)
    d=dict(version=FORMAT,stage=STAGES[name],sourceManifestSHA256=source_sha,projectSpecSHA256=SPEC,plists=plists,pbx=blob(pbx),created=created_event(created),stageEpoch=time.time())
    raw=canonical(d);validate(raw,name,source_sha,prior,audit);return raw,d
