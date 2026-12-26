"""Private stable ciphertext identity, prints only validated hex on success."""
import hashlib,os,stat,sys
from pathlib import Path
LIMIT=2<<30
HEADER=b'age-encryption.org/v1\n-> X25519'
def digest(path):
    p=Path(path)
    if not p.is_absolute() or p.resolve()!=p:raise ValueError('unsafe ciphertext path')
    fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno())
        if not (stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_mode&0o077==0 and 31<a.st_size<=LIMIT):raise ValueError('unsafe ciphertext')
        head=f.read(len(HEADER))
        if head!=HEADER:raise ValueError('invalid ciphertext header')
        h=hashlib.sha256(head);count=len(head)
        for chunk in iter(lambda:f.read(1<<20),b''):
            count+=len(chunk)
            if count>LIMIT:raise ValueError('ciphertext bound')
            h.update(chunk)
        b=os.fstat(f.fileno())
    if count!=a.st_size or (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)!=(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns,b.st_ctime_ns):raise ValueError('ciphertext changed')
    c=p.lstat()
    if (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)!=(c.st_dev,c.st_ino,c.st_size,c.st_mtime_ns,c.st_ctime_ns):raise ValueError('ciphertext path changed')
    return h.hexdigest()
if __name__=='__main__':
    try:
        if len(sys.argv)!=2:raise ValueError('one ciphertext required')
        value=digest(sys.argv[1])
    except Exception:raise SystemExit(2)
    print(value)
