"""Only the exact disposable imported TXT leaf; no archive/catalog/record writes."""
import os,stat,uuid
from pathlib import Path
from contextlib import contextmanager
import support as s
def identity(st):return (st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_size,st.st_ctime_ns,st.st_mtime_ns)
@contextmanager
def directory(container):
 container=Path(container);s.need(container.is_absolute() and container.resolve()==container and container.is_dir(),'verified owned container')
 flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_DIRECTORY|os.O_CLOEXEC
 fd=os.open(container,flags)
 try:
  s.need(identity(os.fstat(fd))==identity(container.lstat()),'same owned container')
  folder=container
  for part in ('Library','Application Support','Collection'):
   folder=folder/part;child=os.open(part,flags,dir_fd=fd);os.close(fd);fd=child
   s.need(identity(os.fstat(fd))==identity(folder.lstat()) and folder.resolve()==folder,'exact confined real archive directory')
  yield fd,folder
 finally:os.close(fd)
def read(fd,leaf,limit):
 try:st=os.stat(leaf,dir_fd=fd,follow_symlinks=False)
 except FileNotFoundError:return None,None
 s.need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=limit,'unsafe disposable leaf')
 f=os.open(leaf,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fd)
 with os.fdopen(f,'rb') as file:
  a=os.fstat(file.fileno());s.need(identity(a)==identity(st),'leaf changed before read');raw=file.read(limit+1);b=os.fstat(file.fileno())
 s.need(len(raw)==st.st_size and identity(a)==identity(b)==identity(os.stat(leaf,dir_fd=fd,follow_symlinks=False)),'leaf changed during read')
 return raw,identity(st)
def check_root(fd,folder):
 s.need(folder.resolve()==folder and identity(os.fstat(fd))==identity(folder.lstat()),'actual confined directory changed')
def perform(container,contract,stage,expected,guard):
 """guard() rechecks same owned app/runner/device/process + exact raw state.
 Called only after observed normal background request, no external paths.
 A hostile same-leaf race cannot be made transactionally conditional; never
 follows a symlink or writes a different leaf or recursively deletes."""
 s.need(stage in contract.MUTATIONS,'only three explicit fixture operations')
 old,new=contract.MUTATIONS[stage];s.need(expected==old and (old is None or old in (contract.TXT,contract.ALT)) and (new is None or new in (contract.TXT,contract.ALT)),'known actual synthetic bytes')
 leaf=contract.FILE;s.need(leaf==contract.DIGEST+'.txt' and Path(leaf).name==leaf,'exact synthetic basename')
 with directory(container) as (fd,folder):
  check_root(fd,folder);prior,stamp=read(fd,leaf,len(contract.TXT))
  s.need(prior==old,'exact prior disposable leaf');guard();check_root(fd,folder)
  s.need(read(fd,leaf,len(contract.TXT))==(prior,stamp),'exact prior leaf still stable')
  tmp=None
  try:
   if new is None:
    os.unlink(leaf,dir_fd=fd) # only known alternate leaf; never recurse/follow.
   else:
    tmp='.k2note-'+uuid.uuid4().hex
    f=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=fd)
    with os.fdopen(f,'wb') as out:out.write(new);out.flush();os.fsync(out.fileno())
    check_root(fd,folder);s.need(read(fd,leaf,len(contract.TXT))==(prior,stamp),'exact prior leaf before commit')
    if old is None:
     os.link(tmp,leaf,src_dir_fd=fd,dst_dir_fd=fd,follow_symlinks=False);os.unlink(tmp,dir_fd=fd);tmp=None
    else:
     os.replace(tmp,leaf,src_dir_fd=fd,dst_dir_fd=fd);tmp=None
   check_root(fd,folder);actual,_=read(fd,leaf,len(contract.TXT));s.need(actual==new,'exact actual post-mutation bytes')
  finally:
   if tmp is not None:os.unlink(tmp,dir_fd=fd)
 return new
