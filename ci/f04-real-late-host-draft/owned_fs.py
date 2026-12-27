"""Exact no-follow directory-FD filesystem for one already verified disposable root."""
import os,secrets,stat
from pathlib import Path
def need(ok,msg):
 if not ok:raise ValueError(msg)
def stamp(s):return s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns
def identity(s):return s.st_dev,s.st_ino
def component(s):
 need(type(s) is str and s not in ('','.','..') and '/' not in s and '\0' not in s,'unsafe leaf');return s
class Tree:
 def __init__(self,path):
  self.path=Path(path);need(self.path.is_absolute() and self.path.resolve()==self.path,'canonical owned root')
  self.fd=self._absolute(self.path);self.ident=identity(os.fstat(self.fd))
 @staticmethod
 def _absolute(path):
  fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
  try:
   for n in path.parts[1:]:
    nxt=os.open(component(n),os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd);os.close(fd);fd=nxt
   return fd
  except BaseException:os.close(fd);raise
 def close(self):
  if self.fd is not None:os.close(self.fd);self.fd=None
 def verify(self):
  fd=self._absolute(self.path)
  try:need(self.fd is not None and identity(os.fstat(fd))==self.ident==identity(os.fstat(self.fd)),'owned root moved')
  finally:os.close(fd)
 def dir(self,parts):
  self.verify();fd=os.dup(self.fd)
  try:
   for p in parts:
    nxt=os.open(component(p),os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd);os.close(fd);fd=nxt
   return fd
  except BaseException:os.close(fd);raise
 def names(self,parts):
  fd=self.dir(parts)
  try:return set(os.listdir(fd))
  finally:os.close(fd)
 def exists(self,parts):
  fd=self.dir(parts[:-1])
  try:
   try:os.stat(component(parts[-1]),dir_fd=fd,follow_symlinks=False);return True
   except FileNotFoundError:return False
  finally:os.close(fd)
 @staticmethod
 def read_fd(fd,name,limit):
  name=component(name);f=os.open(name,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW,dir_fd=fd)
  with os.fdopen(f,'rb') as x:
   a=os.fstat(x.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,'unsafe owned leaf')
   raw=x.read(limit+1);b=os.fstat(x.fileno())
  need(len(raw)==a.st_size and stamp(a)==stamp(b)==stamp(os.stat(name,dir_fd=fd,follow_symlinks=False)),'unstable owned leaf')
  return raw,stamp(a)
 def read(self,parts,limit):
  fd=self.dir(parts[:-1])
  try:
   raw,s=self.read_fd(fd,parts[-1],limit);return raw,s
  finally:os.close(fd)
 @staticmethod
 def _temp(fd,raw,mode=0o600):
  leaf='.f04-owned-'+secrets.token_hex(16);f=os.open(leaf,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode,dir_fd=fd)
  try:
   with os.fdopen(f,'wb') as x:
    os.fchmod(x.fileno(),mode);x.write(raw);x.flush();os.fsync(x.fileno())
  except BaseException:
   os.unlink(leaf,dir_fd=fd);raise
  return leaf
 def create_dir(self,parts):
  fd=self.dir(parts[:-1])
  try:os.mkdir(component(parts[-1]),0o700,dir_fd=fd)
  finally:os.close(fd)
 def exclusive(self,parts,raw,limit,guard=lambda:None,guard_with_temp=None):
  need(type(raw) is bytes and 0<len(raw)<=limit,'bounded owned output');fd=self.dir(parts[:-1]);name=component(parts[-1]);tmp=None
  try:
   tmp=self._temp(fd,raw)
   if guard_with_temp is None:guard()
   else:guard_with_temp(tmp)
   again=self.dir(parts[:-1])
   try:need(identity(os.fstat(fd))==identity(os.fstat(again)),'output parent moved')
   finally:os.close(again)
   os.link(tmp,name,src_dir_fd=fd,dst_dir_fd=fd,follow_symlinks=False)
   os.unlink(tmp,dir_fd=fd);tmp=None
   need(self.read_fd(fd,name,limit)[0]==raw,'actual exclusive output mismatch')
  finally:
   if tmp is not None:os.unlink(tmp,dir_fd=fd)
   os.close(fd)
 def replace(self,parts,expected,value,guard):
  need(type(expected) is type(value) is bytes and expected!=value and 0<len(expected)==len(value)<=256,'only exact same-length fixture')
  fd=self.dir(parts[:-1]);name=component(parts[-1]);tmp=None
  try:
   prior,s=self.read_fd(fd,name,256);need(prior==expected,'unexpected original preimage')
   mode=stat.S_IMODE(s[2]);need(mode&0o7000==0,'special source mode')
   tmp=self._temp(fd,value,mode);guard()
   again=self.dir(parts[:-1])
   try:need(identity(os.fstat(fd))==identity(os.fstat(again)),'source parent moved')
   finally:os.close(again)
   need(self.read_fd(fd,name,256)==(expected,s),'actual original changed before replace')
   os.replace(tmp,name,src_dir_fd=fd,dst_dir_fd=fd);tmp=None
   need(self.read_fd(fd,name,256)[0]==value,'actual replacement changed')
  finally:
   if tmp is not None:os.unlink(tmp,dir_fd=fd)
   os.close(fd)
 def remove_exact(self,parts,expected,guard):
  fd=self.dir(parts[:-1]);name=component(parts[-1])
  try:
   prior=self.read_fd(fd,name,1024);need(prior[0]==expected,'unexpected owned removal preimage')
   guard();again=self.dir(parts[:-1])
   try:need(identity(os.fstat(fd))==identity(os.fstat(again)),'remove parent moved')
   finally:os.close(again)
   need(self.read_fd(fd,name,1024)==prior,'owned removal preimage moved')
   os.unlink(name,dir_fd=fd)
  finally:os.close(fd)
