"""Distinct D06-PERMISSION-1 encrypted-only evidence container."""
import argparse,hashlib,importlib.util,os,subprocess as sp,sys,tarfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
CONTAINER="ci/a03-geometry-receipt-draft/receipt.py"
CONTAINER_SHA="9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2"
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def envelope(commit):
    p=ROOT/CONTAINER
    if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=CONTAINER_SHA:raise RuntimeError("reviewed receipt envelope drift")
    base=load("d06_envelope",p);n=load("d06_native",Path(__file__).with_name("native.py"))
    base.VERSION="D06-PERMISSION-1";base.EXPERIMENT=n.EXPERIMENT;base.GENERATED=n.GENERATED
    base.CASES={"phone":n.CASE};base.CLIPS=n.CLIPS
    base.LIMITS={**{x+".mp4":1024*base.MIB for x in n.CLIPS},**{k:v for k,v in base.LIMITS.items() if not k.endswith(".mp4")},"permission-audit.tsv":8*base.MIB}
    base.ALLOWED=set(base.LIMITS)
    base.native_binding=lambda proof,mode:n.binding(ROOT,proof,commit,True)
    return base
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="action",required=True)
    for action in ("pack","verify"):
        q=sub.add_parser(action);q.add_argument("--mode",choices=("phone",),required=True);q.add_argument("--run",required=True);q.add_argument("--commit",required=True)
        if action=="pack":q.add_argument("--result",choices=("pass","fail"),required=True);q.add_argument("--proof",type=Path,default=Path("citation-proof"))
        else:
            q.add_argument("archive");q.add_argument("--zip-sha",required=True);q.add_argument("--cipher-sha",required=True);q.add_argument("--identity",required=True);q.add_argument("--age",default="age")
    a=p.parse_args()
    try:
        base=envelope(a.commit)
        if a.action=="pack":
            base.need(os.environ.get("GITHUB_RUN_ID")==a.run and os.environ.get("GITHUB_SHA")==a.commit and sp.check_output(["git","rev-parse","HEAD"],text=True,timeout=15).strip()==a.commit,"actual receipt activation identity")
            base.pack(a.proof,sys.stdout.buffer,a.result,a.mode,a.run,a.commit)
        else:
            # Do not print paths or private receipt members.
            print("PRIVATE D06 RECEIPT VERIFIED",base.verify_zip(a.archive,a.zip_sha,a.cipher_sha,a.mode,a.run,a.commit,a.identity,a.age))
    except (ValueError,RuntimeError,OSError,TypeError,KeyError,EOFError,IndexError,AttributeError,tarfile.TarError,zipfile.BadZipFile,sp.SubprocessError):
        print("PRIVATE D06 RECEIPT REJECTED",file=sys.stderr);raise SystemExit(1)
