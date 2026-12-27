"""A02MID distinct receipt, exact existing A03 ciphertext transport with new strict binding."""
import argparse,hashlib,importlib.util,os,re,subprocess as sp,sys,tarfile,zipfile,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
TRANSPORT="ci/a03-geometry-receipt-draft/receipt.py"
TRANSPORT_SHA="9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2"
RUNNER="ci/a02-midpoint-native-runner-draft/runner.py"
RUNNER_SHA="2399e116f3ec4254c71d1f9d9aa18f509dc5ec2e3b461f0e9ad9f70286b55b01"
ZIP_SUPPORT="ci/receipt/verify.py"
ZIP_SHA="3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1"
MODE="actual-first-hint-midpoint"
VERSION="A02-MIDPOINT-UI-1"
RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(root,ref,path,want):
    p=root/path;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(p.read_bytes())==want,"exact transport input")
    raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+path],timeout=90)
    need(sha(raw)==want,"exact activation transport input")
def mod(root,path):
    spec=importlib.util.spec_from_file_location("isolated_a02mid_"+Path(path).stem,root/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def transport(root,ref,live):
    for path,want in ((TRANSPORT,TRANSPORT_SHA),(ZIP_SUPPORT,ZIP_SHA),(RUNNER,RUNNER_SHA)):
        pin(root,ref,path,want)
    r=mod(root,RUNNER);r.pins(root,ref,live)
    old=mod(root,TRANSPORT);need(old.RECIPIENT==RECIPIENT,"exact current public recipient")
    old.VERSION=VERSION;old.CASES={MODE:r.CASE};old.EXPERIMENT=r.EXPERIMENT;old.GENERATED=r.UI_SHA;old.CLIPS=r.CLIPS;old.LIMITS=r.LIMITS;old.ALLOWED=r.REQUIRED
    def binding(proof,mode):
        need(mode==MODE,"distinct A02MID exact receipt mode")
        return r.binding(root,proof,ref,complete=True,live=live)
    old.native_binding=binding
    return old,r
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="action",required=True)
    for action in ("pack","verify"):
        a=sub.add_parser(action);a.add_argument("--run",required=True);a.add_argument("--commit",required=True)
        if action=="pack":a.add_argument("--result",choices=("pass","fail"),required=True);a.add_argument("--proof",type=Path,default=Path("citation-proof"))
        else:a.add_argument("archive");a.add_argument("--zip-sha",required=True);a.add_argument("--cipher-sha",required=True);a.add_argument("--identity",required=True);a.add_argument("--age",default="age")
    a=p.parse_args();root=ROOT.resolve()
    try:
        need(re.fullmatch("[0-9]{1,20}",a.run) and re.fullmatch("[a-f0-9]{40}",a.commit),"exact actual outer identity")
        old,r=transport(root,a.commit,(a.result=="pass" or None) if a.action=="pack" else False)
        if a.action=="pack":
            need(os.environ.get("GITHUB_RUN_ID")==a.run and os.environ.get("GITHUB_SHA")==a.commit and r.git(root,"rev-parse","HEAD").decode().strip()==a.commit,"actual sender run/commit")
            old.pack(a.proof,sys.stdout.buffer,a.result,MODE,a.run,a.commit)
        else:
            print("PRIVATE A02 MIDPOINT UI RECEIPT VERIFIED",old.verify_zip(a.archive,a.zip_sha,a.cipher_sha,MODE,a.run,a.commit,a.identity,a.age))
    except (ValueError,RuntimeError,OSError,TypeError,KeyError,EOFError,AttributeError,IndexError,struct.error,tarfile.TarError,zipfile.BadZipFile,sp.SubprocessError) as error:
        print("PRIVATE A02 MIDPOINT UI RECEIPT REJECTED",type(error).__name__,file=sys.stderr);return 1
    return 0
if __name__=="__main__":raise SystemExit(main())
