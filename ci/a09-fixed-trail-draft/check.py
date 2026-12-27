"""Exact source-only A09 fixed caption and real Foundation host extraction."""
import argparse,hashlib,importlib.util,json,os,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
DIR='ci/a09-fixed-trail-draft'
PRIOR='ci/combined36-purge-filelist-draft/run.py'
MANIFEST_SHA='269e652f72bca1f49e5d05cbd962583173092c9a9042c8f9e06294b7cfbe52f6'
PATCH='fixed-trail-caption.patch'
START='// Fixed-page decoration summarizes position and marked important notes,\n'
END='// 圆柱卷曲与抓角倾斜参考 harism/android-pagecurl 的公开原理，'
OLD_COUNT='        let marks = annotations.filter { $0.key <= page }.count\n'
OLD_LABEL=r'            Text("本书进度 \(100 * (page + 1) / max(1, book.pages.count))%   ·   已标记 \(marks) 处")'
NEW_LABEL='            Text(FixedTrailCaption.value(page: page, count: book.pages.count, annotations: annotations))'
SUPPORT=('DuoReader/ReadingRecord.swift','DuoReader/ReadingWindow.swift')
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120,umask=0o022)
def reviewed(root,ref,path,h):
 p=root/path;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'regular reviewed source '+path)
 raw=p.read_bytes();need(sha(raw)==sha(git(root,'show',ref+':'+path))==h,'exact reviewed source '+path);return raw
def region(text,start,end):
 need(text.count(start)==1 and text.count(end)==1 and text.index(start)<text.index(end),'exact source region')
 return text[text.index(start):text.index(end)]
def extract(raw,m):
 text=raw.decode();value=region(text,START,END);need(sha(value.encode())==m['captionSHA'],'exact extracted product caption')
 need(text.count(NEW_LABEL)==1 and OLD_COUNT not in text and OLD_LABEL not in text,'exact fixed caption call only')
 return value
def patch_image(pre,patch,n):
 with tempfile.TemporaryDirectory(prefix='a09-exact-trail-') as folder:
  t=Path(folder).resolve();r=t/'tree';r.mkdir();p=r/n;p.parent.mkdir();p.write_bytes(pre);p.chmod(0o644)
  q=t/'patch';q.write_bytes(patch)
  scope={x.split(b'\t',2)[2].decode() for x in git(r,'apply','--numstat','-z',str(q)).split(b'\0') if x}
  need(scope=={n},'only SpreadReader patch')
  git(r,'apply','--check','--whitespace=error',str(q));git(r,'apply','--whitespace=error',str(q));post=p.read_bytes()
  need(stat.S_IMODE(p.stat().st_mode)==0o644 and p.is_file() and not p.is_symlink(),'exact regular product')
  git(r,'apply','--reverse','--check',str(q));git(r,'apply','--reverse',str(q));need(p.read_bytes()==pre,'exact patch reversal')
  return post
def transform_check(pre,post,m):
 caption=extract(post,m);text=pre.decode()
 need(text.count(END)==text.count(OLD_COUNT)==text.count(OLD_LABEL)==1,'exact prior caption anchors')
 need(post==text.replace(END,caption+END).replace(OLD_COUNT,'').replace(OLD_LABEL,NEW_LABEL).encode(),'only exact pure caption and call delta')
 # No layout, Canvas, paper, opening, interaction, state, or hit geometry
 # change: check the actual complete fixedPage implementation byte-for-byte.
 before=text[text.index('    private func fixedPage('):]
 after=post.decode()[post.decode().index('    private func fixedPage('):]
 need(before==after and 'if sideBySide && !second && !compact {' in after and 'if available.size.height > 90 {' in after and '}.allowsHitTesting(false)' in after,'unchanged actual surplus-only left-page boundary')
 return caption
def audit(spread,continuous,volume,shelf,pdf):
 s,c,v,sh,p=(x.decode() for x in (spread,continuous,volume,shelf,pdf))
 chapter=region(s,'    @ViewBuilder func pageView(_ i: Int) -> some View {','    // Draw only inside surplus space.')
 need('if let chapter {' in chapter and 'Text(book.title).font(.caption).tracking(3)' in chapter and 'CTFrameDraw(chapter.frame(i), cg)' in chapter and 'fixedPage(i)' in chapter and 'readingTrail(' not in chapter and 'FixedTrailCaption.value(' not in chapter,'actual chapter branch still lacks fixed trail')
 need('chapter: edition.chapter' in c and 'citation: nil, annotations: [:]' in c and 'ContinuousText(source.pages)' in c and 'body.sourcePage(at:' in c,'actual continuous source-offset namespace separate from printed leaves')
 text=region(v,'struct VolumeText: View {','private struct JacketThumbnail: View {')
 need('ScrollView {' in text and 'LazyVStack(alignment: .leading, spacing: 16)' in text and '.accessibilityIdentifier("owned-ink-' in text and '.frame(maxWidth: .infinity, maxHeight: .infinity)' in text and 'readingTrail(' not in text and 'FixedTrailCaption.value(' not in text,'actual imported single-scroll path still separate')
 need('PDFVolume(volume: volume, insets: insets)' in sh and 'VolumeText(close:' in sh and 'struct PDFVolume: View' in p,'actual PDF route separate')
def _load(root,ref):
 need(re.fullmatch('[a-f0-9]{40}',ref) is not None,'exact source ref')
 m=json.loads(reviewed(root,ref,DIR+'/manifest.json',MANIFEST_SHA))
 n=m['product'];need(m['version']=='A09-FIXED-TRAIL-36-1' and n=='DuoReader/SpreadReader.swift' and len(m['previousMap'])==len(m['newMap'])==36 and set(m['previousMap'])==set(m['newMap']),'exact same36 path scope')
 need(mapsha(m['previousMap'])==m['previousMapSHA'] and mapsha(m['newMap'])==m['newMapSHA'] and {p for p in m['previousMap'] if m['previousMap'][p]!=m['newMap'][p]}=={n},'exact single delta')
 git(root,'merge-base','--is-ancestor',m['anchor'],ref)
 need(git(root,'rev-parse',m['anchor']+'^{tree}').decode().strip()==m['tree'],'exact A09 source anchor tree')
 need(not git(root,'diff','--name-only',m['formal'],ref,'--','DuoReader','Config','Share','DuoReaderUITests','project.yml'),'formal product path drift')
 reviewed(root,ref,PRIOR,m['priorRunnerSHA'])
 spec=importlib.util.spec_from_file_location('a09_exact_prior36',root/PRIOR);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
 runner,c,third,oldprior,old,follow,manifest0,map36,g,first,filelist=prior.load(root,ref)
 initial,final=follow.reconstruct(root,ref,fixture_bytes=False)
 need(map36==m['previousMap'] and {p:sha(b) for p,b in final.items()}==map36,'exact actual prior36 reconstruction')
 patch=reviewed(root,ref,DIR+'/'+PATCH,m['patchSHA']);pre=final[n];post=patch_image(pre,patch,n);caption=transform_check(pre,post,m)
 final[n]=post;need({p:sha(b) for p,b in final.items()}==m['newMap'],'exact one corrected path; 35 untouched')
 formal=reviewed(root,ref,n,m['formalPreSHA'])
 need(formal==git(root,'show',m['anchor']+':'+n),'formal caption anchor drift')
 formalpost=patch_image(formal,patch,n);need(sha(formalpost)==m['formalPostSHA'] and transform_check(formal,formalpost,m)==caption,'exact formal patch also applies and reverses')
 a={p:reviewed(root,ref,p,h) for p,h in m['formalAudit'].items()}
 need({p:sha(final[p]) for p in m['postAudit']}==m['postAudit'],'actual ordered source audit support unchanged')
 audit(formal,a['DuoReader/ContinuousReader.swift'],a['DuoReader/PersonalShelf.swift'],a['DuoReader/ShelfView.swift'],a['DuoReader/PDFVolume.swift'])
 audit(post,final['DuoReader/ContinuousReader.swift'],final['DuoReader/PersonalShelf.swift'],a['DuoReader/ShelfView.swift'],a['DuoReader/PDFVolume.swift'])
 template=reviewed(root,ref,DIR+'/Fixture.swift.in',m['fixtureSHA']).decode()
 need(template.count('@@CAPTION@@')==1,'exact fixture extraction spot')
 fixture=template.replace('@@CAPTION@@',caption.rstrip('\n')).encode()
 return m,initial,final,fixture
def load(root,ref):
 root=Path(root).resolve();old=Path.cwd()
 try:os.chdir(root);return _load(root,ref)
 finally:os.chdir(old)
def write_fixture(out,root,final,fixture):
 root=Path(root).resolve();out=Path(out).resolve();need(out!=root and root not in out.parents and not os.path.lexists(out),'fresh fixture output outside checkout')
 out.mkdir(mode=0o700)
 for name,data in [('A09FixedTrailProbe.swift',fixture),*[(Path(p).name,final[p]) for p in SUPPORT]]:
  with (out/name).open('xb') as f:f.write(data)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);a=p.parse_args()
 m,initial,final,fixture=load(a.repo,a.ref)
 if a.out:write_fixture(a.out,a.repo,final,fixture)
 print('A09_FIXED_TRAIL_SOURCE_ONLY_OK',m['newMapSHA'],sha(fixture),flush=True)
if __name__=='__main__':main()
