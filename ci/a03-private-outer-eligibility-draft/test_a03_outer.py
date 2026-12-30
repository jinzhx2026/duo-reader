import io, copy, warnings

def identity():
    return dict(kind=KIND,originRepo=PRODUCT,run="123",attempt="1",job="456",
        workflowCommit="1"*40,productRepo=PRODUCT,productBranch=BRANCH,
        productCommit="2"*40,productTree="3"*40,sourceSHA256="4"*64,
        planSHA256="5"*64,selector=CASE,clip="02-book.mp4")

def zip_bytes(entries, compression=zipfile.ZIP_STORED):
    b=io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",UserWarning)
        with zipfile.ZipFile(b,"w",compression=compression) as z:
            for n,v in entries: z.writestr(n,v)
    return b.getvalue()

def expected(zipdata,cipher):
    return dict(identity=identity(),zipBytes=len(zipdata),zipSHA256=hashlib.sha256(zipdata).hexdigest(),
        cipherBytes=len(cipher),cipherSHA256=hashlib.sha256(cipher).hexdigest(),member=OUTER_MEMBER)

def checks():
    # NOT ciphertext, just structural bytes. A prefix can never prove authentication.
    candidate=AGE_PREFIX+b" synthetic non-ciphertext test"
    archive=zip_bytes([(OUTER_MEMBER,candidate)])
    e=expected(archive,candidate)
    for z in [archive,zip_bytes([(OUTER_MEMBER,candidate)],zipfile.ZIP_DEFLATED)]:
        c=io.BytesIO()
        assert check_outer(io.BytesIO(z),c,expected(z,candidate))=="outer-bytes-eligible-unauthed"
        assert c.getvalue()==candidate
    bad=[]
    for key,v in [("zipBytes",len(archive)+1),("zipSHA256","0"*64),("cipherBytes",len(candidate)+1),
        ("cipherSHA256","0"*64),("member","probe.age"),("zipBytes",True),("cipherBytes",MAX+1)]:
        bad.append((archive,dict(e,**{key:v})))
    for key,v in [("kind","duo-transition"),("run","0"),("attempt",True),("clip","03-turn76.mp4")]:
        bad.append((archive,dict(e,identity=dict(identity(),**{key:v}))))
    for entries,data in [
        ([("probe.age",candidate)],candidate),
        ([("../object.age",candidate)],candidate),
        ([(OUTER_MEMBER,candidate),(OUTER_MEMBER,candidate)],candidate),
        ([(OUTER_MEMBER,candidate),("02-book.mp4",b"forbidden raw")],candidate),
        ([],candidate),
        ([("object.age/",candidate)],candidate),
        ([(OUTER_MEMBER,b"not an age prefix"*4)],b"not an age prefix"*4)]:
        z=zip_bytes(entries); bad.append((z,expected(z,data)))
    link=zipfile.ZipInfo(OUTER_MEMBER);link.create_system=3;link.external_attr=(stat.S_IFLNK|0o777)<<16
    z=zip_bytes([(link,candidate)]);bad.append((z,expected(z,candidate)))
    broken=bytearray(archive); i=archive.index(candidate); broken[i+len(candidate)-1]^=1
    broken=bytes(broken);bad.append((broken,expected(broken,candidate)))
    z=archive[:-12]; bad.append((z,expected(z,candidate)))
    for i,(z,exp) in enumerate(bad):
        c=io.BytesIO()
        try: check_outer(io.BytesIO(z),c,exp)
        except Rejected: assert c.getvalue()==b""
        else: raise AssertionError("unexpected outer accept "+str(i))
    print("A03_OUTER_BYTES_ONLY_OK positive=2 negative="+str(len(bad))+" auth=NOT_TESTED media=NOT_TESTED")

checks()
