"""Generate one scratch-only XcodeGen local dependency spec; never edit project.yml."""
import hashlib, json, subprocess as sp, sys
from pathlib import Path

root, ziproot = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
def git(where,*args):
    return sp.check_output(["git","--no-replace-objects","-C",str(where),*args],timeout=30).decode().rstrip("\n")
def need(ok): 
    if not ok: raise SystemExit("E02_LOCAL_SPEC_GATE_FAILED")
need(git(root,"rev-parse","HEAD")=="568b90b2d6da719e215a4ddd68103bb761a08443")
need(git(root,"status","--porcelain","--untracked-files=all")==" M DuoReader/SpreadReader.swift")
need(hashlib.sha256((root/"DuoReader/SpreadReader.swift").read_bytes()).hexdigest()=="de6471f4c7f86cf2a2fae9c910ad3bfb003ecf1e66e42679de444999ea28b0d7")
need(git(ziproot,"rev-parse","HEAD")=="02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0")
need(git(ziproot,"rev-parse","HEAD^{tree}")=="c9636773a59ac51af7aa84f4ec18f050f716a56a")
need(git(ziproot,"hash-object","Package.swift")=="26c76d064603d2674bd4357e91d739e7876c7c81")
need(not git(ziproot,"status","--porcelain","--untracked-files=all") and not ziproot.is_relative_to(root))
# An exact track-clean package prevents replacing Package.swift or adding UI deps.
need(not any(p.is_symlink() for p in [ziproot/"Package.swift",ziproot/"Sources"]))
proj=root/"project.yml"
need(git(root,"hash-object",str(proj))=="47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94")
original=proj.read_bytes()
remote=b"  ZIPFoundation:\n    url: https://github.com/weichsel/ZIPFoundation.git\n    exactVersion: 0.9.19\n"
local=("  ZIPFoundation:\n    path: "+json.dumps(str(ziproot))+"\n    group: \"\"\n").encode()
need(original.count(remote)==1 and b"- package: ZIPFoundation" in original)
scratch=original.replace(remote,local)
need(scratch.count(local)==1 and scratch.replace(local,remote)==original)
with (root/"E02.scratch-local-spec.yml").open("xb") as f: f.write(scratch)
need(proj.read_bytes()==original)
print("E02_XCODEGEN_SCRATCH_LOCAL_PACKAGE_ONLY_OK")
