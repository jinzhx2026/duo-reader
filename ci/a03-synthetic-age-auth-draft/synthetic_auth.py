"""Synthetic-only A03 actual age integration. Not a receiver or general input tool.
Executed with exact pinned plaintext+outer source and isolated verified age package.
"""
import io, os, resource, subprocess, tempfile
from pathlib import Path

LIMIT = 128 * 1024
DEADLINE = 10

def fixture_identity():
    return dict(kind=KIND,originRepo=PRODUCT,run="123",attempt="1",job="456",
        workflowCommit="1"*40,productRepo=PRODUCT,productBranch=BRANCH,
        productCommit="2"*40,productTree="3"*40,sourceSHA256="4"*64,
        planSHA256="5"*64,selector=CASE,clip="02-book.mp4")

def make_tar(e):
    # Deliberately not actual video or private records.
    files={n:("synthetic only "+n).encode() for n in ALLOWED}
    manifest={"version":"A03-1","identity":e,"result":"complete",
        "files":{n:{"bytes":len(v),"sha256":hashlib.sha256(v).hexdigest()} for n,v in files.items()},
        "missing":[]}
    files["manifest.json"]=json.dumps(manifest,sort_keys=True).encode()
    output=io.BytesIO()
    with tarfile.open(fileobj=output,mode="w",format=tarfile.USTAR_FORMAT) as archive:
        for n,v in sorted(files.items()):
            item=tarfile.TarInfo(n);item.size=len(v);archive.addfile(item,io.BytesIO(v))
    return output.getvalue()

def command(argv, data, home):
    # Direct child only. Python subprocess kills/reaps on timeout. OS bounds file writes,
    # including named synthetic identity and anonymous stdout. No capture of stderr.
    need(type(data) is bytes and len(data)<=LIMIT)
    def limit():
        resource.setrlimit(resource.RLIMIT_FSIZE,(LIMIT,LIMIT))
    with tempfile.TemporaryFile(dir=home) as source, tempfile.TemporaryFile(dir=home) as result:
        source.write(data);source.seek(0)
        p=subprocess.run(argv,stdin=source,stdout=result,stderr=subprocess.DEVNULL,
            env={"PATH":"/usr/bin:/bin","HOME":str(home),"LC_ALL":"C"},cwd=home,
            timeout=DEADLINE,check=False,preexec_fn=limit)
        if p.returncode:
            result.seek(0);result.truncate(0)
            return p.returncode,b""
        need(result.tell()<=LIMIT);result.seek(0)
        value=result.read(LIMIT+1);need(len(value)<=LIMIT)
        return 0,value

def keypair(keygen,home,name):
    path=home/name
    need(not path.exists())
    rc,out=command([keygen,"-o",str(path)],b"",home)
    need(rc==0 and path.is_file() and not path.is_symlink()
        and path.stat().st_uid==os.getuid() and path.stat().st_mode&0o077==0)
    rc,out=command([keygen,"-y",str(path)],b"",home)
    need(rc==0)
    recipient=out.decode("ascii","strict").strip()
    need(re.fullmatch("age1[0-9a-z]{58}",recipient) is not None)
    return path,recipient

def zip_actual(data):
    output=io.BytesIO()
    with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_STORED) as archive:
        archive.writestr(OUTER_MEMBER,data)
    return output.getvalue()

def expected_actual(z,data,e):
    return dict(identity=e,zipBytes=len(z),zipSHA256=hashlib.sha256(z).hexdigest(),
        cipherBytes=len(data),cipherSHA256=hashlib.sha256(data).hexdigest(),member=OUTER_MEMBER)

def envelope(data,e):
    z=zip_actual(data); stream=io.BytesIO()
    need(check_outer(io.BytesIO(z),stream,expected_actual(z,data,e))==
         "outer-bytes-eligible-unauthed")
    return stream.read()

def fixture(age,keygen,home):
    # No arbitrary real input/recipient/identity is accepted. These are actual
    # fresh random synthetic identities created and destroyed within private root.
    a,recipient=keypair(keygen,home,"fixture-a.txt")
    b,other=keypair(keygen,home,"fixture-b.txt")
    need(recipient!=other)
    identity=fixture_identity(); plain=make_tar(identity)
    rc,cipher=command([age,"--encrypt","--recipient",recipient],plain,home)
    need(rc==0 and cipher!=plain and cipher.startswith(AGE_PREFIX))
    def decrypt(data,key,e):
        return command([age,"--decrypt","--identity",str(key)],envelope(data,e),home)
    rc,value=decrypt(cipher,a,identity)
    need(rc==0 and value==plain and check_plain(io.BytesIO(value),identity)=="eligible-for-private-review")
    # Recompute trusted outer hashes for altered test fixtures so that actual
    # decryption, not an earlier byte-integrity rejection, is what denies.
    for altered,key in [(cipher,b),(cipher[:-1]+bytes([cipher[-1]^1]),a),(cipher[:-4],a)]:
        rc,value=decrypt(altered,key,identity)
        need(rc>0 and value==b"")
    wrong=dict(identity,job="457")
    rc,value=decrypt(cipher,a,wrong)
    need(rc==0 and value==plain)
    try: check_plain(io.BytesIO(value),wrong)
    except Rejected: pass
    else: raise AssertionError("wrong independent identity accepted")
    print("A03_SYNTHETIC_AGE_AUTH_ONLY_OK positive=1 negative=4 media=NOT_TESTED receiver=NOT_TESTED")

def main():
    # The wrapper MUST verify exact package before invoking. No path to real key or media.
    import sys
    need(len(sys.argv)==2 and os.getuid()!=0)
    prefix=Path(sys.argv[1]).resolve(strict=True)
    age=str(prefix/"usr/bin/age");keygen=str(prefix/"usr/bin/age-keygen")
    for item in (Path(age),Path(keygen)):
        need(item.is_file() and not item.is_symlink() and os.access(item,os.X_OK))
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="a03-auth-") as path:
        home=Path(path)
        fixture(age,keygen,home)
    need(not home.exists())

main()
