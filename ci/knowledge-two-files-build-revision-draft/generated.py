"""K2-specific exact generated plist scope, not a D10 receipt or visual gate."""
import hashlib,json,math,os,stat,time,types,uuid
from pathlib import Path
PREVIOUS='ci/archive-live-generated-v5-draft/generated.py'
PREVIOUS_SHA='4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802'
FORMAT='K2-GENERATED-PLISTS-1'
PRE='generated-before.json';POST='generated-after.json'
STAGES={PRE:'post-xcodegen-before-build',POST:'post-xcodebuild'}
LIMIT=2<<20

def need(ok,why):
    if not ok:raise ValueError(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def load(repo):
    p=Path(repo).resolve()/PREVIOUS;need(p.resolve()==p and p.is_file(),'reviewed generated helper path')
    raw=p.read_bytes();need(sha(raw)==PREVIOUS_SHA,'reviewed generated helper drift')
    m=types.ModuleType('k2_reviewed_generated_primitives');m.__file__=str(p);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m

def source_scope(build,manifest,prep,g,generated):
    build=Path(build).resolve();rows=manifest['sourceSHA256'];need(manifest['case']==prep.CASE and manifest['trees']==prep.TREES,'prepared source identity')
    need(not set(rows)&set(g.EXPECTED),'unexpected formal generated paths')
    for name,digest in rows.items():
        path=build/name;need(path.is_relative_to(build) and path.resolve()==path,'prepared path drift '+name)
        st=path.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and sha(path.read_bytes())==digest,'prepared source drift '+name)
    if not generated:
        prep.check_manifest(build,manifest)
        return
    for directory in prep.TREES:
        root=build/directory;need(root.is_dir() and root.resolve()==root,'unexpected formal directory '+directory)
        expected={n for n in set(rows)|set(g.EXPECTED) if n.startswith(directory+'/')}
        expected_dirs={str(p) for n in expected for p in Path(n).parents if str(p).startswith(directory+'/')}
        found={str(p.relative_to(build)) for p in root.rglob('*') if not p.is_dir() or p.is_symlink()}
        dirs={str(p.relative_to(build)) for p in root.rglob('*') if p.is_dir() and not p.is_symlink()}
        need(found==expected and dirs==expected_dirs,'unexpected formal generated scope '+directory+' extra='+repr(sorted(found-expected)[:8])[:240]+' missing='+repr(sorted(expected-found)[:8])[:240])
    # Donor sources already individually hash-bound, exact direct file set.
    # Generated donor projects and build output are not formal app sources.
    for key in ('Donors/txt','Donors/epub'):
        root=build/key;need(root.is_dir() and root.resolve()==root,'unexpected donor directory '+key)
        expected={Path(n).name for n in rows if n.startswith(key+'/')}
        actual={p.name for p in root.iterdir() if not p.is_dir() or p.is_symlink()}
        need(actual==expected,'unexpected donor direct source '+key)

def event(row):
    need(type(row) is dict and set(row)=={'event','epoch','udid','name'} and row['event']=='device-created','K2 created event schema')
    name=row['name'];u=row['udid'];e=row['epoch']
    need(type(name) is str and name.startswith('DuoKnowledge-') and str(uuid.UUID(name.removeprefix('DuoKnowledge-')))==name.removeprefix('DuoKnowledge-') and type(u) is str and str(uuid.UUID(u)).upper()==u and type(e) in (int,float) and math.isfinite(e) and e>0,'K2 created event identity')
    return row

def actual_created(out,g):
    data=g.regular(out,'events.jsonl',256<<10);rows=data.decode().splitlines()
    need(len(rows)==1,'actual single created event required before recording')
    return event(json.loads(rows[0],object_pairs_hook=g.unique))

def verify(raw,name,source_sha,created,g,audit,prior=None):
    need(name in STAGES and type(raw) is bytes and 0<len(raw)<=LIMIT,'K2 generated stage bounds')
    d=json.loads(raw,object_pairs_hook=g.unique)
    keys={'version','stage','sourceManifestSHA256','projectSpecSHA256','created','stageEpoch','plists','pbx'}
    need(type(d) is dict and set(d)==keys and canonical(d)==raw and d['version']==FORMAT and d['stage']==STAGES[name] and d['sourceManifestSHA256']==source_sha and d['projectSpecSHA256']==g.SPEC,'K2 generated stage identity')
    need(event(d['created'])==event(created),'K2 generated created event mismatch')
    t=d['stageEpoch'];need(type(t) in (int,float) and math.isfinite(t) and t>=created['epoch'],'K2 generated stage timeline')
    need(type(d['plists']) is dict and set(d['plists'])==set(g.EXPECTED),'K2 exact generated plist inventory')
    for p in g.EXPECTED:g.plist_bytes(p,g.decode_blob(d['plists'][p],32768),audit)
    g.refs(g.decode_blob(d['pbx'],g.MAX_PBX))
    if prior is not None:
        need(name==POST and prior['stage']==STAGES[PRE] and d['plists']==prior['plists'] and d['created']==prior['created'] and t>=prior['stageEpoch'],'K2 generated pre/post drift')
    return d

def capture(repo,build,out,manifest,prep,name,prior=None):
    g=load(repo);audit=g.load_audit(repo);build=Path(build).resolve();out=Path(out).resolve()
    source_scope(build,manifest,prep,g,True)
    raw_manifest=g.regular(out,'source-manifest.json',2<<20)
    need(json.loads(raw_manifest,object_pairs_hook=g.unique)==manifest,'actual K2 prepared manifest drift')
    need(g.regular(build,'project.yml',1<<20) and sha(g.regular(build,'project.yml',1<<20))==g.SPEC,'exact K2 project specification')
    created=actual_created(out,g);pbx=g.regular(build,'DuoReader.xcodeproj/project.pbxproj',g.MAX_PBX);g.refs(pbx)
    plists={}
    for p in g.EXPECTED:
        raw=g.regular(build,p,32768);g.plist_bytes(p,raw,audit);plists[p]=g.blob(raw)
    raw=canonical(dict(version=FORMAT,stage=STAGES[name],sourceManifestSHA256=sha(raw_manifest),projectSpecSHA256=g.SPEC,created=created,stageEpoch=time.time(),plists=plists,pbx=g.blob(pbx)))
    value=verify(raw,name,sha(raw_manifest),created,g,audit,prior)
    need(g.regular(out,'source-manifest.json',2<<20)==raw_manifest and actual_created(out,g)==created,'K2 identity changed during audit')
    p=out/name;fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    return value

def replay(repo,out,rows):
    out=Path(out).resolve();g=load(repo);audit=g.load_audit(repo)
    raw_manifest=g.regular(out,'source-manifest.json',2<<20);created=event(rows[0]);source_sha=sha(raw_manifest)
    need(len(rows)>1 and rows[1]['event']=='record-request','K2 actual recorder lifecycle required')
    before_raw=g.regular(out,PRE,LIMIT);after_raw=g.regular(out,POST,LIMIT)
    b=verify(before_raw,PRE,source_sha,created,g,audit);a=verify(after_raw,POST,source_sha,created,g,audit,b)
    need(a['stageEpoch']<=rows[1]['epoch'],'K2 generated audit not before original recorder request')
    need(g.regular(out,PRE,LIMIT)==before_raw and g.regular(out,POST,LIMIT)==after_raw and g.regular(out,'source-manifest.json',2<<20)==raw_manifest,'K2 generated evidence changed during replay')
    return dict(scope='exact-generated-plist-source-audit',beforeSHA256=sha(before_raw),afterSHA256=sha(after_raw))
