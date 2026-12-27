"""Exact source-only E02 ordinary phone route; no product or tap changes."""
import argparse,hashlib,importlib.util,os,subprocess as sp
from pathlib import Path
ACT='7cc0432a30491c6fe59aeb9cf8df387be2bfc76e';TREE='d2697b9c096d85bc2422db16e26c4bd4f766e40a'
OLD='ci/e02-canvas-geometry-native-draft/adapter.py';OLD_SHA='a17eae73f7e138346359cc11f50a376278e534e5020aa6b98c9007c2ebf70e3f'
RUN='ci/combined35-compile-draft/run.py';RUN_SHA='19d5b0f81ff80fc7697ad143f4b2cc325fa1cf7e9c4a3b6580e9ab0db8f18fe8'
BASE='a1d19b138251643158f6449e1011b2585f084a90e31936266562175228a82b6f';GENERATED='3d3eba1ed153f80ec7ee2c2efc10b1ac53efb3203b218c466c7524bded7b4dfe'
POST='bafb5a01676e96d9bcb62fe77966fb270334acdf2f61b5090900cb0bae87f2da';GEN_POST='38704c5cc8e8ef334c21d91757a115b5af97989aeae72205a5e360333b9fe43e'
FLAGS=b'    private let flags = ["-reader", "-nosplash", "-hingeFeedback", "-flowTest", "-folioLab", "-edition=reader.sample.mist", "-e02CanvasProbe"]'
PHONE=FLAGS.replace(b', "-folioLab"',b'')
PINS={'DuoReader/HingeBookWindow.swift':'8770c001807f378f4c3aa0506c2f7a612a46d8e9a63dde2e637dbda2ea7d301b','DuoReader/ShelfView.swift':'1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8','DuoReader/ReaderScreen.swift':'0a15a1036836b55a3dc5cb0a2e9c6a5e1bd3817b12302615e7de412ae2174b91','DuoReader/ContinuousReader.swift':'b457289f3fe1c0f7e5afcbaac1e07c77eab3c0512ba16db127d4952dd72c6757','DuoReader/SpreadReader.swift':'14046b24fbcd0c716b7aa4d2153794264bc651f52a9d88bce7163b3f40c33cde'}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,h):
 p=repo/n;b=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(b)==h and b==git(repo,'show',ACT+':'+n)==git(repo,'show','HEAD:'+n),'exact source '+n);return p
def load(p,name):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def transform(raw,generated=False,check=True):
 need(sha(raw)==(GENERATED if generated else BASE) and raw.count(FLAGS)==1,'exact old diagnostic test and shared flag')
 updated=raw.replace(FLAGS,PHONE,1)
 need(updated.count(PHONE)==1 and updated.replace(PHONE,FLAGS,1)==raw,'exact one launch flag inverse')
 if check:need(sha(updated)==(GEN_POST if generated else POST),'exact unscaled successor postimage')
 return updated
def source(repo):
 repo=Path(repo).resolve();need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==TREE,'exact actual geometry activation');git(repo,'merge-base','--is-ancestor',ACT,'HEAD')
 ref=git(repo,'rev-parse','HEAD').decode().strip();old=os.getcwd()
 try:
  os.chdir(repo);r=load(exact(repo,RUN,RUN_SHA),'e02_ordinary_combined');c=r.module(ref);_,_,_,f,_,g,_=c.load(repo,ref);_,rows=f.reconstruct(repo,ref)
  bytes0={n:rows.get(n) if n in rows else g.blob(repo,ref,n) for n in PINS}
  need({n:sha(b) for n,b in bytes0.items()}==PINS,'exact actual combined35 route inputs')
  hinge=bytes0['DuoReader/HingeBookWindow.swift'];shelf=bytes0['DuoReader/ShelfView.swift'];reader=bytes0['DuoReader/ReaderScreen.swift']
  for a in (b'if ProcessInfo.processInfo.arguments.contains("-folioLab") {',b'let scale = min(host.size.width / size.width, (host.size.height - 100) / size.height)',b'.scaleEffect(scale)',b'CGSize(width: 951, height: 669)',b'@State private var step = 0',b'content(viewport, window.safeAreaInsets)'):need(a in hinge,'actual route/scale anchor')
  for a in (b'contains("-reader") && !ContentView.openingLab ? sampleBooks[0] : nil',b'HingeBookWindow { viewport, insets in'):need(a in shelf,'ordinary actual reader entry')
  for a in (b'launch.contains("-edition=" + $0.storageKey)',b'if snapshot, args.contains("-flowTest")',b'if snapshot && args.contains("-folioLab") && !args.contains("-flowTest")',b'ContinuousReader(source: book, viewport: viewport'):need(a in reader,'same curated reader/fresh/cold record semantics')
  a=load(exact(repo,OLD,OLD_SHA),'e02_prior_actual_geometry');a.verify_freeze(ref);raw=a.c.verify(repo);a.configure_all()
  base=a.c.regular(repo/a.c.TEST);generated=a.a.h.generate(base)
  return raw,generated
 finally:os.chdir(old)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();raw,gen=source(a.repo);new=transform(gen,True);transform(raw)
 if a.out:
  dst=a.out.resolve();need(not dst.is_relative_to(a.repo.resolve()),'isolated output');dst.write_bytes(new)
 print('E02_ORDINARY_PHONE_SOURCE_ONLY_OK',sha(new))
