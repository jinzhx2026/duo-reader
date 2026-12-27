"""Read-only formal DOCX snapshot verifier; no device lookup or raw media access."""
import argparse,hashlib,json,os,plistlib,stat
from pathlib import Path
DOC='f25eba022b3545150b0073cd4c1b92a0b8ec857fd103dbc584af3271de551898'
FILENAME=DOC+'.docx'
FOLDER='Library/Application Support/Collection'
PREFS='Library/Preferences/com.jin.duoreader.plist'
KEY='owned.'+DOC+'.paragraph'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def read(root,relative,cap):
 p=root
 for item in Path(relative).parts:
  p=p/item
  need(not p.is_symlink(),'linked path refused')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  identity=os.fstat(fd)
  need(stat.S_ISREG(identity.st_mode) and identity.st_nlink==1 and identity.st_size<=cap,'not bounded regular snapshot')
  with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(cap+1)
  after=os.fstat(fd)
  need(len(raw)==identity.st_size and len(raw)<=cap and (identity.st_dev,identity.st_ino,identity.st_mtime_ns,identity.st_size)==(after.st_dev,after.st_ino,after.st_mtime_ns,after.st_size),'snapshot changed')
  return raw
 finally:os.close(fd)
def fields(pairs):
 d={}
 for k,v in pairs:
  need(k not in d,'duplicate catalog key')
  d[k]=v
 return d
def snapshot(root,ordinal):
 need(type(ordinal) is int and 10<=ordinal<=25,'not expected nonzero reader anchor')
 root=Path(root)
 need(not root.is_symlink() and root.is_dir(),'not a staged snapshot')
 root=root.resolve()
 original=read(root,FOLDER+'/'+FILENAME,834603)
 need(len(original)==834603 and hashlib.sha256(original).hexdigest()==DOC,'original bytes drift')
 idx=json.loads(read(root,FOLDER+'/index.json',1<<20),object_pairs_hook=fields)
 volumes=idx.get('volumes') if isinstance(idx,dict) else None
 need(type(volumes) is list and len(volumes)==1 and type(volumes[0]) is dict and idx.get('removed') in (None,[]),'expected one catalog entry in isolated case')
 row=volumes[0]
 need(all(row.get(k)==v for k,v in dict(id=DOC,title='HarborAnchor',file=FILENAME,source=None).items()),'catalog/source identity drift')
 prefs=plistlib.loads(read(root,PREFS,4<<20));need(type(prefs) is dict and type(prefs.get(KEY)) is int and prefs[KEY]==ordinal,'saved paragraph not exact')
 return dict(original_sha256=DOC,catalog_count=1,paragraph=ordinal)
def pair(before,after,ordinal):
 a,b=Path(before),Path(after)
 need(a.resolve()!=b.resolve(),'require separate snapshot roots')
 return {'before':snapshot(a,ordinal),'after':snapshot(b,ordinal),'actualNative':False,'callbackProved':False,'visualProved':False,'ownershipProved':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('before');p.add_argument('after');p.add_argument('ordinal',type=int);a=p.parse_args();print(json.dumps(pair(a.before,a.after,a.ordinal),sort_keys=True))
