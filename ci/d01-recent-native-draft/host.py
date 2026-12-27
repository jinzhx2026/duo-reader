"""Pinned E07 nonce transport adapted only to D01 actual raw source state."""
import importlib.util,sys,types
from pathlib import Path
import state as s
OLD='ci/e07-consent-ui-draft/host.py';SHA='20df579fd673a32bd6b5c61392f34cbb6cfea58baac6da9810fafe75fb9bbe7d'
CASE='DuoReaderUITests/D01RecentFallbackUITests/testPhoneFallbackFourAndActualTwoRecentNoFill'
def once(raw,a,b):
 s.need(raw.count(a)==1,'exact host transform anchor');return raw.replace(a,b,1)
def derive(repo,raw):
 s.need(s.sha(raw)==SHA,'exact host source')
 source=raw.decode().replace('E07','D01').replace('e07-state','d01-state').replace('e07-consent-','d01-history-').replace('e07_','d01_')
 source=once(source,'DuoReaderUITests/LocalInsightConsentUITests/testNormalConsentRevocationWithoutInference',CASE)
 source=once(source,'''  def snapshot(self):
   self.app(BUNDLE,'app');root=self.app(BUNDLE,'data');p=root/'Library/Preferences'/(BUNDLE+'.plist');h.exact_path(p,root)
   raw=h.read(root,p,4<<20) if p.exists() else b''
   return raw,s.snapshot(raw)
  def preflight(self):
   _,snap=self.snapshot();s.need(snap=={'token':None,'records':{}},'not fresh D01 app preferences')''','''  def snapshot(self):
   self.app(BUNDLE,'app');root=self.app(BUNDLE,'data');p=root/'Library/Preferences'/(BUNDLE+'.plist');h.exact_path(p,root)
   if hasattr(self,'data_root'):s.need(root==self.data_root,'actual app data container drift')
   self.data_root=root
   prefs=h.read(root,p,2<<20) if p.exists() else b''
   d=root/'tmp';h.exact_path(d,root);groups=list(d.glob('FiveRacks-*'))
   s.need(len(groups)==1,'exactly one actual fresh fixture catalog')
   fixture=groups[0];h.exact_path(fixture,root);s.uid(fixture.name.removeprefix('FiveRacks-'))
   catalog=h.read(root,fixture/'index.json',128<<10);original=h.read(root,fixture/'sample99.txt',4096)
   s.need({n.name for n in fixture.glob('*.txt')}=={'sample99.txt'},'unexpected actual original fixture')
   raw=s.canonical(dict(container=root.name,fixture=fixture.name,prefs=s.blob(prefs),catalog=s.blob(catalog),original=s.blob(original)))
   return raw,s.snapshot(raw)
  def preflight(self):
   import plistlib
   self.app(BUNDLE,'app');root=self.app(BUNDLE,'data');self.data_root=root;p=root/'Library/Preferences'/(BUNDLE+'.plist');h.exact_path(p,root)
   prefs=plistlib.loads(h.read(root,p,2<<20),dict_type=s.UniqueDict) if p.exists() else {}
   s.need(not any(k.startswith(('test.recents.','test.order.','reader.sample.','owned.')) or k=='library.personalShelf.v1' for k in prefs),'preseeded D01 history/records')
   d=root/'tmp';h.exact_path(d,root);s.need(not list(d.glob('FiveRacks-*')),'preexisting D01 fixture')''')
 # Actual UserDefaults disk value may lag the visual card row. Bounded passive
 # polling until the exact expected stage stabilizes, not forced synchronization.
 source=once(source,'''  self.guard();h=self.h;prefs,snap=self.native.snapshot();time.sleep(.25);s.need((prefs,snap)==self.native.snapshot(),'actual D01 prefs not stable')
  p,raw,nonce,t,mtime,mode=r;rows=dict(self.rows,**{stage:dict(mode=mode,snapshot=snap)});s.validate_prefix(rows)''','''  self.guard();h=self.h;p,raw,nonce,t,mtime,mode=r;deadline=min(time.monotonic()+20,self.deadline)
  while True:
   self.guard();prefs,snap=self.native.snapshot();time.sleep(.25)
   stable=(prefs,snap)==self.native.snapshot()
   rows=dict(self.rows,**{stage:dict(mode=mode,snapshot=snap)})
   if stable:
    try:s.validate_prefix(rows)
    except ValueError:pass
    else:break
   s.need(time.monotonic()<deadline and time.time()-t<70,'actual D01 stable stage not observed')
   time.sleep(.25)''')
 return source
def load(repo):
 repo=Path(repo).resolve();p=repo/OLD;raw=p.read_bytes()
 import subprocess
 s.need(raw==subprocess.check_output(['git','-C',str(repo),'show','HEAD:'+OLD],timeout=30),'exact tracked old host')
 m=types.ModuleType('d01_host_adapter');m.__file__=str(p);exec(compile(derive(repo,raw),str(p),'exec'),m.__dict__)
 return m
