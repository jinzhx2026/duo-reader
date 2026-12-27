"""Cross-check generated Mac PBX sources and compiler lists; static draft."""
import json, pathlib, sys
TARGETS={'DuoReader','BookShare','DuoReaderUITests'}
NEW='DuoReaderUITests/DOCXFormalBaselineRestoreTests.swift'
def need(ok):
 if not ok: raise ValueError("exact hosted source scope")
def members(d):
 o=d['objects']; root=o[d['rootObject']]
 parents={}
 for key,v in o.items():
  for child in v.get('children',[]):
   need(child not in parents); parents[child]=key
 def source(ref,vis=frozenset()):
  need(ref not in vis)
  record=o[ref]; tree=record['sourceTree']; path=record.get('path','')
  p=pathlib.PurePosixPath(path); need(not p.is_absolute() and '..' not in p.parts)
  if tree in ('SOURCE_ROOT','PROJECT_DIR'):return p
  need(tree=='<group>')
  if ref==root['mainGroup']: return p
  need(ref in parents)
  return source(parents[ref],vis|{ref}) / p
 out={}
 for i in root['targets']:
  t=o[i]; name=t['name'];need(name in TARGETS and name not in out and t['isa']=='PBXNativeTarget')
  phases=[o[x] for x in t['buildPhases']]
  need(not any(p['isa']=='PBXShellScriptBuildPhase' for p in phases))
  phases=[p for p in phases if p['isa']=='PBXSourcesBuildPhase']; need(len(phases)==1)
  rows={}
  for i in phases[0]['files']:
   item=o[i]; ref=item['fileRef']; need(o[ref]['isa']=='PBXFileReference')
   p=source(ref).as_posix();need(p not in rows and p!='.')
   rows[p]=item.get('settings',{})
  out[name]=rows
 need(set(out)==TARGETS)
 return out
def compare(base,test):
 need(all(base[k]==test[k] for k in ('DuoReader','BookShare')))
 need(not any(NEW in x for x in base.values()))
 need(test['DuoReaderUITests']==base['DuoReaderUITests']|{NEW:{}})
 return test
def compiler(project,derived,targets):
 root=pathlib.Path(project).resolve(strict=True); derived=pathlib.Path(derived).resolve(strict=True)
 inter=derived/'Build/Intermediates.noindex'; need(inter.is_dir() and inter.resolve()==inter)
 for target,files in targets.items():
  want={str(root/name) for name in files if name.endswith('.swift')}
  candidates=list(inter.rglob(target+'.build/Objects-normal/*/*.SwiftFileList'))
  need(want and 0<len(candidates)<=12)
  for f in candidates:
   need(not f.is_symlink() and f.stat().st_size<2**21)
   rows=f.read_text().splitlines();need(len(rows)==len(set(rows)) and all(row.startswith('/') for row in rows))
   # Generated Swift may be outside the source checkout. No extra project Swift may enter.
   actual={row for row in rows if pathlib.Path(row).is_relative_to(root)}
   need(actual==want)
   for row in set(rows)-actual:
    path=pathlib.Path(row)
    need('..' not in path.parts and path.suffix=='.swift' and path.is_relative_to(derived))
    parts=path.relative_to(derived).parts
    need(target+'.build' in parts and 'DerivedSources' in parts and parts.index(target+'.build')<parts.index('DerivedSources'))
if __name__=='__main__':
 a,b,project,derived=sys.argv[1:]
 result=compare(*(members(json.loads(pathlib.Path(x).read_text())) for x in (a,b)))
 if derived!='-':compiler(project,derived,result)
