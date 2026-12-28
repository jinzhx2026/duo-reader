"""Exact four-case Apple FEFF synthetic source; retained scratch, no group cleanup."""
import argparse, hashlib, math, os, pathlib, platform, re, selectors, stat, subprocess as sp, sys, time
P = pathlib.Path
SRC = "ci/markdown-feff-nonempty-boundary-draft"
PINS = {
 "MarkdownSnapshotAdmission.swift": "3423cf4bf8c2f6cbb3ead2355d62fec08d024ee02c7e870f7f20cf86831f5bc6",
 "MarkdownPreview.swift": "e6a23928eae7da1772e00381217f61f98760534fe173d3d3c5e3aeed4ac6fd20",
 "main.swift": "c337f6db89a4cd4d30cb1b3509448ccb2a62c836f7761d175512273af1e750cf",
}
SRC_MARK = "MARKDOWN FEFF EXACT SOURCE VERIFIED"
SDK_MARK = "MARKDOWN FEFF APPLE TOOLCHAIN VERIFIED"
COMPILE_MARK = "MARKDOWN FEFF COMPILE PASSED"
FINAL_MARK = "MARKDOWN FEFF 4 SYNTHETIC PARSER BOUNDARIES PASSED; NO APP OR FILES"
CAP = 1 << 20
def need(ok):
 if not ok: raise ValueError("fixed guard")
def sha(raw): return hashlib.sha256(raw).hexdigest()
def stop_direct(p):
 # Same live direct-only ownership contract as the accepted retained outer.
 try:
  flags = os.WEXITED | os.WNOHANG | os.WNOWAIT
  def live():
   x = os.waitid(os.P_PID, p.pid, flags)
   return x is None or x.si_pid == 0
  if type(p.pid) is int and p.pid > 0 and live():
   if os.getpgid(p.pid) == p.pid and os.getsid(p.pid) == p.pid and live():
    try: p.kill()
    except ProcessLookupError: pass
 except (AttributeError, OSError, ValueError, TypeError, NotImplementedError): pass
 try: p.wait(timeout=5)
 except (sp.TimeoutExpired, OSError): pass
def bounded(argv, cap, cwd, env, end):
 left = end - time.monotonic()
 need(math.isfinite(left) and cap + 8 <= left <= 720)
 deadline = time.monotonic() + cap
 p = sp.Popen(argv, cwd=cwd, env=env, stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.PIPE, start_new_session=True)
 try:
  out = {p.stdout.fileno(): bytearray(), p.stderr.fileno(): bytearray()}
  with selectors.DefaultSelector() as sel:
   for fd in out: sel.register(fd, selectors.EVENT_READ)
   while sel.get_map():
    left = deadline - time.monotonic(); need(left > 0)
    for k, _ in sel.select(left):
     b = os.read(k.fd, min(65536, CAP + 1 - sum(map(len, out.values()))))
     if not b: sel.unregister(k.fd); continue
     out[k.fd].extend(b); need(sum(map(len, out.values())) <= CAP)
  left = deadline - time.monotonic(); need(left > 0)
  rc = p.wait(timeout=left)
  need(time.monotonic() <= min(deadline, end))
  return sp.CompletedProcess(argv, rc, bytes(out[p.stdout.fileno()]), bytes(out[p.stderr.fileno()]))
 except BaseException:
  if p.returncode is None: stop_direct(p)
  raise
 finally:
  p.stdout.close(); p.stderr.close()
def identity(s):
 return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
def stable_file(path, cap, executable=False):
 s=path.lstat()
 need(path.resolve(strict=True)==path and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=cap)
 if executable:need(os.access(path,os.X_OK))
 raw=path.read_bytes();after=path.lstat()
 need(len(raw)==s.st_size and identity(s)==identity(after))
 return sha(raw),identity(s)
def regular(path, digest):
 need(stable_file(path,CAP)[0]==digest)
def verify(stage):
 need(stage.is_dir() and stage.resolve() == stage and {p.name for p in stage.iterdir()} == set(PINS))
 for n, h in PINS.items(): regular(stage/n, h)
def source(repo, stage, end):
 need(repo.resolve()==repo and stage.resolve()==stage and not stage.exists() and stage.parent==repo.parent)
 base=repo/SRC
 regular(base/"derive.py","ff60002e79f305f70b42cc8dbc174bf03c0d463fe6d56d1575712bf89a3b1c21")
 regular(base/"main.swift",PINS["main.swift"])
 house=stage.parent/"source-home";tmp=stage.parent/"source-tmp"
 for folder in (house,tmp):folder.mkdir(mode=0o700)
 env={"PATH":os.environ["PATH"],"HOME":str(house),"TMPDIR":str(tmp),"LANG":"en_US.UTF-8",
      "GIT_TERMINAL_PROMPT":"0","GIT_NO_REPLACE_OBJECTS":"1","GIT_CONFIG_NOSYSTEM":"1",
      "GIT_CONFIG_GLOBAL":"/dev/null","GIT_CONFIG_SYSTEM":"/dev/null","PYTHONDONTWRITEBYTECODE":"1"}
 r=bounded([sys.executable,"-I","-B",str(base/"derive.py"),str(repo),str(stage)],60,repo,env,end)
 need(r.returncode==0 and r.stdout==b"MARKDOWN FEFF SOURCE ONLY EXACT REVERSIBLE\n" and r.stderr==b"")
 with (stage/"main.swift").open("xb") as f:f.write((base/"main.swift").read_bytes())
 verify(stage);print(SRC_MARK,flush=True)
DEVELOPER="/Applications/Xcode_27.3.app/Contents/Developer"
DEVELOPER_RC="/Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer"
def selected_developer():
 dev=P(DEVELOPER).resolve(strict=True)
 need(str(dev) in (DEVELOPER,DEVELOPER_RC) and dev.is_dir())
 return dev
def physical_sdk(raw,developer):
 dev=P(developer)
 need(dev.resolve(strict=True)==dev and dev.is_dir())
 parent=dev/"Platforms/MacOSX.platform/Developer/SDKs"
 need(parent.resolve(strict=True)==parent)
 candidate=P(raw);official=parent/"MacOSX.sdk"
 need(candidate==parent/"MacOSX27.3.sdk")
 physical=official.resolve(strict=True)
 need(physical.parent==parent and physical.name in ("MacOSX.sdk","MacOSX27.3.sdk") and physical.is_dir() and candidate.resolve(strict=True)==physical)
 for p in (candidate,official):
  if p.is_symlink():
   link=p.readlink()
   need(link in (P(physical.name),physical))
   link=p.parent/link if not link.is_absolute() else link
   need(not link.is_symlink())
 return physical
def compiler_path(raw,developer):
 p=P(raw);bindir=developer/"Toolchains/XcodeDefault.xctoolchain/usr/bin"
 need(p.name=="swiftc" and p.is_absolute() and p.parent.resolve(strict=True)==bindir and bindir.resolve(strict=True)==bindir)
 actual=p.resolve(strict=True)
 need(actual.parent==bindir and actual.is_file() and os.access(p,os.X_OK))
 return p,actual
def one_line(raw):
 need(raw.endswith(b"\n") and raw.count(b"\n")==1 and b"\r" not in raw)
 return raw[:-1].decode("utf8","strict")
def host(stage,work,end):
 need(os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and platform.system()=="Darwin" and platform.machine()=="arm64")
 verify(stage)
 need(work.parent==stage.parent and work.resolve()==work and not work.exists())
 left=end-time.monotonic();need(math.isfinite(left) and 498<=left<=720)
 work.mkdir(mode=0o700)
 for n in ("home","cache","tmp"):(work/n).mkdir(mode=0o700)
 env={"PATH":"/usr/bin:/bin:/usr/sbin:/sbin","LANG":"en_US.UTF-8","HOME":str(work/"home"),"TMPDIR":str(work/"tmp"),"DEVELOPER_DIR":DEVELOPER}
 def command(argv,cap):
  r=bounded(argv,cap,work,env,end);need(r.returncode==0);return r
 xr=["/usr/bin/xcrun","--sdk","macosx"]
 def toolchain():
  dev=selected_developer()
  need(command(["/usr/bin/xcodebuild","-version"],30).stdout==b"Xcode 27.3\nBuild version 27C47\n")
  sdk=physical_sdk(one_line(command(xr+["--show-sdk-path"],30).stdout),dev)
  need(one_line(command(xr+["--show-sdk-version"],30).stdout)=="27.3")
  swift,actual=compiler_path(one_line(command(xr+["--find","swiftc"],30).stdout),dev)
  v=command([str(swift),"--version"],30).stdout
  decoded=v.decode("utf8","strict")
  need(decoded.startswith("Apple Swift version ") and any(re.fullmatch(r"Target: arm64-apple-macosx[0-9.]+",line) for line in decoded.splitlines()))
  return (dev,sdk,swift,actual,identity(actual.stat()),identity(sdk.stat()),v)
 admitted=toolchain()
 dev,sdk,swift,actual,_,_,_=admitted
 print(SDK_MARK,flush=True)
 verify(stage)
 need(selected_developer()==dev and compiler_path(str(swift),dev)==(swift,actual))
 binary=work/"md-feff"
 command([str(swift),"-sdk",str(sdk),"-swift-version","5","-Onone","-module-cache-path",str(work/"cache"),*[str(stage/n) for n in PINS],"-o",str(binary)],120)
 first=stable_file(binary,16*2**20,True)
 need(command(["/usr/bin/lipo","-archs",str(binary)],20).stdout==b"arm64\n" and stable_file(binary,16*2**20,True)==first)
 verify(stage)
 print(COMPILE_MARK,flush=True)
 r=command([str(binary)],30)
 need(r.stdout==b"MARKDOWN FEFF: 4 EXACT PARSER BOUNDARIES ONLY\n" and r.stderr==b"")
 need(stable_file(binary,16*2**20,True)==first)
 need(command(["/usr/bin/lipo","-archs",str(binary)],20).stdout==b"arm64\n")
 need(toolchain()==admitted)
 verify(stage);need(stable_file(binary,16*2**20,True)==first)
 print(FINAL_MARK,flush=True)
if __name__ == "__main__":
 p = argparse.ArgumentParser()
 p.add_argument("mode", choices=("source", "host"))
 p.add_argument("--repo", type=P, required=True)
 p.add_argument("--stage", type=P, required=True)
 p.add_argument("--work", type=P)
 p.add_argument("--deadline", type=float, required=True)
 a = p.parse_args()
 try:
  if a.mode == "source": source(a.repo, a.stage, a.deadline)
  else: host(a.stage, a.work, a.deadline)
 except Exception:
  print("MARKDOWN FEFF " + a.mode.upper() + " BLOCKED", flush=True)
  raise SystemExit(1)
