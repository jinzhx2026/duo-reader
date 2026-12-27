"""Exact private diagnostic correction and source evidence, no dispatch."""
import argparse,hashlib,json,stat,subprocess as sp,types
from pathlib import Path
SOURCE='ci/docx-restore-completion-draft/fix.py';PIN='21a9f8235ebfd3aad27b12e8a457dd883666cd0124d753cbf293794c46363440'
FREEZE='dfc33abc57c266d007bf0152577f257875720064';TREE='3e2ff871e9f8b80299dcd4f3c473ff3caefd8ac2'
ACT='8fe7590adc0fdedff1262916dce9e0383658c656';ACT_TREE='6347e90362c23739736b94400430a459b7a144ba';WORKFLOW='.github/workflows/duo-docx-anchor-joint-restore-d09.yml';WORKFLOW_SHA='28b0dfdf472a04954ced300f52ad132740ad60cba4f411d2970b50c819e8fc92'
SHELF='DuoReader/PersonalShelf.swift';TEST='DuoReaderUITests/DOCXRootTests.swift';PRE='5511816859a05c3d3ef3e67c2b2fd87753b185b43848d136f4da2564ff4a7396';POST='53d9fef0b366c7a3248e3ecc9027ace7f73a1675aca304ebe3afb6788d45d752'
ROWS={SHELF:POST,'DuoReader/LibraryView.swift':'060edcdeb5716428df64de70687989728685b077d745acf020f97697f88ba7bf',TEST:'e39982fb4b8e7dee3f06fc69df601c95a07c9b9cd1e2d6082c2c06b63d22e96f','ci/d09/Donor/Courier.swift':'60d493aaa690f605f050d9344b79cee917ea82fbc6da61d27ded749a4a952858','ci/d09/Donor/project.yml':'122f963dcc10e68ae1f012b0bb251dbba29ead5588abe90ce6bb269d71506160','ci/d09/Donor/HarborAnchor.docx':'f25eba022b3545150b0073cd4c1b92a0b8ec857fd103dbc584af3271de551898','ci/phone_decode.swift':'8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5','ci/record_shelf76.py':'e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02'}
MARK='D09 DOCX_RESTORE_COMPLETION_SCOPE ';SCHEMA='DOCX-LONG-RESTORE-COMPLETION-1';PHASES=('prepared','built','strict-complete')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120)
def read(root,name):
 p=root/name;s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=8<<20,'exact private source leaf '+name);return p.read_bytes()
def inputs(root):
 for r,h in ((FREEZE,TREE),(ACT,ACT_TREE)):
  need(git(root,'rev-parse',r+'^{tree}').decode().strip()==h,'exact source tree');git(root,'merge-base','--is-ancestor',r,'HEAD')
 for ref,path,h in ((FREEZE,SOURCE,PIN),(ACT,WORKFLOW,WORKFLOW_SHA)):
  raw=read(root,path);need(sha(raw)==h and raw==git(root,'show',ref+':'+path)==git(root,'show','HEAD:'+path),'exact frozen input')
 return read(root,SOURCE)
def guard(root,old=False):
 want={**ROWS,SHELF:PRE} if old else ROWS
 need({n:sha(read(root,n)) for n in want}==want,'exact prepared private joint source inventory')
def record(phase):
 need(phase in PHASES,'exact scope phase')
 return MARK+json.dumps(dict(schema=SCHEMA,phase=phase,priorActual=ACT,sourceFreeze=FREEZE,changed={SHELF:POST},prepared=ROWS),sort_keys=True,separators=(',',':'))
def prepare(root):
 root=Path(root).resolve();raw=inputs(root);need(sp.run(['git','-C',str(root),'symbolic-ref','-q','HEAD'],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==1,'detached disposable checkout')
 guard(root,True);m=types.ModuleType('exact_completion_fix');exec(compile(raw,str(root/SOURCE),'exec'),m.__dict__)
 new=m.transform(read(root,SHELF));need(sha(new)==POST,'exact corrected private postimage');(root/SHELF).write_bytes(new);guard(root)
def classify(log,status):
 need(type(log) is str and status in ('pass','fail'),'authenticated D09 status/log required')
 rows=[x for x in log.splitlines() if x.startswith(MARK)];expected=[record(p) for p in PHASES]
 need(rows==expected[:len(rows)],'exact ordered unique source marker prefix')
 if status=='pass':
  need(rows==expected,'all candidate source checks required')
  lines=log.splitlines();strict=[i for i,x in enumerate(lines) if x.startswith('D09 ORIGINAL SAMPLE GATE OK ')]
  need(len(strict)==1 and lines.index(rows[0])<lines.index(rows[1])<strict[0]<lines.index(rows[2]),'exact source and strict original ordering')
 return dict(classification='complete-docx-long-restore-completion-structural' if status=='pass' else 'failed-docx-long-restore-completion-diagnostic',sourcePhases=list(PHASES[:len(rows)]),actualUIAcceptance=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('phase',choices=PHASES);a=p.parse_args();root=Path.cwd().resolve()
 if a.phase=='prepared':prepare(root)
 else:inputs(root);guard(root)
 print(record(a.phase),flush=True)
