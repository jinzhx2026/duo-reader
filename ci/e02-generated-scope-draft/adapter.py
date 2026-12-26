"""E02 exact generated scope and native filelist adjunct; original UI/record/sample gates unchanged."""
import argparse,base64,hashlib,importlib.util,json,os,re,subprocess as sp,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;CI=HERE.parent;ROOT=CI.parent
HOST=CI/'e02-continuous-host-draft';OUT=Path('citation-proof');VERSION='E02-CANVAS-2'
PINS={'e02-continuous-host-draft/host.py':'bfaeee7c0e44bbaa56adbc49752c59c3aab040b4fe10fc9238a1aadde1e530bc','e02-continuous-host-draft/receipt.py':'4e1972f17b1f4bfd32f5e01ab62713b1e1affd08b7daf13b14aba06c04d42568','e02-continuous-host-draft/run.sh':'9b9852d4de552ae092f848fd28b5e447dea44eecc651472a0154c468d663adfd','e02-continuous-host-draft/seal.sh':'c2440cdd78ca5e875fb1e05f33ad17cd13b4d431d8cfe1d1e3597d03e0c90df5','archive-live-generated-v5-draft/generated.py':'4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802','strict-swift-filelist-draft/filelist.py':'920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d','combined35-compile-draft/manifest.json':'5cb0ba4cec2546ba3c44471f2588cb10f8329af4e5c445fe1ef2e8c49f9af261'}
LIMIT=8<<20;BUILD='e02-build-binding.json';BP='DuoReader.xcodeproj/project.pbxproj';SPEC='project.yml';TEST='DuoReaderUITests/E02ContinuousNoteTests.swift'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pinned(n):
    p=CI/n;need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1,'unsafe reviewed source');b=p.read_bytes();need(sha(b)==PINS[n],'reviewed source drift '+n);return b
def load(n,name):
    pinned(n);s=importlib.util.spec_from_file_location(name,CI/n);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('e02-continuous-host-draft/host.py','e02_original_host');r=load('e02-continuous-host-draft/receipt.py','e02_original_receipt');g=load('archive-live-generated-v5-draft/generated.py','e02_original_generated');fl=load('strict-swift-filelist-draft/filelist.py','e02_original_filelist')
CONFIG=set(g.EXPECTED)
def git(*args):return sp.check_output(['git','--no-replace-objects','-C',str(ROOT),*args],timeout=60)
def records(raw):return set(raw.decode().rstrip('\0').split('\0'))-{''}
def derive(p):
    raw=h.pinned('e02-continuous-native-draft/prepare.py').decode();start='def verify_after(root,ref):\n';end="if __name__=='__main__':";need(raw.count(start)==raw.count(end)==1,'exact original verifier boundaries');s=raw[raw.index(start):raw.index(end)];anchor="==untracked,'E02 exact post-build untracked scope'";need(s.count(anchor)==1,'exact generated scope anchor');s=s.replace(anchor,"==untracked|E02_EXACT_GENERATED_CONFIG,'E02 exact post-build untracked scope'");ns=dict(p.__dict__,E02_EXACT_GENERATED_CONFIG=CONFIG);exec(compile(s,'exact_original_e02_generated_scope','exec'),ns);return ns['verify_after']
def scope(ref):
    p,_=h.source_modules();original=p.verify_after;p.verify_after=derive(p)
    # h.verify_generated changes p.TEST_SHA temporarily; the derived function's global namespace must observe that same exact value.
    f=p.verify_after;f.__globals__['TEST_SHA']=h.GENERATED
    try:h.verify_generated(p,ROOT,ref)
    finally:p.verify_after=original

def snapshot():
    audit=g.load_audit(ROOT);need(sha(g.regular(ROOT,SPEC,1<<20))==g.SPEC,'exact XcodeGen spec');pbx=g.regular(ROOT,BP,g.MAX_PBX);g.refs(pbx);need(TEST.split('/')[-1].encode() in pbx,'missing actual E02 fixture in project');items={}
    for path in sorted(CONFIG):
        raw=g.regular(ROOT,path,32768);g.plist_bytes(path,raw,audit);items[path]=g.blob(raw)
    return dict(plists=items,pbx=g.blob(pbx))
def validate_snapshot(x):
    need(type(x) is dict and set(x)=={'plists','pbx'} and type(x['plists']) is dict and set(x['plists'])==CONFIG,'exact generated file record');pbx=g.decode_blob(x['pbx'],g.MAX_PBX);g.refs(pbx);need(TEST.split('/')[-1].encode() in pbx,'missing actual E02 fixture in project');audit=g.load_audit(ROOT)
    for path in CONFIG:g.plist_bytes(path,g.decode_blob(x['plists'][path],32768),audit)

def required(ref):
    # Recover deterministic complete actual source Swift inventories from formal commit plus exact combined35 and added E02 source.
    p,_=h.source_modules();old,follow,_=p.load_combined(ROOT,ref);_,final=follow.reconstruct(ROOT,ref)
    names=records(git('ls-tree','-r','--name-only','-z',ref,'--','DuoReader','DuoReaderUITests','Config'))|set(final)|{TEST}
    return targets(names)
def targets(names):
    return {'DuoReader':sorted(n for n in names if n.endswith('.swift') and (n.startswith('DuoReader/') or n=='Config/Inbox.swift')),'DuoReaderUITests':sorted(n for n in names if n.endswith('.swift') and n.startswith('DuoReaderUITests/'))}
def validate_rows(raw,root,target,wanted):
    actual=fl.records(raw);prefix=os.fsencode(root+'/');expected={prefix+os.fsencode(n) for n in wanted};need(expected and expected<=actual,'missing exact compiler source line '+target)
    formal={v for v in actual if v.startswith(prefix+b'DuoReader/') or v.startswith(prefix+b'DuoReaderUITests/') or v.startswith(prefix+b'Config/') or v.startswith(prefix+b'Share/')}
    need(formal==expected,'unexpected formal compiler source line '+target)
def filelists(ref):
    required_map=required(ref);inter=ROOT/'build/Build/Intermediates.noindex';need(inter.is_dir() and not inter.is_symlink(),'missing exact build intermediates');result={}
    for target,wanted in required_map.items():
        files=list(inter.rglob(target+'.build/Objects-normal/arm64/*.SwiftFileList'));need(0<len(files)<=64,'bounded compiler filelist count');matches=[]
        for f in files:
            raw=fl.regular(f)
            try:validate_rows(raw,str(ROOT),target,wanted)
            except ValueError:continue
            matches.append(raw)
        need(matches,'missing exact compiler records '+target);result[target]=g.blob(min(matches,key=sha))
    return result

def validate_evidence(x,ref):
    need(type(x) is dict and set(x)=={'version','commit','case','sourceRoot','before','after','filelists','required'} and x['version']==VERSION and x['commit']==ref and x['case']==h.CASE,'exact E02 build identity');root=x['sourceRoot'];need(type(root) is str and 0<len(root)<4096 and root.startswith('/') and str(Path(root))==root and '..' not in Path(root).parts and '\n' not in root and '\r' not in root,'exact absolute compiler root');validate_snapshot(x['before']);validate_snapshot(x['after']);need(x['before']==x['after'],'generated source/project drift during build');need(x['required']==required_manifest(ref) and set(x['filelists'])==set(x['required']),'exact required native filelist inventory');
    for target,wanted in x['required'].items():validate_rows(g.decode_blob(x['filelists'][target],fl.LIMIT),root,target,wanted)
    return dict(filelists={n:v['sha256'] for n,v in x['filelists'].items()},generated={n:v['sha256'] for n,v in x['before']['plists'].items()},pbx=x['before']['pbx']['sha256'])
def required_manifest(ref):
    # Receiver need not checkout the old activation or reconstruct modified product files.
    manifest=pinned('combined35-compile-draft/manifest.json');need(git('show',ref+':ci/combined35-compile-draft/manifest.json')==manifest,'actual combined35 manifest changed');m=json.loads(manifest,object_pairs_hook=g.unique);need(len(m['final'])==35 and not git('diff','--name-only',m['base'],ref,'--','DuoReader','DuoReaderUITests','Config','Share','project.yml'),'exact formal source inventory');names=records(git('ls-tree','-r','--name-only','-z',ref,'--','DuoReader','DuoReaderUITests','Config'))|set(m['final'])|{TEST};return targets(names)
def build(uid):
    ref=git('rev-parse','HEAD').decode().strip();d=h.decoder_helper();actual_compile=d.exact_compile;stages=[]
    def compile(command,root,timeout):
        actual_compile(command,root,timeout);scope(ref);stages.append(snapshot())
    d.exact_compile=compile;old=h.decoder_helper;h.decoder_helper=lambda:d
    try:h.build(uid)
    finally:h.decoder_helper=old
    need(len(stages)==2 and stages[0]==stages[1],'exact generated before/after');x=dict(version=VERSION,commit=ref,case=h.CASE,sourceRoot=str(ROOT),before=stages[0],after=stages[1],filelists=filelists(ref),required=required(ref));validate_evidence(x,ref);raw=g.canonical(x);need(len(raw)<=LIMIT,'build evidence bound');
    with (OUT/BUILD).open('xb') as f:f.write(raw)
    print('E02 GENERATED BUILD OK',sha(raw),flush=True)
def checked_record(ref):
    raw=g.regular(ROOT,str(OUT/BUILD),LIMIT);x=json.loads(raw,object_pairs_hook=g.unique);need(g.canonical(x)==raw,'canonical build evidence');validate_evidence(x,ref);need(snapshot()==x['after'] and filelists(ref)==x['filelists'],'actual generated or compiler changed after native test');p,_=h.source_modules();old=p.verify_after;f=derive(p);f.__globals__['TEST_SHA']=h.GENERATED;p.verify_after=f
    try:h.record_binding(ref)
    finally:p.verify_after=old

def derived_shell(name):
    raw=pinned('e02-continuous-host-draft/'+name).decode();a='adapter=ci/e02-continuous-host-draft/host.py' if name=='run.sh' else 'ci/e02-continuous-host-draft/receipt.py pack';b='adapter=ci/e02-generated-scope-draft/adapter.py' if name=='run.sh' else 'ci/e02-generated-scope-draft/adapter.py pack';need(raw.count(a)==1,'exact shell anchor');return raw.replace(a,b).encode()
def engine(commit,prepared):
    m=r.engine(commit,prepared);m.VERSION=VERSION;m.LIMITS[BUILD]=LIMIT;m.ALLOWED=set(m.LIMITS);original=m.native_binding
    def bind(root,mode):
        raw=g.regular(Path(root).resolve(),BUILD,LIMIT);x=json.loads(raw,object_pairs_hook=g.unique);need(g.canonical(x)==raw,'canonical build record');value=validate_evidence(x,commit);log=(Path(root)/'run.log').read_bytes().decode('utf8','strict').splitlines();marker='E02 GENERATED BUILD OK '+sha(raw);hits=[i for i,v in enumerate(log) if v.startswith('E02 GENERATED BUILD OK ')];need(len(hits)==1 and log[hits[0]]==marker,'exact generated build marker');create=[i for i,v in enumerate(log) if v.startswith('E02_CREATED ')];case=[i for i,v in enumerate(log) if v.startswith('E02_CAPTURE_CASE ')];need(len(create)==len(case)==1 and create[0]<hits[0]<case[0],'actual generated build chronology');return dict(**original(root,mode),generatedBuild=value)
    m.native_binding=bind;return m

def main():
    args=sys.argv[1:];mode=args[0]
    if mode=='shell':sys.stdout.buffer.write(derived_shell(args[1]));return
    if mode=='build':build(args[1]);return
    if mode=='record-binding':checked_record(args[1]);return
    if mode in ('pack','verify'):
        # Same original command syntax and actual sender run identity, distinct E02 version.
        a=argparse.ArgumentParser();a.add_argument('--run',required=True);a.add_argument('--commit',required=True)
        if mode=='pack':a.add_argument('--proof',type=Path,default=OUT);a.add_argument('--result',choices=('pass','fail'),required=True)
        else:a.add_argument('archive');a.add_argument('--zip-sha',required=True);a.add_argument('--cipher-sha',required=True);a.add_argument('--identity',required=True);a.add_argument('--age',default='age')
        x=a.parse_args(args[1:]);h.verify_source_freeze(x.commit);m=engine(x.commit,mode=='pack')
        if mode=='pack':need(os.environ.get('GITHUB_RUN_ID')==x.run and os.environ.get('GITHUB_SHA')==x.commit and git('rev-parse','HEAD').decode().strip()==x.commit,'actual sender identity');m.pack(x.proof,sys.stdout.buffer,x.result,'phone',x.run,x.commit)
        else:print('PRIVATE E02 V2 RECEIPT VERIFIED',m.verify_zip(x.archive,x.zip_sha,x.cipher_sha,'phone',x.run,x.commit,x.identity,x.age))
        return
    # All other original adapter CLI behavior is exact unchanged.
    os.execv(sys.executable,[sys.executable,'-I','-B',str(HOST/'host.py'),*args])
if __name__=='__main__':main()
