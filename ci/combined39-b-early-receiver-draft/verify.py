"""Private fail-only V3 early-diagnostic receipt verifier. Never prints raw logs."""
import argparse, hashlib, json, os, re, stat, subprocess as sp, tempfile, zipfile
from pathlib import Path
from dataclasses import dataclass, field
MIB=1<<20
LIMIT=MIB
MAX_PLAIN=13*MIB
MAX_CIPHER=14*MIB
MAX_ZIP=15*MIB
AGE_HEADER=b"age-encryption.org/v1\n-> X25519"
SCHEMA="COMBINED39-B-V3-EARLY-1"
MEMBER="diagnostics.age"
NAMES=("input-journal","inputs.log","combined39-runner-regressions.log","closure-regressions.log","combined39-source-check.log","combined39-prepare.log")
STAGES=("ENCRYPTOR","FETCH","ANCESTRY","PINS","PACKAGE_TREES","GROUP_REGRESSIONS","CLOSURE_REGRESSIONS","SOURCE_CHECK","PREPARE")
LOG_STAGE=dict(zip(NAMES[2:],STAGES[5:]))
SEP=b"\n[private log bounded: middle omitted]\n"
class ReceiptError(ValueError):pass
def need(ok,msg):
    if not ok:raise ReceiptError(msg)
def sha_ok(x):return isinstance(x,str) and re.fullmatch(r"[0-9a-f]{64}",x) is not None
def pairs(values):
    out={}
    for k,v in values:need(k not in out,"duplicate JSON field");out[k]=v
    return out
def expected_identity(run,commit,phase,exit_status):
    need(isinstance(run,str) and re.fullmatch(r"[1-9][0-9]{0,19}",run) and isinstance(commit,str) and re.fullmatch(r"[0-9a-f]{40}",commit),"invalid expected run/commit")
    need(phase in STAGES[1:] and type(exit_status) is int and 1<=exit_status<=255,"invalid expected early phase/status")
def exact(stream,n):
    data=stream.read(n);need(len(data)==n,"truncated private frame");return data
def hash_copy(source,target,max_bytes):
    h=hashlib.sha256();total=0
    while True:
        chunk=source.read(MIB)
        if not chunk:break
        total+=len(chunk);need(total<=max_bytes,"bounded receipt size")
        h.update(chunk);target.write(chunk)
    return total,h.hexdigest()
def zip_cipher(path,zip_sha,cipher_sha,cipher):
    """Copy exact official ZIP to anonymous scratch, verify its sole cipher."""
    need(sha_ok(zip_sha) and sha_ok(cipher_sha),"expected digests required")
    path=Path(path)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as src,tempfile.TemporaryFile(buffering=0) as copied:
        before=os.fstat(src.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<before.st_size<=MAX_ZIP,"unsafe official ZIP")
        size,h=hash_copy(src,copied,MAX_ZIP);after=os.fstat(src.fileno())
        need(size==before.st_size==after.st_size and before.st_mtime_ns==after.st_mtime_ns and before.st_ctime_ns==after.st_ctime_ns and h==zip_sha,"official ZIP digest mismatch")
        copied.seek(0)
        with zipfile.ZipFile(copied) as z:
            entries=z.infolist();need(len(entries)==1,"exact one ZIP member")
            e=entries[0];mode=e.external_attr>>16
            need(e.filename==MEMBER and e.orig_filename==MEMBER and not e.is_dir() and stat.S_IFMT(mode) in (0,stat.S_IFREG) and not e.flag_bits&1 and e.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),"unexpected ZIP member")
            need(0<e.file_size<=MAX_CIPHER and 0<e.compress_size<=MAX_ZIP,"bounded ciphertext size")
            with z.open(e) as payload:n,h=hash_copy(payload,cipher,MAX_CIPHER)
            need(n==e.file_size and h==cipher_sha,"official cipher digest mismatch")
    cipher.seek(0);need(exact(cipher,len(AGE_HEADER))==AGE_HEADER,"not expected age X25519 envelope");cipher.seek(0)
@dataclass(frozen=True)
class Log:
    source_bytes:int
    retained:bytes=field(repr=False)
    @property
    def truncated(self):return self.source_bytes>2*LIMIT
    @property
    def retained_sha256(self):return hashlib.sha256(self.retained).hexdigest()
@dataclass(frozen=True)
class Early:
    run:str
    commit:str
    phase:str
    exit_status:int
    line:int
    logs:dict=field(repr=False)
    # This is a verified failure-only diagnostic, never a compiler result.
    @property
    def kind(self):return SCHEMA
    @property
    def result(self):return "fail"
    @property
    def compiler_result(self):return None
def expected_journal(phase,rc,line):
    order=STAGES[:STAGES.index(phase)+1]
    return "".join(f"BEGIN {s}\n"+"END "+s+(" 0\n" if s!=phase else f" {rc} line={line}\n") for s in order).encode()
def _parse_authenticated(stream,run,commit,phase,exit_status):
    """INTERNAL only. Caller must first verify both hashes and age authentication."""
    expected_identity(run,commit,phase,exit_status)
    raw=stream.readline(1024)
    need(0<len(raw)<1024 and raw.endswith(b"\n"),"bounded exact JSON header")
    obj=json.loads(raw,object_pairs_hook=pairs)
    need(type(obj) is dict and set(obj)=={"schema","status","phase","exit","line","commit","run"},"exact early schema")
    need(obj["schema"]==SCHEMA and obj["status"]=="fail" and obj["phase"]==phase and obj["run"]==run and obj["commit"]==commit,"early identity/status mismatch")
    need(type(obj["exit"]) is int and obj["exit"]==exit_status and type(obj["line"]) is int and 1<=obj["line"]<=100000,"early exit/line mismatch")
    need((json.dumps(obj,sort_keys=True)+"\n").encode()==raw,"noncanonical early header")
    logs={}
    for name in NAMES:
        need(exact(stream,1)==b"\n","exact frame boundary")
        raw=stream.readline(256)
        if raw==f"FILE {name} MISSING\n".encode():
            logs[name]=None;continue
        # Dots in filenames must not be treated as regex wildcards.
        match=re.fullmatch(rb"FILE "+re.escape(name.encode())+rb" bytes=(0|[1-9][0-9]{0,18})\n",raw)
        need(match is not None,"unknown/duplicate/malformed log frame")
        size=int(match[1]);need(size<=(1<<63)-1,"reported source size overflow")
        if size<=2*LIMIT:payload=exact(stream,size)
        else:
            head=exact(stream,LIMIT);need(exact(stream,len(SEP))==SEP,"invalid truncated log boundary");tail=exact(stream,LIMIT)
            payload=head+SEP+tail
        logs[name]=Log(size,payload)
    need(not stream.read(1),"unexpected trailing private frame")
    journal=logs["input-journal"]
    need(journal is not None and not journal.truncated and journal.retained==expected_journal(phase,exit_status,obj["line"]),"invalid exact failure-stage journal")
    need(logs["inputs.log"] is not None,"missing mandatory input log")
    for n,stage in LOG_STAGE.items():
        before=STAGES.index(stage)<STAGES.index(phase)
        after=STAGES.index(stage)>STAGES.index(phase)
        need(not before or logs[n] is not None,"completed stage missing log")
        need(not after or logs[n] is None,"future stage log unexpectedly present")
    return Early(run,commit,phase,exit_status,obj["line"],logs)
def verify(path,zip_sha,cipher_sha,run,commit,phase,exit_status,identity,age="age"):
    """Requires independently obtained official digests and public early marker.
    Authenticate before parsing; raw logs stay private in returned object.
    Caller must provide trusted age executable/identity; no fetch or key access here.
    """
    expected_identity(run,commit,phase,exit_status)
    with tempfile.TemporaryFile(buffering=0) as cipher,tempfile.TemporaryFile(buffering=0) as plain:
        zip_cipher(path,zip_sha,cipher_sha,cipher)
        # Native age encryption has no decompression; bounded ciphertext
        # implies bounded plaintext, additionally checked on actual output.
        p=sp.run([age,"--decrypt","-i",str(identity)],stdin=cipher,stdout=plain,stderr=sp.DEVNULL,timeout=180)
        need(p.returncode==0,"age authentication failed")
        need(0<plain.tell()<=MAX_PLAIN,"bounded early plaintext")
        plain.seek(0)
        return _parse_authenticated(plain,run,commit,phase,exit_status)
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive")
    for flag in ("zip-sha","cipher-sha","run","commit","phase","identity"):p.add_argument("--"+flag,required=True)
    p.add_argument("--exit",dest="exit_status",required=True,type=int);p.add_argument("--age",default="age")
    a=p.parse_args(argv)
    try:r=verify(a.archive,a.zip_sha,a.cipher_sha,a.run,a.commit,a.phase,a.exit_status,a.identity,a.age)
    except Exception: # Fail closed without exposing untrusted decoder errors or paths.
        print("PRIVATE EARLY DIAGNOSTIC REJECTED");return 1
    print("PRIVATE EARLY DIAGNOSTIC VERIFIED",r.kind,"fail",r.phase,r.exit_status)
    return 0 # receipt verification only; actual outcome is fail
if __name__=="__main__":raise SystemExit(main())
