"""Distinct A02 first hint lifecycle receipt, exact existing private A03 transport only."""
import argparse,hashlib,importlib.util,os,pathlib,re,struct,tarfile,zipfile,subprocess as sp,sys
P=pathlib.Path;HERE=P(__file__).resolve().parent
ROOT=HERE.parent.parent if HERE.name=='a02-native-runner-draft' else None
TRANSPORT='ci/a03-geometry-receipt-draft/receipt.py';TRANSPORT_SHA='9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2'
CAPTURE='ci/a02-native-runner-draft/capture.py';CAPTURE_SHA='bbd39f118c42859c7befcdbdfd5136e7942af637f6287ae41455a933ef2c9406'
VERSION='A02-UI-1';MODE='first-hint-phone';RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
def load(root,name,path):
    f=root/path;spec=importlib.util.spec_from_file_location(name,f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def transport(root,ref,live):
    cap=root/CAPTURE
    if cap.resolve()!=cap or not cap.is_file() or hashlib.sha256(cap.read_bytes()).hexdigest()!=CAPTURE_SHA:raise ValueError('exact A02 adapter drift')
    c=load(root,'isolated_a02_capture',CAPTURE)
    c.need(c.sha(c.regular(root/TRANSPORT))==TRANSPORT_SHA,'exact existing ciphertext transport drift')
    old=load(root,'isolated_a02_transport',TRANSPORT)
    c.need(old.RECIPIENT==RECIPIENT,'recipient drift')
    old.VERSION=VERSION;old.CASES={MODE:c.CASE};old.EXPERIMENT=c.EXPERIMENT;old.GENERATED=c.GENERATED;old.CLIPS=c.CLIPS
    old.LIMITS={**{n+'.mp4':1<<30 for n in c.CLIPS},'run.log':8<<20,'toolchain.txt':1024,'phone.json':4096,'displays.txt':256<<10,'clips.jsonl':128<<10,'checks.json':16<<10,'summary.json':2<<20,'pts.txt':4<<20,'source-manifest.json':2<<20,'native-tests.json':2<<20,'build-pins.json':64<<10,'hint-observation.json':32<<10,'hint-first.jsonl':64<<10,'hint-warm.jsonl':64<<10,'hint-stopped.jsonl':64<<10,'hint-cold.jsonl':64<<10}
    old.ALLOWED=set(old.LIMITS);c.need(old.ALLOWED==c.REQUIRED,'exact new receipt allowlist')
    def binding(proof,mode):
        c.need(mode==MODE,'wrong receipt mode');return c.binding(root,proof,ref,complete=True,live=live)
    old.native_binding=binding
    return old,c
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    for action in ('pack','verify'):
        a=sub.add_parser(action);a.add_argument('--run',required=True);a.add_argument('--commit',required=True)
        if action=='pack':a.add_argument('--result',choices=('pass','fail'),required=True);a.add_argument('--proof',type=P,default=P('citation-proof'))
        else:a.add_argument('archive');a.add_argument('--zip-sha',required=True);a.add_argument('--cipher-sha',required=True);a.add_argument('--identity',required=True);a.add_argument('--age',default='age')
    a=p.parse_args();root=ROOT.resolve() if ROOT else P.cwd().resolve()
    try:
        if not re.fullmatch('[0-9]{1,20}',a.run) or not re.fullmatch('[0-9a-f]{40}',a.commit):raise ValueError('receipt identity')
        old,c=transport(root,a.commit,a.action=='pack')
        if a.action=='pack':
            c.need(os.environ.get('GITHUB_RUN_ID')==a.run and os.environ.get('GITHUB_SHA')==a.commit and c.git(root,'rev-parse','HEAD').decode().strip()==a.commit,'exact actual sender run')
            old.pack(a.proof,sys.stdout.buffer,a.result,MODE,a.run,a.commit)
        else:
            c.git(root,'cat-file','-e',a.commit+'^{commit}')
            c.need(c.sha(c.git(root,'show',a.commit+':'+CAPTURE))==CAPTURE_SHA,'actual activation capture drift')
            for n,h in c.PINS.items():c.need(c.sha(c.git(root,'show',a.commit+':'+n))==h,'actual activation input drift '+n)
            print('PRIVATE A02 UI RECEIPT VERIFIED',old.verify_zip(a.archive,a.zip_sha,a.cipher_sha,MODE,a.run,a.commit,a.identity,a.age))
    except (ValueError,RuntimeError,OSError,TypeError,KeyError,EOFError,AttributeError,struct.error,tarfile.TarError,zipfile.BadZipFile,sp.SubprocessError) as exc:
        print('PRIVATE A02 UI RECEIPT REJECTED',type(exc).__name__,file=sys.stderr);return 1
    return 0
if __name__=='__main__':raise SystemExit(main())
