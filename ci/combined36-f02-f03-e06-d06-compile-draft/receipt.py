"""Dormant exact aggregate compile receiver, same actual successful V2 gates."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import scope as s
PATH=s.PREVIOUS+'/receipt.py'
SHA='900f6bd4155dbbf08261956fd9e711e362c0dc47a621ab246f045a56e1f9e259'
def derive(raw):
 s.need(s.sha(raw)==SHA,'exact prior compile receiver')
 t=raw.decode()
 for a,b,n in ((s.PREVIOUS,s.FOLDER,2),('complete-minimal-app-share-xct-compile-only','complete-selected36-app-share-xct-compile-only',1),('F02 F03 PRIVATE MINIMAL COMPILE RECEIPT REJECTED','SELECTED36 PRIVATE COMPILE RECEIPT REJECTED',1)):
  s.need(t.count(a)==n,'exact prior receiver identity');t=t.replace(a,b)
 return t
exec(compile(derive(s.exact(s.ROOT,PATH,SHA)),__file__,'exec'),globals())
