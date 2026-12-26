"""Frozen six-test prefix fixture after its exact source was committed."""
import hashlib,sys
from pathlib import Path
PATH='ci/knowledge-two-files-callback-prefix-v2-draft/test_prefix.py'
SHA='dc8345ff7973b46eb73d1deac53ed9148bafc220589e1a9007ee5ca8c4fd2c2c'
if __name__=='__main__':
    root=Path(sys.argv[1]).resolve();p=root/PATH;raw=p.read_bytes()
    if p.resolve()!=p or hashlib.sha256(raw).hexdigest()!=SHA:raise RuntimeError('exact frozen prefix regression source required')
    text=raw.decode();needle="'commit','-qm','offline K2 v2 source only'"
    if text.count(needle)!=1:raise RuntimeError('exact synthetic local commit anchor drift')
    # Once the v2 source is tracked, copying identical bytes into its
    # isolated local fixture is an empty commit. Preserve same synthetic
    # exact child identity and all six tests; no remote or runtime change.
    text=text.replace(needle,"'commit','--allow-empty','-qm','offline K2 v2 source only'")
    sys.path.insert(0,str(p.parent));globals()['__file__']=str(p)
    exec(compile(text,str(p),'exec'),globals())
