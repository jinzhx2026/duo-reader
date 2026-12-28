#!/usr/bin/env python3
"""Frozen source reconstruction and actual disposable SQL observation controls."""
import ctypes,ctypes.util,hashlib,json,re,sqlite3,subprocess,sys,tempfile
from pathlib import Path
BASE="f33efebafe82734fbd6ce8093e6965c35d211a7c"
SUPPORT={
  "DuoReader/CollectionStore.swift": "3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d",
  "DuoReader/PassageSearchView.swift": "1534f4ad8ca04081b9b68220f35908898a5b9aa2a86a4876189e737a977e6e2c",
  "DuoReader/CollectionPassages.swift": "766d0d15a708c68fa046060d8f059cabae3c05aae7839dbe0f306158c6c6b8b9",
  "DuoReader/PassageIndex.swift": "5db1ed90890aca47a31d685c53af933d2388a45a4fd6483c955602ac3ca3c653",
  "ci/f02-f03-minimal-integration-draft/minimal-integration.patch": "cee0d895891a5b1d4920d89cd01fbc69595c36ffd08981bf0ae0a6aa62594f45",
  "ci/f03-position-domain-draft/position-domain.patch": "94db9af651fde9fed9b0543d81259a1d2def05101c75ddc445f837889fc4d2fc",
  "ci/f03-original-utf8-identity-draft/selected.patch": "a0b6ea082623677fd0728c2889da32d7e774aff8ff55abc94010ab95431f1796",
  "ci/f03-original-repair-transaction-review/check.py": "31477fd430b602c8b9eed9e6557737f848ee0438c367b2e60549ed4537d6bcb1"
}
PRE={
  "worker": "2ddb1ae7c70d9cd6ce10282406ddc6efd129ad496b2e087d976db9ca89ee7850",
  "index": "57923ed840627bfe2f325f886bb5cc0bb7caa28148fc6e3637f61448c03579b2",
  "store": "3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d",
  "ui": "1534f4ad8ca04081b9b68220f35908898a5b9aa2a86a4876189e737a977e6e2c"
}
POST={
  "worker": "cbd3ab0453d9fc93632ecb6bad6de01041c74118235ebfaf9435c402641e3349",
  "index": "936905412610e283ffe1c82d173377bf88aa23e260a49652c40e4dc8220a6ea4",
  "store": "89dc168988ba33cde02f6a719e90c4aae64205550a80af70acb881564ef7ef79",
  "ui": "8bf4528eedae876f9e0dd0014129aac348e3a1194e30a626dbc18c01c2c4d9bd"
}
PATCH="b245ba88748cd0618d6ba28dae4d915c8551e5ad7a8c68f7a06b5fec871a2c99"
PATHS={
  "worker": "DuoReader/CollectionPassages.swift",
  "index": "DuoReader/PassageIndex.swift",
  "store": "DuoReader/CollectionStore.swift",
  "ui": "DuoReader/PassageSearchView.swift"
}
PRIOR_CHECK="ci/f03-original-repair-transaction-review/check.py"
def require(ok,label):
    if not ok: raise RuntimeError(label)
def sha(s):return hashlib.sha256(s.encode("utf-8")).hexdigest()
def reconstruct(v,patch):
    for path,pin in SUPPORT.items():require(sha(v[path])==pin,"support drift "+path)
    require(sha(patch)==PATCH,"patch drift")
    api={"__name__":"review"}
    exec(compile(v[PRIOR_CHECK],PRIOR_CHECK,"exec"),api)
    index=api["assemble"]({k:v[k] for k in api["PINS"]})
    pw=v[api["PRIOR"]].split("diff --git a/"+api["INDEX"])[0]
    worker=api["apply"](api["apply"](v[api["WORKER"]],pw),v[api["GUARD"]])
    pre={"worker":worker,"index":index,"store":v[api["STORE"]],"ui":v[api["UI"]]}
    chunks=re.split(r"(?m)^diff --git a/([^\n ]+) b/[^\n]+\n",patch)
    require(len(chunks)==9 and chunks[0]=="","four patch files")
    bypath={chunks[i]:chunks[i+1] for i in range(1,len(chunks),2)}
    require(set(bypath)==set(PATHS.values()),"patch paths")
    out={}
    for k,path in PATHS.items():
        require(sha(pre[k])==PRE[k],"preimage "+k)
        out[k]=api["apply"](pre[k],bypath[path])
        require(sha(out[k])==POST[k] and api["apply"](out[k],bypath[path],True)==pre[k],"post/inverse "+k)
    idx=out["index"].split("static func confirmObservedRow(",1)[1].split("private func check",1)[0]
    workerObs=out["worker"].split("func confirmOriginalMismatch(",1)[1].split("func original(",1)[0]
    workerOrig=out["worker"].split("func original(",1)[1]
    storeObs=out["store"].split("func revalidatePassageMismatch(",1)[1].split("func retryPassages(",1)[0]
    ui=out["ui"]
    require("SQLITE_OPEN_READONLY | SQLITE_OPEN_FULLMUTEX | SQLITE_OPEN_NOFOLLOW" in idx and 'sqlite3_db_readonly(handle, "main") == 1' in idx,"read-only admission")
    require("SQLITE_OPEN_CREATE" not in idx and "sqlite3_open(" not in idx and "CREATE TABLE" not in idx and "sqlite3_exec" not in idx,"no bootstrap")
    require("SELECT CAST(p.body AS BLOB)" in idx and "Data(bytes: data, count: observed.count) == observed" in idx,"exact row bytes")
    require("checkedSnapshot(source, stamp: witness.stamp)" in workerObs and "confirmObservedRow" in workerObs and "confirmObservedRow" not in workerOrig,"explicit separate observation")
    require("throw OriginalMismatch" in workerOrig and "match.text[cachedRange].utf8.elementsEqual(match.phrase.utf8)" in workerOrig,"verified cached literal")
    require(storeObs.count("request.generation == passageGeneration")==3 and storeObs.count("passageSources?[source.key] == source")==3,"generation rechecks")
    require("Button(\"重新核对这一册\")" in ui and "仅核对缓存，不修复或更改原件。" in ui and "尚未修复" in ui,"truthful explicit UI")
    sql=re.findall(r'let sql = """\s*(SELECT CAST\(p\.body AS BLOB\).*?)\s*"""',idx,re.S)
    require(len(sql)==1,"observation SQL")
    schemas=api["extract"](index)[0]
    print("FOUR SOURCE PATCHES EXACT APPLY/INVERSE; EXPLICIT READ-ONLY/GENERATION GUARDS")
    return schemas,sql[0]

def fixtures(db,schemas):
    for statement in schemas:db.execute(statement)
    rows=[("a","r",0,"木船 café"),("a","r",1,"第二段"),("a","r",2,"第三段"),
          ("b","s",0,"木船 cafe\u0301"),("b","s",1,"健康书")]
    db.executemany("INSERT INTO passages(book,rev,pos,body) VALUES(?,?,?,?)",rows)
    db.executemany("INSERT INTO passage_counts(book,rev,rows) VALUES(?,?,?)",[("a","r",3),("b","s",2)])
    db.commit()
def observe(db,sql,key,rev,pos,count,exact):
    rows=db.execute(sql,(key,rev,pos,count)).fetchall()
    return rows==[(exact.encode("utf-8"),)]
def checks(schemas,sql):
    db=sqlite3.connect(":memory:")
    fixtures(db,schemas)
    initial=tuple(db.execute("SELECT rowid,book,rev,pos,CAST(body AS BLOB) FROM passages ORDER BY book,pos"))
    require(observe(db,sql,"a","r",0,3,"木船 café"),"exact witness")
    require(not observe(db,sql,"a","r",0,3,"木船 cafe\u0301"),"canonical byte mismatch")
    require(not observe(db,sql,"a","old",0,3,"木船 café"),"stale revision")
    require(not observe(db,sql,"a","r",1,3,"木船 café"),"wrong position")
    require(not observe(db,sql,"a","r",0,2,"木船 café"),"wrong expected count")
    require(not observe(db,sql,"gone","r",0,3,"木船 café"),"absent book")
    for label,mutation,args in [
        ("changed same-length spelling","UPDATE passages SET body=? WHERE book='a' AND pos=0",("木船 cafe\u0301",)),
        ("fractional position","UPDATE passages SET pos=1.5 WHERE book='a' AND pos=1",()),
        ("mixed revision","UPDATE passages SET rev='new' WHERE book='a' AND pos=1",()),
        ("BLOB text type","UPDATE passages SET body=? WHERE book='a' AND pos=0",(sqlite3.Binary("木船 café".encode()),)),
        ("missing row","DELETE FROM passages WHERE book='a' AND pos=2",()),
        ("missing witness","DELETE FROM passage_counts WHERE book='a'",()),
        ("fractional witness","UPDATE passage_counts SET rows=3.1 WHERE book='a'",()),
    ]:
        db.execute("BEGIN")
        db.execute(mutation,args)
        require(not observe(db,sql,"a","r",0,3,"木船 café"),label)
        require(observe(db,sql,"b","s",0,2,"木船 cafe\u0301"),"healthy B under "+label)
        db.rollback()
        require(tuple(db.execute("SELECT rowid,book,rev,pos,CAST(body AS BLOB) FROM passages ORDER BY book,pos"))==initial,"rollback "+label)
    db.close()
    print("ACTUAL SQLITE: 13 reject/positive observation cases + healthy B unaffected")
def disk(schemas,sql):
    # Optional disposable disk-mode control, requires writable scratch.
    with tempfile.TemporaryDirectory(prefix="f03-ro-observation-") as temp:
        path=Path(temp)/"fixture.sqlite"
        db=sqlite3.connect(path)
        fixtures(db,schemas)
        db.close()
        before=path.read_bytes()
        ro=sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)
        require(observe(ro,sql,"a","r",0,3,"木船 café"),"read-only existing")
        try:ro.execute("DELETE FROM passages")
        except sqlite3.OperationalError:pass
        else:raise RuntimeError("read-only mutation unexpectedly passed")
        ro.close()
        require(path.read_bytes()==before,"read-only database byte drift")
        missing=Path(temp)/"missing.sqlite"
        try:
            connection=sqlite3.connect(missing.as_uri()+"?mode=ro",uri=True)
        except sqlite3.OperationalError:pass
        else:
            connection.close();raise RuntimeError("read-only missing file opened")
        require(not missing.exists(),"missing original unexpectedly created")
        # The Python sqlite3 mode=ro URI does not expose NOFOLLOW.
        # Exercise the corresponding actual C API flags independently;
        # the system SQLite may differ from Python's SQLite or Apple SDK.
        name=ctypes.util.find_library("sqlite3")
        require(name is not None,"system SQLite library unavailable")
        lib=ctypes.CDLL(name)
        lib.sqlite3_open_v2.argtypes=[ctypes.c_char_p,ctypes.POINTER(ctypes.c_void_p),ctypes.c_int,ctypes.c_char_p]
        lib.sqlite3_open_v2.restype=ctypes.c_int
        lib.sqlite3_close.argtypes=[ctypes.c_void_p]
        lib.sqlite3_close.restype=ctypes.c_int
        lib.sqlite3_db_readonly.argtypes=[ctypes.c_void_p,ctypes.c_char_p]
        lib.sqlite3_db_readonly.restype=ctypes.c_int
        lib.sqlite3_libversion.restype=ctypes.c_char_p
        flags=0x00000001|0x00010000|0x01000000 # READONLY | FULLMUTEX | NOFOLLOW
        def c_open(value,expected):
            handle=ctypes.c_void_p()
            rc=lib.sqlite3_open_v2(str(value).encode("utf-8"),ctypes.byref(handle),flags,None)
            try:
                require((rc==0)==expected,"C API readonly/nofollow outcome")
                if expected:require(lib.sqlite3_db_readonly(handle,b"main")==1,"C API readonly")
            finally:
                if handle:lib.sqlite3_close(handle)
        # The temporary root may itself use a known platform alias;
        # canonicalize only the synthetic fixture parent for this test.
        # Do not resolve the symlink being tested or change the app path.
        direct=path.resolve()
        alias=direct.with_name("alias.sqlite")
        alias.symlink_to(direct)
        c_open(direct,True)
        c_open(alias,False)
        c_open(direct.with_name("still-missing.sqlite"),False)
        require(not direct.with_name("still-missing.sqlite").exists(),"C API created missing DB")
        require(path.read_bytes()==before,"C API readonly drift")
        print("ACTUAL SYSTEM SQLITE C API "+lib.sqlite3_libversion().decode()+": plain path readonly; symlink and missing rejected")
    print("ACTUAL SQLITE DISK RO: existing unchanged; write rejected; missing not created")
if __name__=="__main__":
    repo=sys.argv[1]
    read=lambda ref,path:subprocess.check_output(["git","-C",repo,"show",ref+":"+path]).decode("utf-8")
    v={path:read(BASE,path) for path in SUPPORT}
    for path in SUPPORT:require(read("HEAD",path)==v[path],"HEAD drift "+path)
    patch=(Path(__file__).resolve().parent/"admission.patch").read_bytes().decode("utf-8")
    schemas,sql=reconstruct(v,patch)
    checks(schemas,sql)
    if "--disk" in sys.argv:disk(schemas,sql)
    print("NO SWIFT / PRODUCT / UI / FILES OR REPAIR")
