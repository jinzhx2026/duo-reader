"""Derive exact redacting prior ProcessProbe with only dedicated F04 executable suffix."""
import hashlib,subprocess as sp
from pathlib import Path
from owned_fs import need
SRC='ci/duo-owned-pid-observation-v3-draft/ProcessProbe.c'
SHA='ea4f385f8f80a30a922cc0dc88efa22443554962415f0a3d522cc28674e5c1b0'
def prepare(repo):
 repo=Path(repo).resolve();p=repo/SRC;raw=p.read_bytes()
 need(p.resolve()==p and p.stat().st_nlink==1 and hashlib.sha256(raw).hexdigest()==SHA and raw==sp.check_output(['git','--no-replace-objects','-C',str(repo),'show','HEAD:'+SRC],timeout=120),'exact redacting process probe source')
 a=b'/DuoBootCapabilityProbe.app/DuoBootCapabilityProbe';b=b'/DuoReader.app/DuoReader'
 need(raw.count(a)==1,'exact executable suffix anchor');out=raw.replace(a,b);need(hashlib.sha256(out).hexdigest()=='41511f254feb83f911f4b249e81a841660fc53982c98cc448c4a0bb52ef08122','exact F04 redacting probe postimage');return out
def compile_args(source,out):
 source,out=Path(source),Path(out);need(source.is_absolute() and out.is_absolute() and source.parent==out.parent and source.name=='F04ProcessProbe.c' and out.name=='f04-process-probe','exact owned probe build paths')
 return ['xcrun','--sdk','macosx','clang','-std=c11','-Wall','-Wextra','-Werror','-O2',str(source),'-o',str(out)]
