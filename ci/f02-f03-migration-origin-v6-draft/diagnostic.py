"""V6 exact historical migration sender with only failure-localization admission."""
from pathlib import Path
import bind
def once(raw,a,b):
 bind.need(raw.count(a)==1,'exact V5 sender anchor');return raw.replace(a,b)
def derive(mods):
 d=mods['diagnostic'];s=mods['support'];raw=d.derive(s.prior_bytes('diagnostic.py',d.SHA))
 raw=once(raw,'b,h,life,replay=s.modules(repo);h.need','b,h,life,replay=s.modules(repo);localize.install(repo,s,b,h,life);h.need')
 raw=once(raw,'bootInventoryVersion=s.BOOT_VERSION,bootEvidence=[]','bootInventoryVersion=s.BOOT_VERSION,runnerFailureOriginVersion=V6_VERSION,bootEvidence=[]')
 return raw
def diagnostic(repo,root,out,run,commit):
 repo=Path(repo).resolve();bind.tracked(repo,commit);mods,loc=bind.load(repo);old=mods['diagnostic']
 env=dict(old.__dict__,localize=loc,V6_VERSION=bind.VERSION)
 exec(compile(derive(mods),old.__file__,'exec'),env)
 return env['diagnostic'](repo,root,out,run,commit)
