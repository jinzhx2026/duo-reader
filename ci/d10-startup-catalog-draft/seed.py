"""Future host-only prelaunch synthetic seeding. No CLI; no automatic native call."""
import os,platform,plistlib,re,stat
from pathlib import Path
import fixture as f
BUNDLE='com.jin.duoreader'
def write_fixture(container,kind):
 """Internal path-only primitive; only after independent fresh lease proof."""
 container=Path(container);f.need(container.is_absolute() and container.resolve()==container and container.is_dir(),'exact app data container')
 flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
 current=os.open(container,flags)
 try:
  # Never reuse any Collection folder, even empty. No overwrite/deletion.
  for component in ('Library','Application Support'):
   try:os.mkdir(component,mode=0o700,dir_fd=current)
   except FileExistsError:pass
   nxt=os.open(component,flags,dir_fd=current);os.close(current);current=nxt
  os.mkdir('Collection',mode=0o700,dir_fd=current);nxt=os.open('Collection',flags,dir_fd=current);os.close(current);current=nxt
  for name,raw in f.files(kind).items():
   f.need(Path(name).name==name,'unsafe seed member')
   fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=current)
   with os.fdopen(fd,'wb') as out:out.write(raw);out.flush();os.fsync(out.fileno())
 finally:os.close(current)
 return f.capture(container,kind,f.STAGES[kind][0])
def seed_fresh(native,lease,kind):
 """Requires future actual V2 dedicated lease and exact installed binary adapter.

 Caller MUST establish actual new unique UUID before any app/test invocation,
 no target process running, one fresh install, and capture preinstall inventory.
 The first XCTest also requires app.state == .notRunning. This helper does
 not create, boot, install, launch, terminate, reset or delete anything.
 """
 f.need(platform.system()=='Darwin' and platform.machine()=='arm64','future native Mac only')
 f.need(lease.issued is True and native.udid==lease.udid and native.name==lease.name and re.fullmatch(r'DuoD10Boundary-[0-9a-fA-F-]{36}',lease.name),'exact fresh dedicated lease')
 f.need(re.fullmatch(r'[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}',lease.udid),'canonical dedicated UUID')
 root=Path(native.device());f.need(root.parts[-2:]==(lease.udid,'data') and root.resolve()==root,'actual fresh device data root')
 native.app(BUNDLE,'app') # existing exact installed binary identity gate
 container=Path(native.app(BUNDLE,'data'));f.need(container.parent==root/'Containers/Data/Application' and container.resolve()==container,'exact actual container')
 meta=plistlib.loads(f.read(container,container/'.com.apple.mobile_container_manager.metadata.plist',1<<20))
 f.need(meta.get('MCMMetadataIdentifier')==BUNDLE,'exact app container metadata')
 prefs=container/'Library/Preferences'/(BUNDLE+'.plist')
 f.need(not os.path.lexists(prefs),'not a fresh unlaunched app preference container')
 f.need(not os.path.lexists(container/'Library/Application Support/Collection'),'existing collection: refuse seeding')
 seed=write_fixture(container,kind)
 f.need(Path(native.app(BUNDLE,'data'))==container and Path(native.device())==root,'actual app data identity drift')
 return seed
