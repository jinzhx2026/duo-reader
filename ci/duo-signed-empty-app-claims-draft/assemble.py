"""No-upload assembly. No network, install, simulator or receipt."""
import argparse, hashlib, os, stat, tempfile, time
from pathlib import Path
from launcher import BLOCK, launch

PACKAGE={
 "adapter.py":"dc4ce2bf2042070eb9d52c4bd8b4cced4947411b8a2b086fd8c3e44f5428f363",
 "worker.py":"9719955e2339ba3c8616adca4f0cf698654a95043904ec51828b27f1d5b2f49c",
 "launcher.py":"afc42f70c60fb04d9a15b081b57acd1b7e5994a279022a6202805ff6582baf34",
 "metal_repair.py":"13dff51d101d7cf75d4918bdfaadf8d5f362082b499d983f0c2d2467d192760c",
 "post_stage.py":"ce124ae1e66537d30ad1d72242ac9a303acb63f01a3d4225fc0a3fd8ffb43840",
 "runner_fat.py":"ad05c92956433dcf453c63a691713bd6a96cd787c8d270f3df76b14a75e00e30",
}
SUPPORT={
 "ci/duo-cover-signed-build-draft/build.py":"d33c4229117016847bf179125a92c023a6b6237e08c689a15880693b3cdba7a9",
 "ci/duo-cover-signed-build-draft/scope.py":"c66be253d649345ae04a0ca5826d2172c00ac7f066b08f473a4c593ec8032ec6",
 "ci/duo-signed-status-only-draft/outward.py":"3b213df7c2215ead29e61157415070926581e9dcc3ae643a9895549665267861",
}
def exact(path,pin):
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or not 0<st.st_size<=65536: raise ValueError
        raw=f.read(65537)
    if len(raw)!=st.st_size or hashlib.sha256(raw).hexdigest()!=pin: raise ValueError
    return raw

def body(package, repo, root, archive, origin):
    mods={Path(p).stem:exact(package/p,h) for p,h in PACKAGE.items()}
    support=[exact(repo/p,h) for p,h in SUPPORT.items()]
    return ("import sys,types,linecache\n"
      "def bind(name,raw):\n m=types.ModuleType(name);sys.modules[name]=m;fn='<pinned-'+name+'>';linecache.cache[fn]=(len(raw),None,raw.decode('utf8').splitlines(True),fn);exec(compile(raw,fn,'exec'),m.__dict__);return m\n"
      f"a=bind('adapter',{mods['adapter']!r})\n"
      f"m=bind('metal_repair',{mods['metal_repair']!r})\n"
      f"p=bind('post_stage',{mods['post_stage']!r})\n"
      f"r=bind('runner_fat',{mods['runner_fat']!r})\n"
      f"b={support[0]!r};assert r.render_builder(p.render_builder(m.render(a.render(b))))\n"
      f"w=bind('worker',{mods['worker']!r})\n"
      f"line=w.work({str(repo)!r},{str(root)!r},{str(archive)!r},b,{support[1]!r},{support[2]!r},{origin!r})\n"
      "sys.stdout.buffer.write(line)\n").encode()

def run(package, repo, private_parent, archive, origin):
    try:
        if type(origin) not in (int,float) or not 0<=time.monotonic()-origin<3120: raise ValueError
        parent=private_parent.lstat()
        if private_parent.resolve(strict=True)!=private_parent or not stat.S_ISDIR(parent.st_mode) or stat.S_IMODE(parent.st_mode)!=0o700 or parent.st_uid!=os.getuid(): raise ValueError
        if private_parent.is_relative_to(repo) or repo.is_relative_to(private_parent): raise ValueError
        package=package.resolve(strict=True)
        root=Path(tempfile.mkdtemp(prefix="p0-quarantine.",dir=private_parent))
        try:
            payload=body(package,repo,root,archive,origin)
        except (OSError,ValueError):
            root.rmdir()
            return BLOCK,False
        line,reaped=launch(root,payload,hashlib.sha256(payload).hexdigest(),origin+3600)
        # Never recursively delete after uncertain direct/descendant exit.
        if reaped:
            try: root.rmdir()
            except OSError: return BLOCK+b"DUO_P0_SIGNED_WORKER workspace=blocked\n",True
            return line,True
        # Potential partial child/descendant work remains quarantined.
        return BLOCK,False
    except (OSError,ValueError):
        return BLOCK,False

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("repo",type=Path);ap.add_argument("private_parent",type=Path)
    ap.add_argument("archive",type=Path);ap.add_argument("origin",type=float)
    a=ap.parse_args()
    line, _=run(Path(__file__).parent,a.repo,a.private_parent,a.archive,a.origin)
    import sys
    sys.stdout.buffer.write(line)
    raise SystemExit(0 if b" signed-build-complete " in line else 1)
