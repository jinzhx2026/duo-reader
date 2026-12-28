"""Synthetic descriptor and ordered ACK model; not a Darwin/native observer."""
from pathlib import Path
import os,stat,tempfile,unittest
NONCE=b"12345678-1234-4ABC-8DEF-123456789ABC"
ORDER=(("baseline","picked"),("cancel-1","cancelled"),("cancel-2","cancelled"),("settled",None))
def gate(stage,event,claimed,previous,now,expires,cancelled,valid_snapshot):
    return not cancelled and valid_snapshot and previous<now<=expires and any(
        (stage,event)==pair and claimed==i for i,pair in enumerate(ORDER))
def read(path,expect):
    try:fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    except OSError:return False
    try:
        a=os.fstat(fd)
        if not stat.S_ISREG(a.st_mode) or a.st_size!=36 or a.st_nlink!=1:return False
        b=os.read(fd,37);z=os.fstat(fd)
        stamp=lambda v:(v.st_dev,v.st_ino,v.st_mode,v.st_nlink,v.st_size,v.st_mtime_ns,v.st_ctime_ns)
        return len(b)==36 and b==expect and stamp(a)==stamp(z)
    finally:os.close(fd)
class Check(unittest.TestCase):
    def test_descriptors(self):
        with tempfile.TemporaryDirectory() as d:
            box=Path(d); ok=box/'ok';ok.write_bytes(NONCE)
            self.assertTrue(read(ok,NONCE))
            for name,value in [('short',NONCE[:-1]),('long',NONCE+b'x'),('wrong',b'x'*36)]:
                p=box/name;p.write_bytes(value)
                self.assertFalse(read(p,NONCE))
            (box/'symlink').symlink_to(ok);self.assertFalse(read(box/'symlink',NONCE))
            os.mkfifo(box/'fifo');self.assertFalse(read(box/'fifo',NONCE))
            self.assertFalse(read(box/'missing',NONCE))
            os.link(ok,box/'hardlink');self.assertFalse(read(ok,NONCE))
            self.assertFalse(read(box,NONCE))
    def test_gate(self):
        for index,(stage,event) in enumerate(ORDER):
            self.assertTrue(gate(stage,event,index,1,2,3,False,True))
        for row in [('cancel-1','picked',1,1,2,3,False,True),
                    ('cancel-1','cancelled',0,1,2,3,False,True),
                    ('baseline','picked',0,2,2,3,False,True),
                    ('baseline','picked',0,1,4,3,False,True),
                    ('baseline','picked',0,1,2,3,True,True),
                    ('baseline','picked',0,1,2,3,False,False)]:
            self.assertFalse(gate(*row))
if __name__=='__main__':unittest.main()
