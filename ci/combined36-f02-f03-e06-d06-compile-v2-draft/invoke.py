"""Selected36 V2 exact prior compile-only commands with corrected collector aliases."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import scope as s
PATH=s.PREVIOUS+'/invoke.py'
SHA='c57db5ed96cf2509410fcc667795aad9bb8d68089e332ae84c4c153f88c948d4'
def derive(raw):
 s.need(s.sha(raw)==SHA,'exact prior compile adapter')
 t=raw.decode()
 for a,b in (("SCHEMA='F02-F03-MINIMAL-APP-COMPILE-2'","SCHEMA='COMBINED36-F02-F03-E06-D06-APP-COMPILE-2'"),("SCOPE='two-app-source-paths-actual-compile-only-no-native-tests'","SCOPE='actual36-four-selected-paths-compile-only-no-native-tests'")):
  s.need(t.count(a)==1,'exact prior compile identity');t=t.replace(a,b)
 return t
exec(compile(derive(s.exact(s.ROOT,PATH,SHA)),__file__,'exec'),globals())
