"""Read-only E02 pre-build source membership; no generation, compilation or signing."""
import hashlib, json, os, stat, subprocess as sp
from pathlib import Path,PurePosixPath
BASE='568b90b2d6da719e215a4ddd68103bb761a08443'
PROJECT='47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94'
CHANGED='DuoReader/SpreadReader.swift'
METAL='DuoReader/Paper.metal'
METAL_BLOB='4e5505068d938de8cafd2284557c65485a3bf859'
POST='de6471f4c7f86cf2a2fae9c910ad3bfb003ecf1e66e42679de444999ea28b0d7'
TARGETS={
 'DuoReader':(73,'352d3f4088f140cc2e477fb3d10886799278e0ea80114e3d00f8c59c79849171','com.apple.product-type.application'),
 'BookShare':(2,'889a71db8fdc25c2ae4324c96dbb9914f5bf5d641adbd71a9b12d85555051b68','com.apple.product-type.app-extension'),
 'DuoReaderUITests':(16,'d8a7b04319048dd416e459a1810ebd7c8f4f62aeeb341bf2444b5cbf4ec2491d','com.apple.product-type.bundle.ui-testing'),
}
def need(ok):
 if not ok:raise ValueError('E02 exact prebuild source membership')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(rows):return sha(('\n'.join(sorted(rows))+'\n').encode())
def one(xs):
 xs=list(xs);need(len(xs)==1);return xs[0]
def component(v):
 need(type(v) is str and v and not any(c in v for c in ('\\','\n','\r','\0')))
 p=PurePosixPath(v);need(p.parts and not p.is_absolute() and str(p)==v and '..' not in p.parts and '.' not in p.parts)
 return p
def expected(rows):
 m={n:[] for n in TARGETS}
 for name in rows:
  need(type(name) is str)
  if not name.endswith('.swift'):continue
  if name.startswith('DuoReader/') or name=='Config/Inbox.swift':m['DuoReader'].append(name)
  if name.startswith('Share/') or name=='Config/Inbox.swift':m['BookShare'].append(name)
  if name.startswith('DuoReaderUITests/'):m['DuoReaderUITests'].append(name)
 for n,a in m.items():
  count,h,_=TARGETS[n];need(len(a)==len(set(a))==count and digest(a)==h)
 return {n:set(a) for n,a in m.items()}
def graph(doc):
 objects=doc['objects'];project=objects[doc['rootObject']];need(project['isa']=='PBXProject')
 root=project['mainGroup'];parents={}
 for key,obj in objects.items():
  if obj['isa']=='PBXGroup':
   for child in obj['children']:parents.setdefault(child,[]).append(key)
 def path(key,seen=None):
  seen=set() if seen is None else seen
  need(key not in seen);seen.add(key);obj=objects[key]
  need(obj['isa'] in ('PBXGroup','PBXFileReference'))
  val=obj.get('path');local=component(val) if val is not None else PurePosixPath()
  if obj['isa']=='PBXFileReference':need(val is not None)
  tree=obj.get('sourceTree')
  if key==root:need(tree=='<group>' and not local.parts);return local
  parent=path(one(parents.get(key,[])),seen)
  if tree=='SOURCE_ROOT':return local
  need(tree=='<group>');return parent/local
 targets={}
 need(len(project['targets'])==len(TARGETS) and len(set(project['targets']))==len(TARGETS))
 for key in project['targets']:
  obj=objects[key];name=obj['name'];need(obj['isa']=='PBXNativeTarget' and name in TARGETS and name not in targets and obj['productType']==TARGETS[name][2])
  phase=one(objects[x] for x in obj['buildPhases'] if objects[x]['isa']=='PBXSourcesBuildPhase')
  rows=[];metal=[]
  for k in phase['files']:
   build=objects[k];need(build['isa']=='PBXBuildFile' and 'fileRef' in build)
   need('settings' not in build)
   p=str(path(build['fileRef']))
   if p==METAL:metal.append(p)
   else:need(p.endswith('.swift'));rows.append(p)
  need(metal==([METAL] if name=='DuoReader' else []))
  count,h,_=TARGETS[name];need(len(rows)==len(set(rows))==count and digest(rows)==h);targets[name]=set(rows)
 need(set(targets)==set(TARGETS))
 return targets
def git(root,*args):
 return sp.check_output(['git','--no-replace-objects','-C',str(root),*args],timeout=30,stderr=sp.DEVNULL)
def leaf(root,name):
 p=root/name;st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=16<<20)
 b=p.read_bytes();z=p.lstat();need((st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns) and len(b)==st.st_size)
 return b
def source(root,variant):
 root=Path(root).resolve();need(git(root,'rev-parse','HEAD').strip().decode()==BASE and git(root,'rev-parse','HEAD:project.yml').strip().decode()==PROJECT)
 listing=git(root,'ls-tree','-r','-z','HEAD','--','DuoReader','Config','Share','DuoReaderUITests')
 rows={}
 for item in listing.split(b'\0'):
  if not item:continue
  meta,name=item.split(b'\t');mode,kind,_=meta.split();n=name.decode();need(mode==b'100644' and kind==b'blob' and n not in rows)
  rows[n]=None
 wanted=expected(rows)
 need(METAL in rows and git(root,'rev-parse','HEAD:'+METAL).strip().decode()==METAL_BLOB)
 for n in set().union(*wanted.values())|{'project.yml',METAL}:
  actual=leaf(root,n)
  if variant and n==CHANGED:need(sha(actual)==POST)
  else:need(actual==git(root,'show','HEAD:'+n))
 changes=git(root,'diff','--name-only','HEAD','--','DuoReader','Config','Share','DuoReaderUITests','project.yml').decode().splitlines()
 need(changes==([CHANGED] if variant else []))
 return wanted
def unique(rows):
 d={}
 for k,v in rows:need(k not in d);d[k]=v
 return d
def read_json(path):
 p=Path(path).resolve();need(p.is_file() and p.stat().st_size<=4<<20);return json.loads(p.read_bytes(),object_pairs_hook=unique)
def verify(control,variant,control_json,variant_json):
 a,b=source(control,False),source(variant,True)
 need(a==b==graph(read_json(control_json))==graph(read_json(variant_json)))
 return {n:{'count':len(x),'pathsSHA256':digest(x)} for n,x in a.items()}
if __name__=='__main__':
 import sys
 try:
  need(len(sys.argv)==5);verify(*sys.argv[1:]);print('E02_PREBUILD_SOURCE_LIST_ONLY_OK')
 except (ValueError,KeyError,TypeError,OSError,sp.SubprocessError):raise SystemExit('E02_PREBUILD_SOURCE_LIST_BLOCKED')
