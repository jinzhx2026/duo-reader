"""Read-only formal source/host plan; never invokes compiler, Xcode or native service."""
import argparse,hashlib,json,os,re,stat,subprocess as sp,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;MANIFEST='3d146200310a07f35773125d6bca443b167cd03ed02da639af128619ae1b6579'
FOLDER='ci/a09-continuous-tail-audit-draft'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],stderr=sp.STDOUT,timeout=120,umask=0o022)
def blob(repo,ref,n):
    rec=git(repo,'ls-tree','-z',ref,'--',n);need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(n.encode())+rb'\0',rec) is not None,'regular exact tracked source');return git(repo,'show',ref+':'+n)
def load():
    p=HERE/'manifest.json';raw=p.read_bytes();need(sha(raw)==MANIFEST,'exact plan manifest');m=json.loads(raw);need(sha(canonical(m['formalSwift']))==m['formalSwiftMapSHA'] and sha(canonical(m['preparedSwift']))==m['preparedSwiftMapSHA'],'exact source map digest');return m
def check(repo,ref):
    repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',ref) is not None,'exact ref');m=load();base=m['base'];freeze=m['freeze']
    for n,label in ((base,'baseTree'),(freeze,'freezeTree')):
        need(git(repo,'show','-s','--format=%T',n).decode().strip()==m[label],'exact freeze tree');git(repo,'merge-base','--is-ancestor',n,ref)
    need(not git(repo,'diff','--no-ext-diff','--name-only',base,ref,'--',*m['scope']),'formal source is not combined36/42 or other product delta')
    for n,h in m['scopeTree'].items():need(git(repo,'rev-parse',ref+':'+n).decode().strip()==h,'exact formal scope tree')
    support={}
    for n,h in {**m['candidate'],**m['strictSupport']}.items():
        raw=blob(repo,freeze,n);need(sha(raw)==h and raw==blob(repo,ref,n),'exact freeze support');support[n]=raw
    names=git(repo,'ls-tree','-r','--name-only',ref,'--',*m['scope']).decode().splitlines();actual={n:sha(blob(repo,ref,n)) for n in names if n.endswith('.swift')};need(actual==m['formalSwift'],'exact all formal Swift membership');need(sha(blob(repo,ref,'project.yml'))==m['projectSHA'],'exact project spec')
    supplement=(HERE/'GraphicsStateProbe.swift').read_bytes();need(sha(supplement)==m['supplementalProbeSHA'],'exact synthetic graphics probe');support['GraphicsStateProbe.swift']=supplement
    modified={n for n in actual if actual[n]!=m['preparedSwift'][n]};new=set(m['preparedSwift'])-set(actual);need(modified=={'DuoReader/SpreadReader.swift','DuoReader/ContinuousReader.swift'} and new=={'DuoReader/ContinuousTailAudit.swift'},'exact two modifications and one addition')
    with tempfile.TemporaryDirectory(prefix='a09-host-source-plan-') as d:
        root=Path(d);patch=root/'tail.patch';patch.write_bytes(support[FOLDER+'/tail-audit.patch'])
        for n in modified:p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(blob(repo,ref,n));p.chmod(0o644)
        git(root,'apply','--check','--whitespace=error',str(patch));git(root,'apply','--whitespace=error',str(patch))
        derived={**actual,**{n:sha((root/n).read_bytes()) for n in modified},'DuoReader/ContinuousTailAudit.swift':sha(support[FOLDER+'/ContinuousTailAudit.swift'])};need(derived==m['preparedSwift'],'exact standalone app postimages')
        git(root,'apply','-R','--check',str(patch));git(root,'apply','-R',str(patch));need(all(sha((root/n).read_bytes())==actual[n] for n in modified),'exact reverse image')
    expected={'DuoReader':sorted([n for n in derived if n.startswith('DuoReader/')]+['Config/Inbox.swift']),'BookShare':sorted([n for n in derived if n.startswith('Share/')]+['Config/Inbox.swift']),'DuoReaderUITests':sorted(n for n in derived if n.startswith('DuoReaderUITests/'))};need(expected==m['targets'] and [len(expected[x]) for x in ('DuoReader','BookShare','DuoReaderUITests')]==[74,2,16],'exact independent target closure')
    return m,support

def stage_host(repo,ref,out):
    m,s=check(repo,ref);out=Path(out).absolute();need(not os.path.lexists(out) and out.parent.resolve()==out.parent and not out.is_relative_to(Path(repo).resolve()),'fresh separate host directory');out.mkdir(mode=0o700)
    for n,raw in {'ContinuousTailAudit.swift':s[FOLDER+'/ContinuousTailAudit.swift'],'Probe.swift':s[FOLDER+'/Probe.swift'],'GraphicsStateProbe.swift':s['GraphicsStateProbe.swift']}.items():
        fd=os.open(out/n,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'wb') as f:f.write(raw)
    print('A09_CONTINUOUS_FORMAL_HOST_SOURCE_ONLY',m['preparedSwiftMapSHA'],flush=True)

def verify_records(raw,root,target,expected,generated=()):
    """Future strict actual compiler list check. No guessed generated files."""
    root=Path(root).resolve();need(type(raw) is bytes and 0<len(raw)<=2<<20 and b'\0' not in raw,'bounded exact compiler records');lines=raw.replace(b'\r\n',b'\n').splitlines();need(all(b'\r' not in x and x.startswith(b'/') and x.endswith(b'.swift') for x in lines) and len(lines)==len(set(lines)),'duplicate/noncanonical compiler path')
    wanted={os.fsencode(str(root/n)) for n in expected[target]};extra={os.fsencode(str(Path(n))) for n in generated};need(not wanted&extra and all(x.startswith(b'/') and x.endswith(b'.swift') and not x.startswith(os.fsencode(str(root)+os.sep)) for x in extra),'explicit generated path scope');need(set(lines)==wanted|extra,'unexpected/missing compiler source path');return dict(required=len(wanted),generated=len(extra),sha256=sha(raw))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','stage-host'));p.add_argument('--repo',required=True,type=Path);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);a=p.parse_args()
    if a.mode=='check':need(a.out is None,'no output expected');m,_=check(a.repo,a.ref);print('A09_CONTINUOUS_FORMAL_SOURCE_PLAN_ONLY',m['preparedSwiftMapSHA'],{k:len(v) for k,v in m['targets'].items()})
    else:need(a.out is not None,'isolated host directory required');stage_host(a.repo,a.ref,a.out)
