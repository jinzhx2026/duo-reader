"""Dormant A03 plaintext TAR eligibility only. No receiver, crypto, I/O path or native proof.
Call only in future separately authorized receiver after authenticating outer cipher.
"""
import hashlib, json, re, tarfile

KIND = "a03-natural-open"
CASE = "DuoReaderUITests/ShelfAtlasTests/testShelfNaturalOpen()"
PRODUCT = "jinzhx2026/duo-reader"
BRANCH = "codex/shelf-atlas-273"
ALLOWED = frozenset(("02-book.mp4", "opening-events.tsv", "clips.jsonl",
    "opening-device.json", "displays.txt", "toolchain.txt", "build.json",
    "enumerated.json", "summary.json", "cases.json", "pts.txt", "cleanup.json"))
MAX = 4 * 1024**3
MAX_MEMBER = 1024**3
MAX_MANIFEST = 64 * 1024

class Rejected(ValueError):
    pass

def need(ok):
    if not ok:
        raise Rejected("A03 receipt rejected")

def sha(v, n):
    return type(v) is str and re.fullmatch("[0-9a-f]{%d}" % n, v) is not None

def idnum(v):
    return type(v) is str and re.fullmatch("[1-9][0-9]{0,19}", v) is not None

def unique(pairs):
    result = {}
    for k,v in pairs:
        need(k not in result)
        result[k]=v
    return result

def validate_expected(e):
    need(type(e) is dict and set(e)=={"kind","originRepo","run","attempt","job",
        "workflowCommit","productRepo","productBranch","productCommit","productTree",
        "sourceSHA256","planSHA256","selector","clip"})
    need(e["kind"]==KIND and e["originRepo"] in (PRODUCT,"jinzhx2026/duo-cloud-ci")
         and e["productRepo"]==PRODUCT and e["productBranch"]==BRANCH
         and e["selector"]==CASE and e["clip"]=="02-book.mp4")
    need(all(idnum(e[k]) for k in ("run","attempt","job")))
    need(all(sha(e[k],40) for k in ("workflowCommit","productCommit","productTree")))
    need(all(sha(e[k],64) for k in ("sourceSHA256","planSHA256")))

def exact(stream,n):
    # stream contract is a bounded binary anonymous seekable file/BytesIO
    value=stream.read(n)
    need(type(value) is bytes and len(value)==n)
    return value

def check_plain(stream, expected):
    validate_expected(expected)
    total=0; seen=set(); observed={}; manifest=None
    while True:
        header=exact(stream,512); total+=512
        need(total<=MAX)
        if header==b"\0"*512:
            need(exact(stream,512)==b"\0"*512); total+=512
            # Canonical USTAR writer pads the last record with no more than 19 blocks.
            trailing=stream.read(10240)
            need(type(trailing) is bytes and len(trailing) <= 9728 and
                len(trailing)%512==0 and not any(trailing) and stream.read(1)==b"")
            need(total+len(trailing)<=MAX)
            break
        # No GNU/PAX extensions, link, directory, sparse or alias entries.
        need(header[257:265]==b"ustar\0"+"00".encode() and header[156:157]==b"0"
             and not any(header[345:500]) and not any(header[157:257]))
        try:
            info=tarfile.TarInfo.frombuf(header,"utf-8","strict")
        except (tarfile.HeaderError, UnicodeError, ValueError):
            raise Rejected("A03 receipt rejected") from None
        name=info.name
        need(name not in seen and (name in ALLOWED or name=="manifest.json") and
             info.type==tarfile.REGTYPE and not info.linkname)
        seen.add(name)
        limit=MAX_MANIFEST if name=="manifest.json" else MAX_MEMBER
        need(type(info.size) is int and 0<info.size<=limit)
        padding=(-info.size)%512
        total+=info.size+padding; need(total<=MAX)
        if name=="manifest.json":
            raw=exact(stream,info.size)
            try:
                manifest=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)
            except (UnicodeError, ValueError):
                raise Rejected("A03 receipt rejected") from None
        else:
            h=hashlib.sha256(); remain=info.size
            while remain:
                part=exact(stream,min(remain,1024**2)); h.update(part); remain-=len(part)
            observed[name]={"bytes":info.size,"sha256":h.hexdigest()}
        if padding:
            need(exact(stream,padding)==b"\0"*padding)
    need(type(manifest) is dict and observed and
         set(manifest)=={"version","identity","result","files","missing"})
    need(manifest["version"]=="A03-1" and manifest["identity"]==expected)
    need(manifest["result"] in ("complete","failure"))
    missing=manifest["missing"]
    need(type(missing) is list and all(type(x) is str for x in missing) and
         len(set(missing))==len(missing) and set(missing)==ALLOWED-set(observed))
    files=manifest["files"]
    need(type(files) is dict and set(files)==set(observed))
    for name, record in files.items():
        need(type(record) is dict and set(record)=={"bytes","sha256"} and
            type(record["bytes"]) is int and record["bytes"]>0 and sha(record["sha256"],64)
            and record==observed[name])
    # Never call complete a product pass: raw media, metadata and cleanup yet unverified.
    need(manifest["result"]!="complete" or not missing)
    return "eligible-for-private-review" if manifest["result"]=="complete" else "failure-only"
