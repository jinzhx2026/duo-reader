"""Exact E06/R1 isolated simulator diagnostic source, generated plist and full compiler-list audit."""
import argparse,base64,hashlib,io,json,os,plistlib,re,stat,subprocess as sp,sys,tarfile,types
from pathlib import Path

SOURCE='ci/e06-r1-passive-layout-draft';FREEZE='c23723e39b98dc0a8dfab1aefa88d09f37440857';TREE='aab3f518b1e240928161191af5d9e69475c5ba85'
PINS={
 'E06R1LayoutProbe.swift':'979a937b4792efe5222bb9529210e6d895ca80168231799fac30dd8fbe04b172',
 'README.md':'c159c3c13dcdc513881c7395d72cacc205e1f47d26b625d7e7a1e4b752f86156',
 'prepare.py':'9099d605d9055a1b2f5c426137951c913834554a4962964b44378703c820d505',
 'test_observation.py':'b76ebd91f7781a401054610d1ec80d9c770d974901f632c28bd98ca682e722b4',
 'test_source.py':'a1252b3d5291191e5ab2d571e0cc6e205000752a93b6f113d16810273a3eb13c',
 'verify_observation.py':'0ca141568d722c5e24ecc79d0b5326d55978bc2d848d1f639471158421eb2c40',
}
BASE37='c0bf450514700006fe9cddfbcd65bfe47892ad376084c9fa8196b51a14e40d66'
E06_RUN='ci/e06-chapter-37-compile-draft/run.py';E06_SHA='baa3ff10ca47b8f828773287efc5c8559be0c5065e8f87fe7330fd387ba3024c'
FULL='390a7c77c185d853f6b299b000fbebe9ba867e8384de8b12efea3500be5b18af'
TARGET_SHA={'DuoReader':'776cb05161808202559a54334cf48f4e1c31c54cd1bec953be29875e0eab4158','BookShare':'35f30466f8906e748910d71cbf7394fde32059a63c3e7f856e46aa2932244d80','DuoReaderUITests':'4701ed97c39500842d72cd8359b46ed68c21c4de0abd741955f14dcf2aa28b2b'}
FORMAL={'DuoReader':'8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77','Config':'31635d163fc451855eac1e77326705614c9f8878','Share':'61fabad13dfece066b15583141b9cd2165f5cc26','DuoReaderUITests':'94ea71ebeeb7c80da0c5053796b2222889d59a48','project.yml':'47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94'}

PRE={'DuoReader/PersonalShelf.swift':'07e4a1a14886eef10530fd3a55aa1d1faba287a242fdf038b7f57200bab4b2f8'}
POST={'DuoReader/PersonalShelf.swift':'8b7fecc291fb196abf1364386b1f70da3371984a8e78690417cf17a1c85b525c','DuoReader/E06R1LayoutProbe.swift':PINS['E06R1LayoutProbe.swift']}
COMMON={
 'ci/strict-swift-filelist-draft/filelist.py':'920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d',
 'ci/modular-compile-final-audit-draft/audit.py':'17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927',
 'ci/modular-compile-gate-draft/gate.py':'032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4',
}
V2='768fd688631335f88d94c93edb14aa2e116ff529';V2_TREE='f8fc51bbe168398ff8458357111fd77a73e197ee';V2_FILE='ci/f02-f03-host-execution-v2-draft/invoke.py';V2_SHA='e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d'
METAL='ci/duo-pose-metal-toolchain-draft/run.py';METAL_SHA='337a6ffffed3198f9dde1b31bddd7e1fa436251e604757e7c62ba4789d0aad05'
METAL_V5='ci/duo-pose-metal-prefix-v5-draft/run.py';METAL_V5_SHA='f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86'
COLLECT='ci/exact-uuid-cleanup-v2-draft/cleanup.py';COLLECT_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
GEN=('Config/Reader.plist','Config/Share.plist');TARGETS=('DuoReader','BookShare','DuoReaderUITests')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON');d[k]=v
 return d
def git(repo,*a,input=None):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],input=input,stderr=sp.PIPE,timeout=120,umask=0o022)
def regular(p,limit=64<<20):
 st=p.lstat();need(stat.S_ISREG(st.st_mode) and p.resolve()==p and st.st_nlink==1 and 0<st.st_size<=limit,'bounded regular file '+p.name);return p.read_bytes()
def exact(repo,n,h,ref='HEAD'):
 b=regular(repo/n);need(sha(b)==h and b==git(repo,'show',ref+':'+n)==git(repo,'show','HEAD:'+n),'exact input '+n);return b
def module(raw,path,name):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def inputs(repo):
 repo=Path(repo).resolve()
 for ref,t in ((FREEZE,TREE),(V2,V2_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==t,'exact source freeze');git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 need(git(repo,'ls-tree','-r','HEAD','--',SOURCE)==git(repo,'ls-tree','-r',FREEZE,'--',SOURCE),'exact R1 diagnostic package')
 for n,h in PINS.items():exact(repo,SOURCE+'/'+n,h,FREEZE)
 exact(repo,E06_RUN,E06_SHA,FREEZE)
 for n,h in FORMAL.items():need(git(repo,'rev-parse','HEAD:'+n).decode().strip()==h,'formal tree '+n)
 for n,h in {**COMMON,METAL:METAL_SHA,METAL_V5:METAL_V5_SHA,COLLECT:COLLECT_SHA}.items():exact(repo,n,h)
 v=module(exact(repo,V2_FILE,V2_SHA,V2),repo/V2_FILE,'minimal_v2')
 # Reuse the already proven exact V5 observed repeated-prefix classifier.
 # Its adapter validates the immutable V4 source/activation and adds only
 # the observed exact empty-stdout error:error Metal-missing line.
 v5=module(exact(repo,METAL_V5,METAL_V5_SHA),repo/METAL_V5,'minimal_metal_v5')
 metal=v5.adapter(repo)
 fl='ci/strict-swift-filelist-draft/filelist.py';files=module(exact(repo,fl,COMMON[fl]),repo/fl,'minimal_files')
 gate='ci/modular-compile-gate-draft/gate.py';g=module(exact(repo,gate,COMMON[gate]),repo/gate,'minimal_gate')
 old=sys.modules.get('gate');sys.modules['gate']=g
 try:
  a='ci/modular-compile-final-audit-draft/audit.py';audit=module(exact(repo,a,COMMON[a]),repo/a,'minimal_audit')
 finally:
  if old is None:sys.modules.pop('gate',None)
  else:sys.modules['gate']=old
 return v,metal,files,audit
def formal_rows(repo):
 repo=Path(repo).resolve();rows={}
 for n,h in FORMAL.items():need(git(repo,'rev-parse','HEAD:'+n).decode().strip()==h,'formal tree '+n)
 listing=git(repo,'ls-tree','-r','-l','-z','HEAD','--',*FORMAL)
 expected={}
 for item in listing.split(b'\0'):
  if not item:continue
  meta,name=item.split(b'\t',1);mode,kind,obj,size=meta.split()
  name=name.decode();need(mode==b'100644' and kind==b'blob' and name not in expected and not Path(name).is_absolute() and '..' not in Path(name).parts,'exact ordinary product blob')
  expected[name]=int(size)
 need(sum(expected.values())<64<<20 and len(expected)<500,'bounded formal archive')
 raw=git(repo,'archive','--format=tar','HEAD',*FORMAL);need(len(raw)<64<<20,'bounded archive')
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as tar:
  for m in tar:
   p=Path(m.name)
   need(not p.is_absolute() and '..' not in p.parts and p.parts[0] in FORMAL,'archive scope')
   if m.isdir():continue
   need(m.isfile() and m.name not in rows and expected.get(m.name)==m.size,'exact archive file')
   rows[m.name]=tar.extractfile(m).read();need(len(rows[m.name])==expected[m.name],'archive file length')
 need(set(rows)==set(expected),'exact formal source inventory')
 return rows

def source_rows(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for n,h in PINS.items():exact(repo,SOURCE+'/'+n,h,FREEZE)
 rows=formal_rows(repo);runner=module(exact(repo,E06_RUN,E06_SHA,FREEZE),repo/E06_RUN,'r1_exact_e06')
 # This is source-only reconstruction: no historical fixtures/compiler/device.
 cwd=Path.cwd();os.chdir(repo)
 try:
  _,_,_,overlay,manifest,fm,_,_,_,_=runner.load(repo,ref)
  initial,final=overlay.reconstruct(repo,ref)
 finally:os.chdir(cwd)
 need(len(initial)==len(final)==37 and runner.mapsha(fm)==BASE37 and {n:sha(b) for n,b in final.items()}==fm,'exact E06 independent37 source')
 for n,h in initial.items():need((sha(rows[n]) if n in rows else None)==h,'exact formal E06 preimage '+n)
 rows.update(final);need({n:sha(rows[n]) for n in PRE}==PRE and 'DuoReader/E06R1LayoutProbe.swift' not in rows,'exact R1 preimages')
 p=SOURCE+'/prepare.py';r1=module(exact(repo,p,PINS['prepare.py'],FREEZE),repo/p,'r1_exact_transform')
 need(manifest['generated_epub_fixtures']['standard']['valid.epub']==r1.FIXTURE and r1.POST==POST['DuoReader/PersonalShelf.swift'],'exact R1 fixture/source declaration')
 rows['DuoReader/PersonalShelf.swift']=r1.transform(rows['DuoReader/PersonalShelf.swift'])
 rows['DuoReader/E06R1LayoutProbe.swift']=exact(repo,SOURCE+'/E06R1LayoutProbe.swift',PINS['E06R1LayoutProbe.swift'],FREEZE)
 need({n:sha(rows[n]) for n in POST}==POST and len(set(final)|set(POST))==38 and len(rows)==133 and sha(canon({n:sha(b) for n,b in rows.items()}))==FULL,'exact full R1 diagnostic source map')
 return rows
def expected_map(repo):return {n:sha(b) for n,b in source_rows(repo).items()}
def targets(m):
 return {'DuoReader':sorted(n for n in m if n.endswith('.swift') and (n.startswith('DuoReader/') or n=='Config/Inbox.swift')),
         'BookShare':sorted(n for n in m if n.endswith('.swift') and (n.startswith('Share/') or n=='Config/Inbox.swift')),
         'DuoReaderUITests':sorted(n for n in m if n.endswith('.swift') and n.startswith('DuoReaderUITests/'))}

def summary(m):
 t=targets(m);need(len(m)==133 and sha(canon(m))==FULL and {n:len(xs) for n,xs in t.items()}=={'DuoReader':84,'BookShare':2,'DuoReaderUITests':16} and {n:sha(canon(xs)) for n,xs in t.items()}==TARGET_SHA,'exact full target source inventory')
 return dict(sourceMapSHA256=FULL,sourceFiles=133,baseE06MapSHA256=BASE37,changedPathsFromFormal=38,diagnosticChanged=POST,targetSources={n:dict(count=len(xs),pathsSHA256=sha(canon(xs))) for n,xs in t.items()})
def source_guard(root,m,generated=False):
 observed=set()
 for n in FORMAL:
  p=root/n
  if n=='project.yml':observed.add(n);continue
  need(p.is_dir() and p.resolve()==p,'exact source directory')
  observed|={str(f.relative_to(root)) for f in p.rglob('*') if f.is_file() or f.is_symlink()}
 need(observed==set(m)|(set(GEN) if generated else set()),'exact source and generated scope')
 need(all(sha(regular(root/n))==h and stat.S_IMODE((root/n).lstat().st_mode)==0o644 for n,h in m.items()),'exact unchanged source map')

def prepare(repo,out):
 repo,out=Path(repo).resolve(),Path(out).resolve()
 need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint exact diagnostic build source')
 inputs(repo);rows=source_rows(repo);out.mkdir(mode=0o700)
 for n,b in rows.items():
  p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o644)
 m={n:sha(b) for n,b in rows.items()};source_guard(out,m);return summary(m)
def payload(raw):
 need(type(raw) is bytes and 0<len(raw)<=256<<10,'bounded private payload');return dict(sha256=sha(raw),bytes=len(raw),base64=base64.b64encode(raw).decode())
def unpayload(obj):
 need(type(obj) is dict and set(obj)=={'sha256','bytes','base64'} and type(obj['bytes']) is int and 0<obj['bytes']<=256<<10 and type(obj['base64']) is str and len(obj['base64'])==4*((obj['bytes']+2)//3),'bounded private payload')
 r=base64.b64decode(obj['base64'],validate=True);need(len(r)==obj['bytes'] and sha(r)==obj['sha256'],'actual private payload digest');return r
def generated(root,audit):
 pbx=regular(root/'DuoReader.xcodeproj/project.pbxproj',256<<10)
 data={n:payload(regular(root/n,32768)) for n in GEN}
 d=dict(plists=data,pbx=payload(pbx));validate_generated(d,audit);return d
def validate_generated(d,audit):
 need(type(d) is dict and set(d)=={'plists','pbx'} and set(d['plists'])==set(GEN),'exact generated inventory')
 pbx=unpayload(d['pbx']).decode()
 for n in GEN:
  need(re.search(r'\bINFOPLIST_FILE\s*=\s*"?'+re.escape(n)+r'"?\s*;',pbx),'exact generated plist reference')
  raw=unpayload(d['plists'][n]);need(len(raw)<=32768 and raw.startswith(b'<?xml'),'actual generated XML')
  observed=plistlib.loads(raw,dict_type=audit.UniqueDict);need(audit.canonical(observed)==audit.canonical(audit.EXPECTED[n]),'exact generated plist semantics '+n)
def list_records(raw,files,root,derived,target,wanted):
 actual=files.records(raw);paths={os.fsencode(str(root/n)) for n in wanted}
 need(paths<=actual,'missing full target source list '+target)
 for entry in actual-paths:
  p=Path(os.fsdecode(entry))
  need(p.is_absolute() and '..' not in p.parts and p.suffix=='.swift' and p.is_relative_to(derived),'unexpected target source path')
  parts=p.relative_to(derived).parts
  need(target+'.build' in parts and 'DerivedSources' in parts and parts.index(target+'.build')<parts.index('DerivedSources'),'unexpected generated target source')
 return len(actual)
def filelists(root,derived,m,files):
 root,derived=Path(root).resolve(),Path(derived).resolve();inter=derived/'Build/Intermediates.noindex';need(inter.is_dir() and inter.resolve()==inter,'actual build intermediates')
 out={}
 for target,wanted in targets(m).items():
  candidates=sorted(inter.rglob(target+'.build/Objects-normal/arm64/*.SwiftFileList'))
  need(0<len(candidates)<=64,'bounded target list inventory')
  matching=[]
  for p in candidates:
   raw=files.regular(p)
   actual=files.records(raw)
   if not {os.fsencode(str(root/n)) for n in wanted}<=actual:continue
   count=list_records(raw,files,root,derived,target,wanted);matching.append((p,raw,count))
  need(matching,'missing full same-target compiler list '+target)
  p,raw,count=matching[0]
  out[target]=dict(path=str(p.relative_to(derived)),raw=payload(raw),required=len(wanted),actualRecords=count,matchingSHA256=sorted({sha(row[1]) for row in matching}))
 validate_lists(out,root,derived,m,files);return out
def validate_lists(out,root,derived,m,files):
 need(type(out) is dict and set(out)==set(TARGETS),'exact three target lists')
 for target,wanted in targets(m).items():
  x=out[target];need(type(x) is dict and set(x)=={'path','raw','required','actualRecords','matchingSHA256'},'exact list row')
  p=Path(x['path']);need(not p.is_absolute() and '..' not in p.parts and p.suffix=='.SwiftFileList' and p.parts[-4:-1]==(target+'.build','Objects-normal','arm64'),'actual target list relative path')
  raw=unpayload(x['raw']);need(type(x['required']) is int and x['required']==len(wanted) and type(x['actualRecords']) is int and x['actualRecords']==list_records(raw,files,root,derived,target,wanted),'complete target list facts')
  hs=x['matchingSHA256'];need(type(hs) is list and 1<=len(hs)<=64 and hs==sorted(set(hs)) and all(type(h) is str and re.fullmatch(r'[0-9a-f]{64}',h) for h in hs) and sha(raw) in hs,'actual list hashes')
PRODUCT='Build/Products'
DEBUG=PRODUCT+'/Debug-iphonesimulator'
APP=DEBUG+'/DuoReader.app'
RUNNER=DEBUG+'/DuoReaderUITests-Runner.app'
SHARE=APP+'/PlugIns/BookShare.appex'
PLUGIN=RUNNER+'/PlugIns/DuoReaderUITests.xctest'
PLAN=PRODUCT+'/DuoReader_iphonesimulator27.3-arm64.xctestrun'
BUNDLES={'app':(APP,'com.jin.duoreader','DuoReader'),'share':(SHARE,'com.jin.duoreader.share','BookShare'),'runner':(RUNNER,'com.jin.duoreader.uitests.xctrunner','DuoReaderUITests-Runner'),'xctest':(PLUGIN,'com.jin.duoreader.uitests','DuoReaderUITests')}
def artifacts(derived):
 derived=Path(derived).resolve()
 plans=list((derived/PRODUCT).glob('*.xctestrun'))
 need(plans==[derived/PLAN],'exact generic xctestrun inventory')
 bins={}
 for k,(bundle,bid,exe) in BUNDLES.items():
  base=derived/bundle;need(base.is_dir() and base.resolve()==base,'exact compiled bundle')
  raw=regular(base/'Info.plist',256<<10);binary=regular(base/exe,256<<20)
  bins[k]=dict(executable=bundle+'/'+exe,info=payload(raw),binarySHA256=sha(binary),binaryBytes=len(binary))
 out=dict(planPath=PLAN,plan=payload(regular(derived/PLAN,256<<10)),binaries=bins)
 validate_artifacts(out,derived);return out
def validate_artifacts(out,derived):
 need(type(out) is dict and set(out)=={'planPath','plan','binaries'} and out['planPath']==PLAN and set(out['binaries'])==set(BUNDLES),'exact compiled product inventory')
 for k,(bundle,bid,exe) in BUNDLES.items():
  x=out['binaries'][k]
  need(type(x) is dict and set(x)=={'executable','info','binarySHA256','binaryBytes'} and x['executable']==bundle+'/'+exe and type(x['binaryBytes']) is int and 0<x['binaryBytes']<=256<<20 and type(x['binarySHA256']) is str and re.fullmatch(r'[0-9a-f]{64}',x['binarySHA256']),'exact binary facts')
  v=plistlib.loads(unpayload(x['info']));need(v.get('CFBundleIdentifier')==bid and v.get('CFBundleExecutable')==exe,'exact compiled bundle identity '+k)
 obj=plistlib.loads(unpayload(out['plan']))
 if 'TestConfigurations' in obj:
  configs=[c for c in obj['TestConfigurations'] if c.get('IsEnabled',True)];need(len(configs)==1,'exact test config');rows=configs[0]['TestTargets']
 else:rows=[v for k,v in obj.items() if not k.startswith('__') and isinstance(v,dict)]
 need(len(rows)==1,'exact test target');t=rows[0]
 def path(value,host=None):
  need(type(value) is str and value,'exact test plan reference')
  value=value.replace('__TESTROOT__',str(derived/PRODUCT))
  if host is not None:value=value.replace('__TESTHOST__',str(host))
  p=Path(value);need(p.is_absolute() and '..' not in p.parts and p.is_relative_to(derived/PRODUCT),'exact plan path');return p
 host=path(t.get('TestHostPath'));need(host in (derived/RUNNER,derived/RUNNER/'DuoReaderUITests-Runner'),'exact test host')
 need(path(t.get('UITargetAppPath'))==derived/APP,'exact UI target')
 need(path(t.get('TestBundlePath'),derived/RUNNER)==derived/PLUGIN,'exact plugin')
 for k in ('CommandLineArguments','UITargetAppCommandLineArguments'):need(t.get(k) in (None,[]),'unexpected test arguments')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();os.umask(0o077);print(canon(prepare(a.repo,a.out)).decode())
