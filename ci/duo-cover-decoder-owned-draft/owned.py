"""Dormant source-specific direct-child compiler/decoder. No CLI or workflow."""
import hashlib
import math
import os
from pathlib import Path
import platform
import selectors
import stat
import struct
import subprocess as sp
import time
import types
from dataclasses import dataclass

ADAPTER="ci/duo-cover-original-decoder-draft/adapter.py"
ADAPTER_SHA="045e644c676e37ba99ff57ebe4d08128d96ae050e7b3beab0f4cfc4d1be9f4b3"
BUDGET="ci/duo-cover-only-budget-draft/check.py"
BUDGET_SHA="0fddf3195f751d3ae534e4e901fc05830f7fa962cf29c1693ba9ba9a994c6789"
DEV=Path("/Applications/Xcode_27.3.app/Contents/Developer")
COMPILER=DEV/"Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"
TOOLCHAIN=b"Xcode 27.3\nBuild version 27C47\n27.3\n"
COMPILE=300
DECODE=420
REAP=2
MAX_LOG=8<<20
MAX_BINARY=256<<20
MAX_ROWS=128<<20
CPU_ARM64=0x0100000c
class OwnedError(RuntimeError):pass
def need(ok,msg):
    if not ok:raise OwnedError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def regular(path,cap,*,execute=False):
    path=Path(path)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(fd)
        need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=cap,"unsafe owned file")
        need(not execute or a.st_mode&stat.S_IXUSR,"owned executable unavailable")
        raw=f.read(cap+1);b=os.fstat(fd);c=path.lstat()
        def key(x):return (x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_nlink)
        need(len(raw)==a.st_size and key(a)==key(b)==key(c),"owned file changed")
        return raw
def load(repo,name,digest):
    path=Path(repo).resolve()/name
    need(path.resolve()==path,"reviewed source path")
    raw=regular(path,1<<20);need(sha(raw)==digest,"reviewed source digest")
    m=types.ModuleType("cover_owned_"+path.stem);m.__file__=str(path)
    exec(compile(raw,str(path),"exec"),m.__dict__)
    return m
def load_adapter(repo):
    a=load(repo,ADAPTER,ADAPTER_SHA)
    need((a.HISTORICAL_COMPILE_SECONDS,a.HISTORICAL_DECODE_SECONDS,a.MAX_ROWS)==(COMPILE,DECODE,MAX_ROWS),"decoder contract drift")
    return a

@dataclass(frozen=True)
class Envelope:
    origin: float
    deadline: float
    bounds: tuple
    @classmethod
    def reviewed(cls,repo,origin,deadline,bounds):
        b=load(repo,BUDGET,BUDGET_SHA);b.verify_sources(repo)
        need(type(bounds) is dict and tuple(bounds)==tuple(b.STAGES),"exact future stage inventory")
        need(type(origin) in (int,float) and type(deadline) in (int,float)
             and math.isfinite(origin) and math.isfinite(deadline) and 0<deadline-origin<=7200,"absolute envelope")
        for n,x in bounds.items():
            need(type(x) is int and x>0 and (b.STAGES[n] is None or x==b.STAGES[n]),"unproved or changed reserve")
        need(bounds["prepare-source-build-decoder"]>=COMPILE+REAP and bounds["original-decode-replay"]>=DECODE+REAP,"command/reap reserve")
        return cls(origin,deadline,tuple(bounds.items()))
    def admit(self,phase,now):
        need(type(now) in (int,float) and math.isfinite(now) and self.origin<=now<=self.deadline,"absolute clock")
        names=[n for n,_ in self.bounds]
        need(phase in ("prepare-source-build-decoder","original-decode-replay"),"unexpected phase")
        i=names.index(phase);total=sum(v for _,v in self.bounds[i:])
        need(self.deadline-now>=total,"insufficient complete phase/cleanup/transfer reserve")
        # End of current complete stage, downstream reserves never borrowed.
        return self.deadline-sum(v for _,v in self.bounds[i+1:])

def _checked_envelope(repo,value):
    need(type(value) is Envelope,"single absolute envelope")
    need(Envelope.reviewed(repo,value.origin,value.deadline,dict(value.bounds))==value,
         "changed or unproved absolute envelope")
    return value

def _owned_reap(child):
    need(type(child) is sp.Popen,"owned direct child handle")
    if child.poll() is not None:return True
    try:child.kill()
    except ProcessLookupError:pass
    try:child.wait(timeout=REAP)
    except sp.TimeoutExpired:return False
    return child.poll() is not None

def _run(argv,cwd,env,*,timeout,stage_deadline,stdout_cap,stderr_cap):
    """Only local direct child handle, bounded pipes, no group/name/service signal.
    Source command caps are requested waits, not a proof Popen/kernel/descendants
    or the whole job has a finite measured duration.
    """
    need(type(timeout) in (int,float) and math.isfinite(timeout) and timeout>0,"command limit")
    need(all(type(v) is int and v>0 for v in (stdout_cap,stderr_cap)),"output caps")
    start=time.monotonic();end=start+timeout
    need(end+REAP<=stage_deadline,"insufficient command/reap reserve")
    child=sp.Popen(argv,cwd=cwd,env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
    try:
        need(type(child) is sp.Popen,"owned direct child handle")
        buffers=[bytearray(),bytearray()];limits=[stdout_cap,stderr_cap]
        with selectors.DefaultSelector() as sel:
            for i,pipe in enumerate((child.stdout,child.stderr)):sel.register(pipe,selectors.EVENT_READ,i)
            while sel.get_map():
                left=end-time.monotonic();need(left>0,"direct child timeout")
                for key,_ in sel.select(left):
                    i=key.data;remaining=limits[i]-len(buffers[i])
                    chunk=os.read(key.fd,min(65536,remaining+1))
                    if not chunk:sel.unregister(key.fileobj);continue
                    need(len(chunk)<=remaining,"direct child output bound")
                    buffers[i].extend(chunk)
        left=end-time.monotonic();need(left>0,"direct child timeout")
        try:rc=child.wait(timeout=left)
        except sp.TimeoutExpired:raise OwnedError("direct child timeout") from None
        need(time.monotonic()<=end and rc==0 and child.poll()==0,"direct child unsuccessful")
        return tuple(bytes(v) for v in buffers)
    finally:
        settled=False
        try:settled=_owned_reap(child)
        finally:
            child.stdout.close();child.stderr.close()
        need(settled,"direct child reap unconfirmed")

def arm64(raw,*,thin):
    """Bounded Mach-O executable header check (not executable-signature attestation)."""
    def header(off,size):
        if size<32 or off<0 or off+size>len(raw):return False
        magic,cpu,_,kind=struct.unpack_from("<IIII",raw,off)
        return magic==0xfeedfacf and cpu==CPU_ARM64 and kind==2
    if header(0,len(raw)):return True
    if thin or len(raw)<8:return False
    magic,count=struct.unpack_from(">II",raw)
    if magic not in (0xcafebabe,0xcafebabf) or not 1<=count<=16:return False
    width=20 if magic==0xcafebabe else 32
    if len(raw)<8+count*width:return False
    hits=[]
    for i in range(count):
        off=8+i*width
        if width==20:cpu,_,pos,size,_=struct.unpack_from(">IIIII",raw,off)
        else:cpu,_,pos,size,_,_=struct.unpack_from(">IIQQII",raw,off)
        if pos<8+count*width or size==0 or pos+size>len(raw):return False
        if cpu==CPU_ARM64:hits.append(header(pos,size))
    return hits==[True]
def compiler_identity():
    need(platform.system()=="Darwin" and platform.machine()=="arm64","exact native host required")
    resolved=COMPILER.resolve(strict=True)
    need(resolved.is_relative_to(DEV/"Toolchains/XcodeDefault.xctoolchain/usr/bin"),"unexpected compiler path")
    raw=regular(resolved,MAX_BINARY,execute=True)
    need(arm64(raw,thin=False),"compiler missing arm64 executable")
    return dict(path=str(resolved),sha256=sha(raw),bytes=len(raw))
def _env(work):
    return dict(PATH="/usr/bin:/bin",HOME=str(Path.home()),LANG="en_US.UTF-8",
                DEVELOPER_DIR=str(DEV),TMPDIR=str(work))
def _work(path):
    path=Path(path)
    need(path.is_absolute() and path.resolve()==path and path.is_dir()
         and path.stat().st_uid==os.getuid() and not (path.stat().st_mode&0o077),"private owned scratch")
    return path
def _binary(path):
    raw=regular(path,MAX_BINARY,execute=True)
    need(arm64(raw,thin=True),"decoder not exact thin arm64 executable")
    return dict(sha256=sha(raw),bytes=len(raw))
def _toolchain(raw):
    need(type(raw) is bytes and raw==TOOLCHAIN,"exact prior observed Xcode/SDK identity")
    return sha(raw)
def build(repo,work,envelope,toolchain):
    """Dormant integration: caller must independently attest entire bounds/toolchain.
    No production caller yet; unknown source-bound duration still blocks.
    """
    _checked_envelope(repo,envelope)
    envelope.admit("prepare-source-build-decoder",time.monotonic())
    a=load_adapter(repo);work=_work(work)
    need(not any(work.iterdir()),"decoder build scratch not fresh")
    source=work/"cover_decode.swift";binary=work/"cover_decode"
    source_bytes=a.render(regular(Path(repo)/"ci/phone_decode.swift",1<<20))
    with source.open("xb") as f:f.write(source_bytes)
    compiler=compiler_identity();ts=_toolchain(toolchain)
    cutoff=envelope.admit("prepare-source-build-decoder",time.monotonic())
    # The resolved compiler identity is fixed, no PATH lookup or group kill.
    stdout,stderr=_run([str(COMPILER),"-O",str(source),"-o",str(binary)],work,_env(work),
                       timeout=COMPILE,stage_deadline=cutoff,stdout_cap=MAX_LOG,stderr_cap=MAX_LOG)
    need(compiler_identity()==compiler and sha(regular(source,1<<20))==a.POST_SHA,"compiler/source drift")
    b=_binary(binary)
    need(time.monotonic()<=cutoff,"build complete phase reserve missed")
    return dict(sourceSHA=a.POST_SHA,compiler=compiler,toolchainSHA=ts,binary=b,
                compileStdoutSHA=sha(stdout),compileStderrSHA=sha(stderr))
def decode(repo,work,proof,envelope,toolchain,binding,expected_sha,*,cleanup_checked):
    """Only after caller independently verifies strict device cleanup; no native claim."""
    _checked_envelope(repo,envelope)
    need(cleanup_checked is True,"cleanup proof required")
    cutoff=envelope.admit("original-decode-replay",time.monotonic())
    a=load_adapter(repo);work=_work(work);proof=_work(proof)
    need(proof.name=="citation-proof" and proof not in (work,*work.parents)
         and work not in proof.parents,"separate private proof and decoder roots")
    binary=work/"cover_decode";source=work/"cover_decode.swift";original=proof/"02-book.mp4"
    def inputs():
        return dict(sourceSHA=sha(regular(source,1<<20)),compiler=compiler_identity(),
                    toolchainSHA=_toolchain(toolchain),binary=_binary(binary))
    expected={k:binding[k] for k in ("sourceSHA","compiler","toolchainSHA","binary")}
    need(inputs()==expected and expected["sourceSHA"]==a.POST_SHA,"precompiled decoder binding drift")
    before=a.snapshot(original);need(before["sha256"]==expected_sha,"recorded original digest mismatch")
    cutoff=envelope.admit("original-decode-replay",time.monotonic())
    rows,stderr=_run([str(binary)],proof.parent,_env(work),timeout=DECODE,stage_deadline=cutoff,
                     stdout_cap=MAX_ROWS,stderr_cap=MAX_LOG)
    need(inputs()==expected,"decoder binding changed")
    result=a.verify(repo,original,rows,before,expected_sha)
    need(time.monotonic()<=cutoff,"decode/replay phase reserve missed")
    return rows,dict(result,decoderBinding=expected,decoderStderrSHA=sha(stderr))
