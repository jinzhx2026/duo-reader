"""Exact dormant request isolation source mapping, not App execution."""
from pathlib import Path
import hashlib, subprocess as sp, sys, tempfile
HERE=Path(__file__).resolve().parent
MAP='6e3ff871433cc47056933fefa23cf32dbf378a72'
REVIEW='20bddffb0c16ac467b024e99afc4627a7adc2e8c'
PRE='48d681cae3e88c6ab533fb0d91ca7d27b312412b575143e89e9a3d217854e917'
MID='b59a0e682423c828f808c4dbbe7bccd4e4fe673de8af1b6036baf8649f9431a8'
POST='4b45ad03a5b6c124df5d52b5c20080f5ba2f652bbb2b718853855c89ee03e59a'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok):
    if not ok: raise ValueError('exact request isolation source mismatch')
def fetch(repo,ref,path,wanted):
    b=sp.check_output(['git','--no-replace-objects','-C',str(repo),'show',ref+':'+path],timeout=60)
    need(sha(b)==wanted);return b
def main(repo):
    mapper=fetch(repo,MAP,'ci/markdown-archive-recovery-nofollow-product-mapping-draft/derive.py','280c349c1e8c4beadf4447508fd4e9b14751b9a305dbd8a210b4559c0882ee16')
    ctx={'__name__':'exact_standalone_mapping'};exec(compile(mapper,'exact_standalone_mapping.py','exec'),ctx)
    _,out=ctx['derive'](repo)
    before=out['DuoReader/MarkdownVolume.swift']
    need(sha(before)==PRE)
    patch=fetch(repo,REVIEW,'ci/markdown-files-reader-handoff-draft/MARKDOWN_READER_MODE.review.diff','06470ef2c47e35b256b7aff9b62eafdbb4c7ece8188c0ba465eca605c054fa00')
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);src=root/'MarkdownVolume.swift';p=root/'prior.diff';p.write_bytes(patch);src.write_bytes(before)
        def apply(p,reverse=False):
            sp.run(['git','apply',*(['-R'] if reverse else []),str(p)],cwd=root,check=True,capture_output=True,timeout=15)
        apply(p);mid=src.read_bytes();need(sha(mid)==MID)
        q=HERE/'REQUEST_ISOLATION.review.diff';apply(q);after=src.read_bytes()
        need(sha(after)==POST)
        # Existing Archive reader and preference write are strictly unchanged.
        need(mid.split(b'struct MarkdownVolume:',1)[0]==after.split(b'struct MarkdownVolume:',1)[0])
        need(mid.split(b'private func show(',1)[1].split(b'    var body:',1)[0]==after.split(b'private func show(',1)[1].split(b'    var body:',1)[0])
        need(after.count(b'UserDefaults.standard.set(')==1)
        apply(q,True);need(src.read_bytes()==mid);apply(p,True);need(src.read_bytes()==before)
    print('MARKDOWN REQUEST ISOLATION EXACT APPLY/REVERSE PASSED; NO SWIFT OR APP')
if __name__=='__main__':main(Path(sys.argv[1]).resolve(strict=True))
