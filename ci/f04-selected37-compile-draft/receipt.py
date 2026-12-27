"""Independent actual selected37 compile receiver, not UI/native test."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import scope as s
PATH=s.PRIOR+'/receipt.py';SHA='cec93fac0f90273d68563e5820d85593bc28008ac91f71c26804be9db2b06799'
def derive(raw):
 s.need(s.sha(raw)==SHA,'exact actual selected36 V2 receiver');t=raw.decode()
 for a,b in (('complete-selected36-app-share-xct-compile-only','complete-f04-selected37-app-share-xct-compile-only'),('SELECTED36 V2 PRIVATE COMPILE RECEIPT REJECTED','F04 SELECTED37 PRIVATE COMPILE RECEIPT REJECTED')):
  s.need(t.count(a)==1,'exact receiver identity');t=t.replace(a,b)
 return t
exec(compile(derive(s.exact(s.ROOT,PATH,SHA,s.ACTUAL)),__file__,'exec'),globals())
