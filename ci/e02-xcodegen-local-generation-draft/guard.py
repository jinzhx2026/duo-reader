"""Inert guard for the single-path full-original-page E02 candidate."""
import hashlib, subprocess as sp, sys
from pathlib import Path
HEAD="568b90b2d6da719e215a4ddd68103bb761a08443"
STOCK_BLOB="744cebd38fe9bdef75637e9a1d498727c0052a25"
PROJECT_BLOB="47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94"
APPLIED="de6471f4c7f86cf2a2fae9c910ad3bfb003ecf1e66e42679de444999ea28b0d7"
PATCH="c345aaa4942374d3d58e1bbab8e26672bbaf8f0aa6e325a61e85dc0fee8b9821"
SOURCE="DuoReader/SpreadReader.swift"
mode=sys.argv[1]
root=Path(sys.argv[2]).resolve(strict=True)
def git(*args): return sp.check_output(["git","--no-replace-objects","-C",str(root),*args],timeout=30).decode().strip("\n")
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
need=lambda b: None if b else sys.exit("E02_FULL_ORIGINAL_PAGE_GATE_FAILED")
project=root/"project.yml"
stock=root/SOURCE
need(git("rev-parse","HEAD")==HEAD and git("hash-object",str(project))==PROJECT_BLOB)
p=project.read_text()
app,share=p.split("  BookShare:",1)
need("      - path: DuoReader\n        excludes: [library.jpg]\n" in app)
need("    sources: [Share, Config/Inbox.swift]" in share and p.count("CODE_SIGNING_ALLOWED: NO")==2)
if mode=="prepare":
    need(not git("status","--porcelain","--untracked-files=all") and git("hash-object",str(stock))==STOCK_BLOB)
    patch=root/"ci/e02-printed-page-decoration-draft/page-decoration.patch"
    need(patch.is_file() and not patch.is_symlink() and sha(patch)==PATCH)
    git("apply","--check",str(patch))
    git("apply",str(patch))
    git("apply","--reverse","--check",str(patch))
    need(sha(stock)==APPLIED and git("status","--porcelain","--untracked-files=all")==" M "+SOURCE)
    print("E02_APP_FULL_ORIGINAL_ONE_PATH_OK")
elif mode=="audit":
    derived=Path(sys.argv[3]).resolve(strict=True)
    need(sha(stock)==APPLIED)
    need(git("diff","--name-only","HEAD","--","DuoReader","Share","DuoReaderUITests","project.yml")==SOURCE)
    def files(target):
        paths=list(derived.glob(f"Build/Intermediates.noindex/**/{target}.build/**/{target}.SwiftFileList"))
        need(len(paths)==1 and not paths[0].is_symlink())
        return [Path(line).resolve(strict=True) for line in paths[0].read_text().splitlines()]
    app,share=files("DuoReader"),files("BookShare")
    need(app.count(stock)==1 and stock not in share)
    need(not any(p.name=="PrintedPageAdapterSupport.swift" for p in app+share))
    products=derived/"Build/Products/Debug-iphonesimulator/DuoReader.app"
    for p in [products/"DuoReader",products/"PlugIns/BookShare.appex/BookShare"]:
        need(p.is_file() and not p.is_symlink() and p.stat().st_size>0)
    print("E02_APP_FULL_ORIGINAL_FILELIST_OUTPUTS_OK")
else: sys.exit("E02_INVALID_MODE")
