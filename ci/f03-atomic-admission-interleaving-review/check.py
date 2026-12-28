#!/usr/bin/env python3
"""Source-pinned SQLite commit interleavings; no Swift/real App/Files."""
import hashlib,sqlite3,subprocess,sys,threading

BASE="0732d55608ffea4ed52e69ff2367bcf6435d4fe3"
PRIOR_CHECK="ci/f03-original-repair-transaction-review/check.py"
ADMISSION="ci/f03-original-mismatch-admission-draft/admission.patch"
PRIOR_SHA="31477fd430b602c8b9eed9e6557737f848ee0438c367b2e60549ed4537d6bcb1"
ADMISSION_SHA="b245ba88748cd0618d6ba28dae4d915c8551e5ad7a8c68f7a06b5fec871a2c99"
def require(ok,why):
    if not ok:raise RuntimeError(why)
def sha(s):return hashlib.sha256(s.encode("utf-8")).hexdigest()

def source_contract(v):
    require(sha(v[PRIOR_CHECK])==PRIOR_SHA,"prior checker drift")
    # Root replay may have tightened a candidate without changing the
    # substantive race. Require exact admission patch before reading it.
    require(sha(v[ADMISSION])==ADMISSION_SHA,"admission patch drift")
    api={"__name__":"contract"}
    exec(compile(v[PRIOR_CHECK],PRIOR_CHECK,"exec"),api)
    selected=api["assemble"]({k:v[k] for k in api["PINS"]})
    store=v[api["STORE"]]
    worker=api["apply"](v[api["WORKER"]],v[api["PRIOR"]].split("diff --git a/"+api["INDEX"])[0])
    change=store.split("@discardableResult func change(",1)[1]
    sync=store.split("private func syncPassages(",1)[1].split("private var pending",1)[0]
    require("-> Bool {" in change.splitlines()[0],"change remains synchronous")
    require(change.index(".write(to: manifest, options: .atomic)") <
        change.index("index = next") < change.index("syncPassages()"),"manifest/publication/cancel order")
    require(sync.index("guard next != passageSources else { return }") <
        sync.index("passageTask?.cancel()") < sync.index("passageSources = next") <
        sync.index("passageTask = Task.detached"),"membership/task ownership")
    require("actor CollectionPassages" in worker and
        "try index.replace(book: key, revision: source.revision, paragraphs: paragraphs)" in worker,
        "serial DB actor owner")
    replace=selected.split("func replace(",1)[1].split("func remove(",1)[0]
    require('try Task.checkCancellation()\n            try execute("COMMIT")' in replace,
        "last cancellation check and actual SQL commit still separate")
    patch=v[ADMISSION]
    require("+    private var passageGeneration = UUID()" in patch and
        "passageTask?.cancel()\n+        passageGeneration = UUID()\n+        passageSources = next" in patch,
        "dormant generation timing")
    require("+    func revalidatePassageMismatch(" in patch and
        "+    static func confirmObservedRow(" in patch and
        "SQLITE_OPEN_READONLY | SQLITE_OPEN_FULLMUTEX | SQLITE_OPEN_NOFOLLOW" in patch,
        "dormant remains read-only")
    print("SOURCE: synchronous manifest/publication owner separate from serial SQLite owner; final check and COMMIT separate")
    return api["extract"](selected)

def schedule(mode,sql):
    schemas,snapshot_sql,upsert,delete,count,rank,text,short,long=sql
    generation={"present":True,"uuid":1,"passage_cancelled":False,"operation_cancelled":False}
    state_lock=threading.Lock()
    gate=threading.Lock() # illustrative missing shared primitive, not production
    trace=[]
    result={}
    ready=threading.Event()
    allow_check=threading.Event()
    checked=threading.Event()
    allow_commit=threading.Event()
    finished=threading.Event()
    owner_attempted=threading.Event()
    owner_finished=threading.Event()
    errors=[]
    a="owned.fixtureA"; b="owned.fixtureB"; ra="import-1:a";rb="import-1:b"
    stale="木船 cafe\u0301"; fresh="木船 café"
    rowsA=(stale,"第二段")
    rowsB=("健康书独立原文","健康书第二段")

    def signal(event):
        require(event.wait(10),"timeout in "+mode)
    def event(label):
        with state_lock:
            trace.append((label,generation["present"],generation["uuid"],generation["passage_cancelled"],generation["operation_cancelled"]))
    def publish():
        with state_lock:
            generation["present"]=False
            trace.append(("publish",False,generation["uuid"],generation["passage_cancelled"],generation["operation_cancelled"]))
    def sync():
        with state_lock:
            generation.update(uuid=2,passage_cancelled=True)
            trace.append(("sync",False,2,True,generation["operation_cancelled"]))
    def owner():
        try:
            owner_attempted.set()
            with gate:
                publish()
                sync()
        except BaseException as e:errors.append(e)
        finally:owner_finished.set()
    def valid():
        # Even a stronger check of both cancellation owners and generation
        # cannot reject publication occurring just AFTER it. In the
        # publication-before-sync gap, the generation is still old.
        with state_lock:
            return generation["uuid"]==1 and not generation["passage_cancelled"] and not generation["operation_cancelled"]

    def worker():
        db=sqlite3.connect(":memory:",isolation_level=None)
        gated=mode.startswith("serialized-")
        acquired=False
        try:
            for statement in schemas:db.execute(statement)
            def write(book,revision,rows):
                db.execute(delete,(book,str(len(rows))))
                for i,line in enumerate(rows):db.execute(upsert,(book,revision,str(i),line))
                db.execute(count,(book,revision,str(len(rows))))
            def capture():
                return tuple(tuple(db.execute(q)) for q in [
                    "SELECT rowid,book,rev,pos,CAST(body AS BLOB) FROM passages ORDER BY book,pos",
                    "SELECT * FROM passage_counts ORDER BY book",
                    "SELECT id,block FROM terms_data ORDER BY id",
                    "SELECT segid,term,pgno FROM terms_idx ORDER BY segid,term",
                    "SELECT id,sz FROM terms_docsize ORDER BY id"])
            db.execute("BEGIN IMMEDIATE");write(a,ra,rowsA);write(b,rb,rowsB);db.execute("COMMIT")
            before=capture()
            healthyB=tuple(db.execute("SELECT rowid,rev,pos,CAST(body AS BLOB) FROM passages WHERE book=? ORDER BY pos",(b,)))
            db.execute("BEGIN IMMEDIATE");write(a,ra,(fresh,rowsA[1]))
            db.execute(rank)
            ready.set()
            signal(allow_check)
            if gated:
                gate.acquire()
                acquired=True
            accepted=valid()
            event("check-pass" if accepted else "check-reject")
            checked.set()
            signal(allow_commit)
            if accepted:
                db.execute("COMMIT")
                event("commit")
            else:
                db.execute("ROLLBACK")
                event("rollback")
                require(capture()==before,"actual rollback changed rows or FTS")
            if acquired:
                gate.release();acquired=False
            db.execute(rank)
            require(tuple(db.execute("SELECT rowid,rev,pos,CAST(body AS BLOB) FROM passages WHERE book=? ORDER BY pos",(b,)))==healthyB,"healthy B changed")
            require(db.execute(text,(a,ra,"0")).fetchone()==((fresh if accepted else stale),),"target SQL outcome")
            result["commit"]=accepted
        except BaseException as e:
            errors.append(e)
            if db.in_transaction:db.execute("ROLLBACK")
        finally:
            if acquired:gate.release()
            ready.set();checked.set();finished.set()
            db.close()
    w=threading.Thread(target=worker,daemon=True)
    w.start()
    owner_thread=None
    try:
        signal(ready)
        if mode=="cancel-before-check":
            publish();sync()
            allow_check.set();signal(checked);allow_commit.set()
        elif mode=="publication-gap":
            publish() # manifest/index already changed, sync not called yet
            allow_check.set();signal(checked);allow_commit.set();signal(finished)
            sync()
        elif mode=="after-final-check":
            allow_check.set();signal(checked)
            publish();sync();allow_commit.set()
        elif mode=="serialized-owner-first":
            owner();allow_check.set();signal(checked);allow_commit.set()
        elif mode=="serialized-worker-first":
            allow_check.set();signal(checked)
            owner_thread=threading.Thread(target=owner,daemon=True)
            owner_thread.start();signal(owner_attempted)
            allow_commit.set()
        else: raise RuntimeError("unknown mode")
        signal(finished)
    finally:
        allow_check.set();allow_commit.set()
        w.join(10)
        if owner_thread is not None:owner_thread.join(10)
    require(not w.is_alive() and (owner_thread is None or not owner_thread.is_alive()),"thread completion")
    require(not errors,"worker/owner error: "+repr(errors))
    labels=[x[0] for x in trace]
    if mode in ("cancel-before-check","serialized-owner-first"):
        require(not result["commit"] and labels.index("sync")<labels.index("check-reject"),"cancellation rollback")
    elif mode in ("publication-gap","after-final-check"):
        require(result["commit"],"expected actual stale commit")
        commit=next(x for x in trace if x[0]=="commit")
        require(commit[1] is False,"commit happened after publication")
        if mode=="publication-gap":
            require(labels.index("publish")<labels.index("check-pass")<labels.index("commit")<labels.index("sync") and commit[2:]==(1,False,False),"publication-gap interleaving")
        else:
            require(labels.index("check-pass")<labels.index("publish")<labels.index("sync")<labels.index("commit") and commit[2:]==(2,True,False),"after-check interleaving")
    else:
        require(result["commit"] and labels.index("commit")<labels.index("publish"),"worker-first linearization")
    print(mode+": "+" → ".join(labels)+"; actual SQLite "+("COMMIT" if result["commit"] else "ROLLBACK"))

def run(v):
    sql=source_contract(v)
    for mode in ["cancel-before-check","publication-gap","after-final-check","serialized-owner-first","serialized-worker-first"]:
        schedule(mode,sql)
    print("Five deterministic interleavings passed; two expose stale COMMIT. No Swift, App, filesystem, or native acceptance.")
if __name__=="__main__":
    repo=sys.argv[1]
    read=lambda ref,path:subprocess.check_output(["git","-C",repo,"show",ref+":"+path]).decode("utf-8")
    prior=read(BASE,PRIOR_CHECK)
    api={"__name__":"contract"}
    require(sha(prior)==PRIOR_SHA,"prior checker drift")
    exec(compile(prior,PRIOR_CHECK,"exec"),api)
    paths=list(api["PINS"])+[PRIOR_CHECK,ADMISSION]
    values={p:read(BASE,p) for p in paths}
    for p,s in values.items():require(read("HEAD",p)==s,"HEAD changed "+p)
    run(values)
