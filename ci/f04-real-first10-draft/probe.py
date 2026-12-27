"""Exact read-only redacting libproc helper for owned app OR actual donor executable."""
import hashlib,subprocess as sp
from pathlib import Path
SRC='ci/duo-owned-pid-observation-v3-draft/ProcessProbe.c'
SHA='ea4f385f8f80a30a922cc0dc88efa22443554962415f0a3d522cc28674e5c1b0'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def render(repo):
 repo=Path(repo).resolve();p=repo/SRC;raw=p.read_bytes()
 need(p.resolve()==p and p.stat().st_nlink==1 and hashlib.sha256(raw).hexdigest()==SHA and raw==sp.check_output(['git','--no-replace-objects','-C',str(repo),'show','HEAD:'+SRC],timeout=120),'exact prior process probe')
 a=b'''    const char *expected=argv[2], *suffix="/DuoBootCapabilityProbe.app/DuoBootCapabilityProbe";
    size_t n=strlen(expected), k=strlen(suffix);
    if(expected[0]!='/'||n<=k||n>=PROC_PIDPATHINFO_MAXSIZE||strcmp(expected+n-k,suffix)||strchr(expected,'\\n')||strchr(expected,'\\r')) return 2;'''
 b=b'''    const char *expected=argv[2];
    const char *app="/DuoReader.app/DuoReader", *donor="/OrbitCourier.app/OrbitCourier";
    size_t n=strlen(expected), a=strlen(app), d=strlen(donor);
    if(expected[0]!='/'||n>=PROC_PIDPATHINFO_MAXSIZE||strchr(expected,'\\n')||strchr(expected,'\\r')||
       !((n>a && strcmp(expected+n-a,app)==0)||(n>d && strcmp(expected+n-d,donor)==0))) return 2;'''
 need(raw.count(a)==1,'exact prior probe path gate');out=raw.replace(a,b);need(hashlib.sha256(out).hexdigest()=='b1c1dd3091aad5f92ecfdfaedbafb4276732237c8c752c90a97eb1066382c735','exact dual-suffix postimage');return out
def compile_args(src,out):
 src,out=Path(src),Path(out);need(src.is_absolute() and out.is_absolute() and src.parent==out.parent and src.name=='F04FilesProcessProbe.c' and out.name=='f04-files-process-probe','exact private helper build paths')
 return ['xcrun','--sdk','macosx','clang','-std=c11','-Wall','-Wextra','-Werror','-O2',str(src),'-o',str(out)]
