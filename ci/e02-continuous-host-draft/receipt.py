"""Distinct E02-CANVAS-1 receipt using exact reviewed bounded transport only."""
import argparse,hashlib,importlib.util,os,re,subprocess as sp,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;CI=HERE.parent
HOST=HERE/'host.py';HOST_SHA='bfaeee7c0e44bbaa56adbc49752c59c3aab040b4fe10fc9238a1aadde1e530bc'
if not HOST.is_file() or HOST.is_symlink() or HOST.stat().st_nlink!=1 or hashlib.sha256(HOST.read_bytes()).hexdigest()!=HOST_SHA:raise ValueError('exact E02 host source drift')
spec=importlib.util.spec_from_file_location('e02_exact_host',HOST);h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
VERSION='E02-CANVAS-1';RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
TRANSPORT=CI/'a03-geometry-receipt-draft/receipt.py';TRANSPORT_SHA='9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def engine(commit,prepared):
    need(re.fullmatch(r'[0-9a-f]{40}',commit) is not None,'exact receipt commit required')
    raw=h.regular(TRANSPORT);need(h.sha(raw)==TRANSPORT_SHA,'exact historical bounded transport drift')
    spec=importlib.util.spec_from_file_location('e02_isolated_transport',TRANSPORT);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    need(m.RECIPIENT==RECIPIENT and m.VERSION=='A03-GEO-1','original transfer contract drift')
    # Only isolated instance constants and the distinct E02 binding differ.
    # Old A03 manifest/source/receipt formats stay untouched on disk.
    m.VERSION=VERSION;m.EXPERIMENT=h.EXPERIMENT;m.GENERATED=h.GENERATED;m.CLIPS=h.CLIPS;m.CASES={'phone':h.CASE};m.LIMITS=dict(h.LIMITS);m.ALLOWED=set(m.LIMITS)
    m.native_binding=lambda root,mode:h.binding(root,commit,prepared=prepared,require_gate=True)[0]
    return m
def pack(root,stream,result,run,commit):
    h.verify_source_freeze(commit);return engine(commit,True).pack(root,stream,result,'phone',run,commit)
def check_bundle(stream,run,commit):
    h.verify_source_freeze(commit);return engine(commit,False).check_bundle(stream,'phone',run,commit)
def verify_zip(path,zip_sha,cipher_sha,run,commit,identity,age):
    h.verify_source_freeze(commit);return engine(commit,False).verify_zip(path,zip_sha,cipher_sha,'phone',run,commit,identity,age)
def main():
    a=argparse.ArgumentParser(description=__doc__);sub=a.add_subparsers(dest='action',required=True)
    for action in ('pack','verify'):
        p=sub.add_parser(action);p.add_argument('--run',required=True);p.add_argument('--commit',required=True)
        if action=='pack':p.add_argument('--proof',type=Path,default=Path('citation-proof'));p.add_argument('--result',required=True,choices=('pass','fail'))
        else:p.add_argument('archive');p.add_argument('--zip-sha',required=True);p.add_argument('--cipher-sha',required=True);p.add_argument('--identity',required=True);p.add_argument('--age',default='age')
    x=a.parse_args()
    try:
        if x.action=='pack':
            need(os.environ.get('GITHUB_RUN_ID')==x.run and os.environ.get('GITHUB_SHA')==x.commit and sp.check_output(['git','--no-replace-objects','rev-parse','HEAD'],text=True,timeout=15).strip()==x.commit,'actual run/checkout identity not bound')
            pack(x.proof,sys.stdout.buffer,x.result,x.run,x.commit)
        else:print('PRIVATE E02 RECEIPT VERIFIED',verify_zip(x.archive,x.zip_sha,x.cipher_sha,x.run,x.commit,x.identity,x.age))
    except Exception:print('PRIVATE E02 RECEIPT REJECTED',file=sys.stderr);return 1
    return 0
if __name__=='__main__':raise SystemExit(main())
