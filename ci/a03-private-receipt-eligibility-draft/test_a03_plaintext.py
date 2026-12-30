import io, copy

def fields():
    return dict(kind=KIND,originRepo=PRODUCT,run="123",attempt="1",job="456",
        workflowCommit="1"*40,productRepo=PRODUCT,productBranch=BRANCH,
        productCommit="2"*40,productTree="3"*40,sourceSHA256="4"*64,
        planSHA256="5"*64,selector=CASE,clip="02-book.mp4")

def contents():
    # Deliberately non-media fixture bytes, never claim they are video.
    return {n: ("synthetic " + n).encode() for n in ALLOWED}

def manifest(e,files,result="complete"):
    return {"version":"A03-1","identity":copy.deepcopy(e),"result":result,
        "files":{n:{"bytes":len(v),"sha256":hashlib.sha256(v).hexdigest()} for n,v in files.items()},
        "missing":sorted(ALLOWED-set(files))}

def archive(files,m,extra=None,raw_manifest=None):
    dest=io.BytesIO()
    with tarfile.open(fileobj=dest,mode="w",format=tarfile.USTAR_FORMAT) as t:
        def add(n,v):
            i=tarfile.TarInfo(n); i.size=len(v); t.addfile(i,io.BytesIO(v))
        for n,v in sorted(files.items()): add(n,v)
        add("manifest.json",raw_manifest if raw_manifest is not None else json.dumps(m,sort_keys=True).encode())
        if extra:
            for n,v in extra:
                if isinstance(v,tarfile.TarInfo): t.addfile(v)
                else: add(n,v)
    return dest.getvalue()

def run_checks():
    e=fields(); f=contents(); m=manifest(e,f); a=archive(f,m)
    assert check_plain(io.BytesIO(a),e)=="eligible-for-private-review"
    fewer=dict(f); del fewer["02-book.mp4"]
    assert check_plain(io.BytesIO(archive(fewer,manifest(e,fewer,"failure"))),e)=="failure-only"
    bad=[]
    for key,value in [("kind","d09"),("run","124"),("attempt","2"),("job","457"),
        ("workflowCommit","9"*40),("productCommit","9"*40),("productTree","9"*40),
        ("sourceSHA256","9"*64),("planSHA256","9"*64),("productBranch","other"),
        ("originRepo","other/repo"),("productRepo","other/repo"),("selector","Other()"),
        ("clip","02-import.mp4")]:
        changed=dict(e); changed[key]=value
        bad.append((archive(f,manifest(changed,f)),e))
    bad.append((archive(fewer,manifest(e,fewer)),e))
    extra=dict(f); extra["03-turn76.mp4"]=b"extra"
    bad.append((archive(extra,manifest(e,extra)),e))
    bad.append((archive(f,m,extra=[("02-book.mp4",b"duplicate")]),e))
    changed=dict(f); changed["02-book.mp4"]+=b"changed"
    bad.append((archive(changed,m),e))
    bad.append((a[:-512]+b"X"*512,e))
    bad.append((a[:1024],e))
    link=tarfile.TarInfo("foreign"); link.type=tarfile.SYMTYPE; link.linkname="02-book.mp4"
    bad.append((archive(f,m,extra=[("foreign",link)]),e))
    raw=json.dumps(m).encode()
    bad.append((archive(f,m,raw_manifest=raw.replace(b'"version": "A03-1"',b'"version": "A03-1", "version": "A03-1"')),e))
    wrong=copy.deepcopy(m); wrong["files"]["02-book.mp4"]["bytes"]=True
    bad.append((archive(f,wrong),e))
    wrong=copy.deepcopy(m); wrong["missing"]=["02-book.mp4"]
    bad.append((archive(f,wrong),e))
    bad.append((archive(f,m,extra=[("../02-book.mp4",b"foreign")]),e))
    wrong=copy.deepcopy(m); wrong["result"]="pass"
    bad.append((archive(f,wrong),e))
    bad.append((archive(f,m),dict(e,attempt=True)))
    bad.append((a+b"\0"*10240,e))
    for i,(data,expected) in enumerate(bad):
        try: check_plain(io.BytesIO(data),expected)
        except Rejected: pass
        else: raise AssertionError("unexpectedly accepted control "+str(i))
    print("A03_PLAINTEXT_ELIGIBILITY_ONLY_OK positive=2 negative="+str(len(bad))+" media=NOT_TESTED auth=NOT_TESTED")

run_checks()
