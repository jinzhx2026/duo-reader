"""Re-run exact selected36 source/synthetic receipt tests against V2 aliases."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import scope as s
path=s.V1+'/test_source.py'
raw=s.exact(s.ROOT,path,'c46bdd8173fc717a7c9ddff085457318faf8e12fefab6b32797b884c2825d405',s.FREEZE)
exec(compile(raw,__file__,'exec'),globals())
