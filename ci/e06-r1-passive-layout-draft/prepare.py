"""Exact isolated E06 R1 simulator diagnostic source, not product integration."""
import argparse,hashlib,importlib.util,json,os,subprocess as sp,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE='060547bb93bb52d2521624c4003e72bc08e4cf23';BASE_TREE='fa6776583cbb41d9407e4fc34f820b712b8896d7'
CONTRACT='89241cc629179e4ccb0a73e1f2f45a44410f23e8';CONTRACT_TREE='17cac722abee41532cc3f63c321bd584f1635d2b'
RUN='ci/e06-chapter-37-compile-draft/run.py';RUN_SHA='baa3ff10ca47b8f828773287efc5c8559be0c5065e8f87fe7330fd387ba3024c'
SHELF='DuoReader/PersonalShelf.swift';HELP='DuoReader/E06R1LayoutProbe.swift'
PRE='07e4a1a14886eef10530fd3a55aa1d1faba287a242fdf038b7f57200bab4b2f8'
POST='8b7fecc291fb196abf1364386b1f70da3371984a8e78690417cf17a1c85b525c'
PROBE_SHA='979a937b4792efe5222bb9529210e6d895ca80168231799fac30dd8fbe04b172'
FIXTURE='f0ddad0c0292767329da59d3e3939d3c7475906465e5ec69a6e75c0aed72568e'
BEFORE=(
 '    var body: some View {\n        let region = viewport.layout.paperToolRegion(leading: insets.leading, trailing: insets.trailing,\n',
 '                                Text(paragraphs[i])\n',
 '''                    .onScrollPhaseChange { _, phase in
                        isStill = phase == .idle
                        if phase == .interacting { requestedParagraph = nil }
                    }
''',
)
AFTER=(
 '    var body: some View {\n        let e06LayoutObservation = E06R1LayoutProbe.enabled(digest: volume.id, count: paragraphs.count)\n        let region = viewport.layout.paperToolRegion(leading: insets.leading, trailing: insets.trailing,\n',
 '                                E06R1LayoutProbe.text(paragraphs[i], paragraph: i, enabled: e06LayoutObservation)\n',
 '''                    .onScrollPhaseChange { oldPhase, phase, context in
                        isStill = phase == .idle
                        if phase == .interacting { requestedParagraph = nil }
                        E06R1LayoutProbe.scroll(old: oldPhase, new: phase,
                            offset: context.geometry.contentOffset, enabled: e06LayoutObservation)
                    }
                    .modifier(E06R1LayoutModifier(enabled: e06LayoutObservation,
                        context: E06R1Context(readerGlobal: E06R1Rect(readingBounds),
                            active: readerScene == .active, idle: isStill, closing: closing,
                            tools: visibleTools, annotation: annotation != nil, lamp: lamp != nil,
                            settings: showReadingSettings, settingsAnchor: settingsAnchor != nil,
                            requestedParagraph: requestedParagraph,
                            viewportWidth: Double(viewport.layout.size.width),
                            viewportHeight: Double(viewport.layout.size.height),
                            foldInset: Double(viewport.layout.foldInset),
                            dim: appearance.dim, points: appearance.points, revision: store.revision)))
''',
)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def transform(raw):
 need(sha(raw)==PRE,'exact actual source')
 s=raw.decode();a=s.index('struct VolumeText: View {');b=s.index('private struct JacketThumbnail',a)
 body=s[a:b];original=body
 for x,y in zip(BEFORE,AFTER):
  need(body.count(x)==1,'exact original source hook');body=body.replace(x,y)
 undo=body
 for x,y in reversed(tuple(zip(BEFORE,AFTER))):
  need(undo.count(y)==1,'exact reversible source hook');undo=undo.replace(y,x)
 need(undo==original,'source inverse')
 return (s[:a]+body+s[b:]).encode()
def reconstruct(repo,ref):
 repo=Path(repo).resolve()
 need(git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checkout')
 for c,t in ((BASE,BASE_TREE),(CONTRACT,CONTRACT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'official exact review');git(repo,'merge-base','--is-ancestor',c,ref)
 raw=(repo/RUN).read_bytes();need(sha(raw)==RUN_SHA and raw==git(repo,'show',ref+':'+RUN),'exact runner')
 spec=importlib.util.spec_from_file_location('e06_r1_actual37',repo/RUN);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 cwd=Path.cwd();os.chdir(repo)
 try:
  _,_,_,overlay,manifest,fm,_,_,_,_=m.load(repo,ref);_,final=overlay.reconstruct(repo,ref)
 finally:os.chdir(cwd)
 need(m.mapsha(fm)=='c0bf450514700006fe9cddfbcd65bfe47892ad376084c9fa8196b51a14e40d66' and len(final)==37 and HELP not in final and not git(repo,'ls-tree',ref,'--',HELP),'exact E06 independent37')
 need(manifest['generated_epub_fixtures']['standard']['valid.epub']==FIXTURE,'exact known actual fixture')
 probe=(HERE/'E06R1LayoutProbe.swift').read_bytes();need(sha(probe)==PROBE_SHA,'exact diagnostic helper')
 new=transform(final[SHELF]);need(sha(new)==POST,"exact diagnostic shelf postimage");return {SHELF:new,HELP:probe},dict(baseMap=m.mapsha(fm),diagnostic={SHELF:sha(new),HELP:sha(probe)},fixture=FIXTURE,scope='simulator-only passive actual layout diagnostic; no source ranges')
def prepare(repo,ref,out):
 out=Path(out).resolve();repo=Path(repo).resolve()
 need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint external output')
 rows,manifest=reconstruct(repo,ref);out.mkdir(mode=0o700)
 for path,raw in rows.items():
  p=out/path;p.parent.mkdir(exist_ok=True);p.write_bytes(raw);p.chmod(0o644)
 (out/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,separators=(',',':')))
 return manifest
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--ref',required=True);p.add_argument('--out',required=True,type=Path);a=p.parse_args();print(json.dumps(prepare(a.repo,a.ref,a.out),sort_keys=True))
