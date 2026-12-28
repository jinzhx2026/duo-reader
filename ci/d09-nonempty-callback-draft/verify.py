"""Exact dormant callback observer/case patches and synthetic contract only."""
import hashlib, importlib.util, subprocess as sp, sys, tempfile, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
REF='b7facb58196962aa38d612b36127b0c57fb99816'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok):
    if not ok: raise ValueError('D09 exact callback draft mismatch')
def source(repo,path,digest):
    b=sp.check_output(['git','--no-replace-objects','-C',str(repo),'show',REF+':'+path],timeout=30)
    need(sha(b)==digest);return b
def main(repo):
    pairs=[
        ('DuoReader/PersonalShelf.swift','PersonalShelf.swift','DELEGATE_OBSERVER.review.diff','baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89','259d0acc9268716bebb09958e1be783ba25eb6cf7fb5c64f012cedfd2a92c58c'),
        ('ci/d09-nonempty-cancel-draft/FilesNonemptyCancelTests.swift','FilesNonemptyCancelTests.swift','SESSION_WIRING.review.diff','53a4faf56a968a9bfb67fc6a908825b75b26c7ffc30ee0d32322f24d8d98efdf','33539583f3801e1a9f65d9877cc1df1ad1de97fb66a83200f75963e924647e68')]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        for path,name,patch,pre,post in pairs:
            before=source(repo,path,pre);f=root/name;f.write_bytes(before)
            for reverse in (False,True):
                sp.run(['git','apply',*(['-R'] if reverse else []),str(HERE/patch)],cwd=root,check=True,capture_output=True,timeout=15)
                need(sha(f.read_bytes())==(pre if reverse else post))
    old=source(repo,'ci/d09-nonempty-cancel-draft/test_nonempty.py','699eebd04a04ccfe92bdd99b3bfcc89753117674b5a6e27d84bede34fe6581e0')
    prefix={'__name__':'exact_frozen_state_model'}
    exec(compile(old,'exact_frozen_state_model.py','exec'),prefix)
    current=(HERE/'callbacks.py').read_bytes()
    need(sha(current)=='bfd9f3fd8d579b3fd4b7baf14d8c8640a643627fa25194092164a857e7dbdd8c')
    ctx={'__name__':'callback_model','verify':prefix['verify'],'fixtures':prefix['fixtures']}
    exec(compile(current,'callback_model.py','exec'),ctx)
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(ctx['CallbackTests'])
    need(suite.countTestCases()==17)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful(): raise SystemExit(1)
    print('D09 CALLBACK EXACT SOURCE APPLY/REVERSE; 17 SYNTHETIC TESTS; NO SWIFT OR APP')
if __name__=='__main__':main(Path(sys.argv[1]).resolve(strict=True))
