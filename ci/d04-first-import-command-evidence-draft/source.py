"""Per-case isolated D04 Host/Native private command-evidence namespace."""
import hashlib
from pathlib import Path
import subprocess as sp
import types
import evidence as e

FREEZE="a7f5e8c3aba337e6948927a34b5a32b79e26cddc"
TREE="4ac59a1afb16134e5f8c2569887ee5ad35546d75"
OLD="ci/d04-first-import-host-draft/"
OWNED="ci/d04-first-import-owned-command-draft/"
PINS={OLD+"source.py":"1f1f7e4ee7c37d3e6735e43f088f90613a07be84c0a2fb4b5f0325883b2c7841",
      OLD+"host.py":"2445beb2a9e7d83760003136a901caf7f5539d478ed6b9fc32be01e8fc854b72",
      OWNED+"source.py":"e5c7ceb3f82b4676702b0117b162f3d7313d60e45ba8309d3530032d30c54fb6",
      OWNED+"collector.py":"2ac7cb02399c02d87f7aa9532074de89b57a23ee0f7386c77d9ff1ada074ccf2"}
NATIVE_POST="4a99bdf1445a016ead444d415e093b09395a2f7a4f3ce49592d958a44e50b773"
WIRED_NATIVE="354c379b3c833ee26f73cc9f240d219b21c2254b3af615ae2959f683ee9fbc60"
WIRED_HOST="a89d7cb581995a3451a7bc1b2c92f88f328e68c056cf656e512cc68f835b58fb"
EVIDENCE_SHA="02eb35c8ce95c0977b865db309b27580450321d7f32903883a483b1279781d07"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
def exact(repo,p):
    f=repo/p;raw=f.read_bytes()
    need(f.resolve()==f and f.stat().st_nlink==1 and sha(raw)==PINS[p] and raw==git(repo,"show",FREEZE+":"+p)==git(repo,"show","HEAD:"+p),"exact frozen adapter")
    return raw
def module(raw,p,name,inject=None):
    m=types.ModuleType(name);m.__file__=str(p)
    if inject:m.__dict__.update(inject)
    exec(compile(raw,str(p),"exec"),m.__dict__);return m
def once(raw,old,new):
    need(raw.count(old)==1,"exact private namespace anchor");return raw.replace(old,new,1)
def wired(repo):
    repo=Path(repo).resolve()
    need(git(repo,"rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"exact official collector freeze")
    git(repo,"merge-base","--is-ancestor",FREEZE,"HEAD")
    p=Path(e.__file__).resolve()
    need(p==Path(__file__).resolve().parent/"evidence.py" and p.stat().st_nlink==1 and sha(p.read_bytes())==EVIDENCE_SHA,"exact local private evidence adapter")
    old=module(exact(repo,OLD+"source.py"),repo/(OLD+"source.py"),"d04_v3_prior_source")
    owned=module(exact(repo,OWNED+"source.py"),repo/(OWNED+"source.py"),"d04_v3_owned_source")
    collector=module(exact(repo,OWNED+"collector.py"),repo/(OWNED+"collector.py"),"d04_v3_owned_collector")
    raw=owned.render(repo);need(sha(raw)==NATIVE_POST,"exact command postimage")
    native=once(raw,b"from owned_fs import Tree,need,identity\n",b"# exact owned_fs bindings injected by isolated D04 context\n")
    native=once(native,b"from d04_first_owned_command import command\n",b"# exact per-case command binding injected by isolated D04 context\n")
    host=once(exact(repo,OLD+"host.py"),b"import source as s\n",b"# exact source support binding injected by isolated D04 context\n")
    need(sha(native)==WIRED_NATIVE and sha(host)==WIRED_HOST,"exact isolated source postimages")
    return old,collector,native,host

class Context:
    """One case, one actual Lease; the caller must establish real native lifecycle.

    Construction loads code only. Host is unavailable until actual lease
    creation/install/preflight prerequisites; no native launch API here.
    """
    def __init__(self,repo,kind,probe):
        repo=Path(repo).resolve();old,collector,native,host=wired(repo)
        fs=old.load_module(old.exact(repo,old.FS),repo/old.FS,"d04_v3_fs")
        c=old.load_module(old.exact(repo,old.CONTRACT),repo/old.CONTRACT,"d04_v3_contract")
        need(type(kind) is str and kind in c.KINDS and c.CASES==e.CASES,"one exact selected case")
        self.repo=repo;self.kind=kind;self.case=c.CASES[kind];self.probe=str(probe)
        self._ledger=None;self._host_issued=False
        def command(args,deadline,maximum=5):
            need(self._ledger is not None,"private command ledger not established")
            return self._ledger.command(args,deadline,maximum)
        n=module(native,repo/old.NATIVE,"d04_v3_isolated_native",dict(Tree=fs.Tree,need=fs.need,identity=fs.identity,command=command))
        self.lease=n.Lease();self._ledger=e.Ledger(self.lease,self.probe,self.case,collector)
        def support(actual_repo):
            need(Path(actual_repo).resolve()==repo,"exact isolated source repository")
            return n,fs,c
        # Copy only original source namespace; replace support locally. No
        # sys.modules global entries or cached prior Native objects changed.
        proxy=types.ModuleType("d04_v3_isolated_source")
        proxy.__dict__.update(old.__dict__);proxy.support=support
        self._host=module(host,repo/(OLD+"host.py"),"d04_v3_isolated_host",dict(s=proxy))
        self._native=n;self._fs=fs;self._contract=c
    def host(self,binaries,plugin,probe_sha,since,deadline):
        need(not self._host_issued,"one Host instance per case")
        self._host_issued=True
        return self._host.Host(self.repo,self.lease,self.kind,self.case,binaries,plugin,Path(self.probe),probe_sha,since,deadline)
    def private_records(self):
        return self._ledger.private_records()
