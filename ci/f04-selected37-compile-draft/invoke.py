"""Exact previously successful compile runner, new selected37 identity only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import scope as s
PATH=s.PRIOR+'/invoke.py';SHA='35f4a48b037c30b5846c0c02e6b2dff5ba9bfcac6d7837a34c7d3fa8280912f4'
def derive(raw):
 s.need(s.sha(raw)==SHA,'exact actual selected36 V2 invocation adapter');t=raw.decode()
 for a,b in (('COMBINED36-F02-F03-E06-D06-APP-COMPILE-2','F04-SELECTED37-APP-COMPILE-1'),('actual36-four-selected-paths-compile-only-no-native-tests','actual-selected37-single-f04-addition-compile-only-no-native-tests')):
  s.need(t.count(a)==1,'exact invocation identity');t=t.replace(a,b)
 return t
exec(compile(derive(s.exact(s.ROOT,PATH,SHA,s.ACTUAL)),__file__,'exec'),globals())
