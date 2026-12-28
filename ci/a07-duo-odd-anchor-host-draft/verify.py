"""Exact host-test-only A07 Duo nonzero anchor review."""
import hashlib,subprocess as sp,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REF='f549701c7f732165066da2941fc3d40ec8e8fa63'
OLD='5c694eb33f7fde07f140422426017af0204f7e2c05224177b2f3c7a97baf041f'
NEW='af890b9a7e84d79c97be2753727a36df60e4af3e8b57f233ee4b2976c8c7a925'
PINS={
 'ci/a07-progress-preview-draft/progress-preview-after-third-batch.patch':'06765d19eeea39b638b7a0aadf250cd96d0cb93c17e3984ba9d8a2449ccef647',
 'DuoReader/ReaderLayout.swift':'bbbb19ece7feccdeda32f6e30ef46f73dc7691626114ea06693daf724d857e54',
 'DuoReader/ReadingWindow.swift':'283af67148adc1935d3647b3dd2e8d05cf2cd2c711884a03e42c03f7d421a462',
 'DuoReader/ReadingRecord.swift':'40c79d5555da9e434909d1d8bac2b9c154ac77b8a302c0487e07d2e133402061'}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok):
    if not ok:raise ValueError('exact A07 source mismatch')
def source(repo,path,digest):
    raw=sp.check_output(['git','--no-replace-objects','-C',str(repo),'show',REF+':'+path],timeout=60)
    need(sha(raw)==digest);return raw
def main(repo):
    prior=source(repo,'ci/a07-progress-preview-draft/ProgressPreviewDisplayTests.swift',OLD)
    for p,h in PINS.items():source(repo,p,h)
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);f=root/'ProgressPreviewDisplayTests.swift';f.write_bytes(prior)
        patch=HERE/'DUO_ODD_ANCHOR_HOST.review.diff'
        for reverse in (False,True):
            sp.run(['git','apply',*(['-R'] if reverse else []),str(patch)],cwd=root,check=True,capture_output=True,timeout=15)
            need(sha(f.read_bytes())==(OLD if reverse else NEW))
        need(f.read_bytes()==prior)
    print('A07 DUO ODD ANCHOR HOST SOURCE EXACT APPLY/REVERSE; NO SWIFT OR APP')
if __name__=='__main__':main(Path(sys.argv[1]).resolve(strict=True))
