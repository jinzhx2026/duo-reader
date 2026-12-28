"""Dormant controller only. Inputs are exact public-source assembly; run on Apple only."""
import hashlib,os,platform,selectors,stat,subprocess,sys,tempfile,time
from pathlib import Path

PINS={
 "Index.swift":"c46c449707a3d24b32d74b269501b563a4e4aa05edfefa4915dfb72e5a4f3da7",
 "CatalogLanguage.swift":"c9d0843d5018ef78156339563c28dfb32cd5310b16428f118d057f0de19ad3a6",
 "DuoReader/ArchiveFileCheck.swift":"da16708792f6deaa9a0f917ca13d86b0f911ea8850e9bb34274e5c304f75fbbd",
 "ArchiveRecoveryPlan.swift":"b8d303ffe703e917f9d58e131605a837054ea66ac86b884e83141af6969fc61f",
 "ArchivePlanChecks.swift":"63f0b0831475e24f578e084f1c994e2ab1a281dfc0064f2b69c168fed786ba1d",
 "Harbor.txt":"6d97c23a7da31503ece1749e3d25700cfb6f2b945820502de4eda78330412e17",
 "PocketOrbit.epub":"c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a",
}
def need(ok):
    if not ok: raise ValueError("scope")
def physical(value):
    raw=Path(value)
    need(".." not in raw.parts)
    path=raw if raw.is_absolute() else Path.cwd()/raw
    need(path==path.resolve(strict=True))
    return path
def owned_dir(path, mode=None):
    info=path.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid==os.geteuid()
         and (stat.S_IMODE(info.st_mode)==mode if mode is not None else not info.st_mode&0o022))
    return info.st_dev,info.st_ino,info.st_uid,info.st_mode
def snapshot(root,leaf,digest,*,identity=False):
    flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC
    parts=leaf.split("/")
    fd=os.open(root,flags|os.O_DIRECTORY)
    try:
        for part in parts[:-1]:
            nxt=os.open(part,flags|os.O_DIRECTORY,dir_fd=fd)
            os.close(fd);fd=nxt
        with os.fdopen(os.open(parts[-1],flags|os.O_NONBLOCK,dir_fd=fd),"rb") as f:
            before=os.fstat(f.fileno())
            def stamp(v):
                return v.st_dev,v.st_ino,v.st_mode,v.st_nlink,v.st_size,v.st_mtime_ns,v.st_ctime_ns
            need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<before.st_size<=262144)
            data=f.read(before.st_size+1)
            need(len(data)==before.st_size and stamp(before)==stamp(os.fstat(f.fileno()))
                 ==stamp(os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)))
            need(hashlib.sha256(data).hexdigest()==digest)
            return (data,stamp(before)) if identity else data
    finally: os.close(fd)
def bounded(argv,limit,deadline,env,cwd,cap):
    end=min(deadline,time.monotonic()+limit)
    need(time.monotonic()<end)
    child=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE,env=env,cwd=cwd)
    try:
        with selectors.DefaultSelector() as watch:
            watch.register(child.stdout,selectors.EVENT_READ,cap)
            watch.register(child.stderr,selectors.EVENT_READ,0)
            out=bytearray()
            while watch.get_map():
                left=end-time.monotonic();need(left>0)
                ready=watch.select(left);need(ready)
                for key,_ in ready:
                    if child.poll() not in (None,0): raise ValueError("child")
                    remaining=key.data-len(out) if key.fileobj is child.stdout else 0
                    data=os.read(key.fd,remaining+1)
                    need(len(data)<=remaining)
                    if not data: watch.unregister(key.fileobj)
                    elif key.fileobj is child.stdout: out.extend(data)
            left=end-time.monotonic();need(left>0 and child.wait(timeout=left)==0)
        return bytes(out)
    finally:
        child.stdout.close(); child.stderr.close()
        if child.poll() is None:
            # Direct owned child only; never signal a group or infer descendants gone.
            child.kill()
            try: child.wait(timeout=min(2,max(.001,deadline-time.monotonic())))
            except subprocess.TimeoutExpired: pass
def main(root,temp):
    os.umask(0o077)
    source_identity=owned_dir(root)
    need(os.environ.get("GITHUB_REF")=="refs/heads/codex/shelf-atlas-273" and
         os.environ.get("GITHUB_REPOSITORY")=="jinzhx2026/duo-reader" and
         os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and
         platform.system()=="Darwin" and platform.machine()=="arm64" and
         temp.is_dir() and temp==physical(os.environ["RUNNER_TEMP"]))
    temp_identity=owned_dir(temp)
    deadline=time.monotonic()+180
    directory=tempfile.mkdtemp(prefix="duo-d10-legacy-",dir=temp)
    private=physical(directory)
    private_identity=owned_dir(private,0o700)
    def lease():
        need(owned_dir(temp)==temp_identity and owned_dir(private,0o700)==private_identity)
    # Private scratch deliberately retained; no descendant cleanup assertion.
    env={"PATH":"/usr/bin:/bin","HOME":directory,"TMPDIR":directory,"LANG":"C","LC_ALL":"C"}
    for leaf,digest in PINS.items():
        target=private/Path(leaf).name
        with target.open("xb") as f: f.write(snapshot(root,leaf,digest))
    need(owned_dir(root)==source_identity)
    lease()
    print("D10 LEGACY SOURCE VERIFIED",flush=True)
    dev=Path(bounded(["/usr/bin/xcode-select","-p"],8,deadline,env,directory,4096).decode().strip()).resolve(strict=True)
    need(dev.parent.name=="Contents" and dev.parent.parent.suffix==".app")
    env["DEVELOPER_DIR"]=str(dev)
    need(bounded([str(dev/"usr/bin/xcodebuild"),"-version"],12,deadline,env,directory,128)
         ==b"Xcode 27.3\nBuild version 27C47\n")
    sdk=Path(bounded(["/usr/bin/xcrun","--sdk","macosx","--show-sdk-path"],12,deadline,env,directory,4096).decode().strip()).resolve(strict=True)
    sdks=(dev/"Platforms/MacOSX.platform/Developer/SDKs").resolve(strict=True)
    canonical_sdk=(sdks/"MacOSX.sdk").resolve(strict=True)
    need(bounded(["/usr/bin/xcrun","--sdk","macosx","--show-sdk-version"],12,deadline,env,directory,32)
         ==b"27.3\n")
    swift=Path(bounded(["/usr/bin/xcrun","--sdk","macosx","--find","swiftc"],12,deadline,env,directory,4096).decode().strip()).resolve(strict=True)
    tools=(dev/"Toolchains/XcodeDefault.xctoolchain/usr/bin").resolve(strict=True)
    need(sdks.is_relative_to(dev) and canonical_sdk.parent==sdks and sdk==canonical_sdk and sdk.is_dir()
         and tools.is_relative_to(dev) and swift.parent==tools and swift.is_file())
    print("D10 LEGACY APPLE VERIFIED",flush=True)
    lease()
    inputs=[str(private/Path(leaf).name) for leaf in PINS if leaf.endswith(".swift")]
    exe=private/"check-plan"
    need(bounded([str(swift),"-swift-version","5","-sdk",str(sdk),*inputs,"-o",str(exe)],90,deadline,env,directory,0)==b"")
    need(stat.S_ISREG(exe.lstat().st_mode) and exe.lstat().st_nlink==1 and os.access(exe,os.X_OK))
    print("D10 LEGACY COMPILE VERIFIED",flush=True)
    run=[str(exe),str(private/"transaction"),str(private/"Harbor.txt"),str(private/"PocketOrbit.epub")]
    need(not os.path.lexists(private/"transaction"))
    lease()
    donors={leaf:snapshot(private,leaf,PINS[leaf],identity=True)
            for leaf in ("Harbor.txt","PocketOrbit.epub")}
    token=b"ARCHIVE_RECOVERY_PLAN_HOST_OK\n"
    need(bounded(run,25,deadline,env,directory,len(token))==token)
    lease()
    for leaf,prior in donors.items(): need(snapshot(private,leaf,PINS[leaf],identity=True)==prior)
    root_stat=(private/"transaction").lstat()
    need(stat.S_ISDIR(root_stat.st_mode) and stat.S_IMODE(root_stat.st_mode)==0o700
         and root_stat.st_uid==os.geteuid() and time.monotonic()<deadline)
    print("D10 LEGACY FIXTURE VERIFIED",flush=True)
if __name__=="__main__":
    try:
        need(len(sys.argv)==3)
        main(*(physical(a) for a in sys.argv[1:]))
    except Exception:
        print("D10 LEGACY CHECK BLOCKED",flush=True)
        raise SystemExit(1)
