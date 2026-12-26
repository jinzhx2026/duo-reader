"""Distinct A08 direct comparison receipt using exact bounded existing private transport."""
import argparse,hashlib,importlib.util,os,re,struct,subprocess as sp,sys,tarfile,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];CAPTURE='ci/a08-direct-native-draft/capture.py';CAPTURE_SHA='89190d796db2e6bdb24ae441df5d3d24daa886794bc6862daddd7e8764e78608';TRANSPORT='ci/a03-geometry-receipt-draft/receipt.py';TRANSPORT_SHA='9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2';VERSION='A08-DIRECT-1';MODE='comparison-fixture-phone';RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
def load(root,name,path):
    spec=importlib.util.spec_from_file_location(name,root/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def transport(root,ref,live):
    path=root/CAPTURE
    if not path.is_file() or path.resolve()!=path or path.stat().st_nlink!=1 or hashlib.sha256(path.read_bytes()).hexdigest()!=CAPTURE_SHA:raise ValueError('exact A08 capture drift')
    c=load(root,'a08_exact_capture',CAPTURE);c.need(c.sha(c.regular(root/TRANSPORT))==TRANSPORT_SHA,'exact existing A03 transport drift');m=load(root,'a08_isolated_transport',TRANSPORT);c.need(m.VERSION=='A03-GEO-1' and m.RECIPIENT==RECIPIENT,'exact existing transport contract');m.VERSION=VERSION;m.CASES={MODE:c.CASE};m.EXPERIMENT=c.EXPERIMENT;m.GENERATED=c.GENERATED;m.CLIPS=c.CLIPS;m.LIMITS=dict(c.LIMITS);m.ALLOWED=set(m.LIMITS)
    def bind(proof,mode):c.need(mode==MODE,'exact actual A08 receipt mode');return c.binding(root,proof,ref,complete=True,live=live)
    m.native_binding=bind;return m,c

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    for action in ('pack','verify'):
        a=sub.add_parser(action);a.add_argument('--run',required=True);a.add_argument('--commit',required=True)
        if action=='pack':a.add_argument('--result',choices=('pass','fail'),required=True);a.add_argument('--proof',type=Path,default=Path('citation-proof'))
        else:a.add_argument('archive');a.add_argument('--zip-sha',required=True);a.add_argument('--cipher-sha',required=True);a.add_argument('--identity',required=True);a.add_argument('--age',default='age')
    a=p.parse_args();root=ROOT.resolve()
    try:
        if not re.fullmatch('[0-9]{1,20}',a.run) or not re.fullmatch('[0-9a-f]{40}',a.commit):raise ValueError('exact actual receipt run/commit')
        m,c=transport(root,a.commit,a.action=='pack');c.need(c.sha(c.git(root,'show',a.commit+':'+CAPTURE))==CAPTURE_SHA and c.sha(c.git(root,'show',a.commit+':'+TRANSPORT))==TRANSPORT_SHA,'actual activation capture/transport identity')
        for name,h in c.PINS.items():c.need(c.sha(c.git(root,'show',a.commit+':'+name))==h,'actual activation input drift '+name)
        if a.action=='pack':
            c.need(os.environ.get('GITHUB_RUN_ID')==a.run and os.environ.get('GITHUB_SHA')==a.commit and c.git(root,'rev-parse','HEAD').decode().strip()==a.commit,'exact actual sender');m.pack(a.proof,sys.stdout.buffer,a.result,MODE,a.run,a.commit)
        else:print('PRIVATE A08 DIRECT RECEIPT VERIFIED',m.verify_zip(a.archive,a.zip_sha,a.cipher_sha,MODE,a.run,a.commit,a.identity,a.age))
    except (ValueError,RuntimeError,OSError,TypeError,KeyError,EOFError,AttributeError,struct.error,tarfile.TarError,zipfile.BadZipFile,sp.SubprocessError) as e:print('PRIVATE A08 DIRECT RECEIPT REJECTED',type(e).__name__,file=sys.stderr);return 1
    return 0
if __name__=='__main__':raise SystemExit(main())
