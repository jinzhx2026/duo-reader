#!/usr/bin/env python3
"""Actual disposable SQLite SQL contract; no Swift/Files/native."""
import hashlib,json,re,sqlite3,subprocess,sys

BASE="0ce7a152aefb7c9ebbeb4419d5a830e1bfd5d7be"
WORKER="DuoReader/CollectionPassages.swift"
INDEX="DuoReader/PassageIndex.swift"
STORE="DuoReader/CollectionStore.swift"
UI="DuoReader/PassageSearchView.swift"
PRIOR="ci/f02-f03-minimal-integration-draft/minimal-integration.patch"
POSITION="ci/f03-position-domain-draft/position-domain.patch"
GUARD="ci/f03-original-utf8-identity-draft/selected.patch"
PINS={
 WORKER:"766d0d15a708c68fa046060d8f059cabae3c05aae7839dbe0f306158c6c6b8b9",
 INDEX:"5db1ed90890aca47a31d685c53af933d2388a45a4fd6483c955602ac3ca3c653",
 STORE:"3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d",
 UI:"1534f4ad8ca04081b9b68220f35908898a5b9aa2a86a4876189e737a977e6e2c",
 PRIOR:"cee0d895891a5b1d4920d89cd01fbc69595c36ffd08981bf0ae0a6aa62594f45",
 POSITION:"94db9af651fde9fed9b0543d81259a1d2def05101c75ddc445f837889fc4d2fc",
 GUARD:"a0b6ea082623677fd0728c2889da32d7e774aff8ff55abc94010ab95431f1796",
}
def require(ok,why):
    if not ok: raise RuntimeError(why)
def sha(v): return hashlib.sha256(v.encode("utf-8")).hexdigest()
def apply(source,patch,reverse=False):
    chunks=re.split(r"(?m)^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n",patch)
    require(len(chunks)>1 and len(chunks)%5==1,"hunks")
    lines=source.splitlines(keepends=True); out=[]; pos=0
    for t in range(1,len(chunks),5):
        start=int(chunks[t+(2 if reverse else 0)])-1
        oldcount=int(chunks[t+(3 if reverse else 1)] or 1)
        newcount=int(chunks[t+(1 if reverse else 3)] or 1)
        require(start>=pos and start<=len(lines),"hunk position")
        out+=lines[pos:start];pos=start; seen=made=0
        for line in chunks[t+4].splitlines(keepends=True):
            ch=line[0]; require(ch in " +-","hunk record")
            if reverse: ch={"+":"-","-":"+"," ":" "}[ch]
            if ch in " -":
                require(pos<len(lines) and lines[pos]==line[1:],"hunk source")
                pos+=1;seen+=1
            if ch in " +":out.append(line[1:]);made+=1
        require((seen,made)==(oldcount,newcount),"hunk lengths")
    return "".join(out+lines[pos:])
def assemble(v):
    for k,h in PINS.items(): require(sha(v[k])==h,k+" drift")
    prior_worker,prior_index=v[PRIOR].split("diff --git a/"+INDEX)
    w=apply(v[WORKER],prior_worker)
    i=apply(v[INDEX],prior_index)
    require(sha(w)=="b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174","selected worker")
    require(sha(i)=="1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a","selected index")
    w2=apply(w,v[GUARD]); i2=apply(i,v[POSITION])
    require(sha(w2)=="2ddb1ae7c70d9cd6ce10282406ddc6efd129ad496b2e087d976db9ca89ee7850","guard postimage")
    require(sha(i2)=="57923ed840627bfe2f325f886bb5cc0bb7caa28148fc6e3637f61448c03579b2","position postimage")
    require(apply(w2,v[GUARD],True)==w and apply(i2,v[POSITION],True)==i,"distinct reverse")
    require(apply(w,prior_worker,True)==v[WORKER] and apply(i,prior_index,True)==v[INDEX],"prior reverse")
    require("if force { try index.repairTermsOnRetry() }" in w2 and
      "if indexed, let current { return current.rows }" in w2 and
      w2.index("let bytes = try checkedSnapshot(source, stamp: stamp)") <
      w2.index("if indexed, let current { return current.rows }") <
      w2.index("let paragraphs = try ImportedBook.openSnapshot(bytes, named: source.file).paragraphs"),
      "current retry reuse")
    require("try verifyTerms()\n            return // Healthy cache: never rebuild." in i2,"rank1 healthy return")
    require("passageSources = nil\n        syncPassages(force: true)" in v[STORE],"explicit retry route")
    require("query.trimmingCharacters(in: .whitespacesAndNewlines)" in v[UI] and
            "body.range(of: phrase, options: .literal)" in i2,"query/literal policy")
    print("SOURCE COMPOSITION: selected + integer positions + exact guard apply/reverse; both current read/retry gates unchanged")
    return i2

def extract(i):
    schemas=re.findall(r'try execute\("(CREATE [^"\n]+)"\)',i)
    require(len(schemas)==6,"six initializer schema statements")
    def exact(pattern):
        values=re.findall(pattern,i,re.S)
        require(len(values)==1,"SQL extraction: "+pattern)
        return values[0]
    snapshots=exact(r'try statement\("""\s*(SELECT p\.book,MIN\(p\.rev\).*?\n\s*WHERE NOT EXISTS\(SELECT 1 FROM passages p WHERE p\.book=c\.book\))\s*"""\)')
    upsert=exact(r'try statement\("""\s*(INSERT INTO passages\(book,rev,pos,body\).*?WHERE rev<>excluded\.rev OR body<>excluded\.body)\s*"""\)')
    delete=exact(r'try execute\("(DELETE FROM passages WHERE book=\? AND pos>=\?)"')
    count=exact(r'try execute\("(INSERT INTO passage_counts\(book,rev,rows\)[^"\n]+)"')
    rank=exact(r'try statement\("(INSERT INTO terms\(terms,rank\) VALUES\(\x27integrity-check\x27,1\))"')
    text=exact(r'try statement\("(SELECT body FROM passages WHERE book=\? AND rev=\? AND pos=\?)"')
    short=exact(r'sql \+= "( WHERE instr\(CAST\(body AS BLOB\), CAST\(\? AS BLOB\)\) > 0)"')
    long=exact(r'sql \+= "( WHERE rowid IN \(SELECT rowid FROM terms WHERE terms MATCH \?\))"')
    return schemas,snapshots,upsert,delete,count,rank,text,short,long

def checks(index):
    schemas,snapshot_sql,upsert,delete,count,rank,text,short,long=extract(index)
    db=sqlite3.connect(":memory:",isolation_level=None)
    try:
        for sql in schemas: db.execute(sql)
        sourceA=("木船绕过浅滩 café港", "第二段保留", "第三段保留")
        sourceB=("健康书木船 cafe\u0301港", "独立第二段")
        identity=lambda rows: hashlib.sha256("\n".join(rows).encode("utf-8")).hexdigest()
        a,b=("owned."+identity(sourceA),"owned."+identity(sourceB))
        ra,rb=("import-1:"+identity(sourceA),"import-1:"+identity(sourceB))
        edited="木船绕过浅滩 cafe\u0301港"
        changed=(edited,sourceA[1],sourceA[2])
        def result(book,rev,pos=0): return db.execute(text,(book,rev,str(pos))).fetchone()
        def state():
            return tuple(tuple(db.execute(sql).fetchall()) for sql in [
              "SELECT rowid,book,rev,pos,CAST(body AS BLOB) FROM passages ORDER BY book,pos",
              "SELECT book,rev,rows FROM passage_counts ORDER BY book",
              "SELECT id,block FROM terms_data ORDER BY id",
              "SELECT segid,term,pgno FROM terms_idx ORDER BY segid,term",
              "SELECT id,sz FROM terms_docsize ORDER BY id"])
        def complete(book,rev,n):
            rows=[r for r in db.execute(snapshot_sql) if r[0]==book]
            return rows==[(book,rev,rev,n,0,n-1,rev,n,n)]
        def query(phrase):
            sql="SELECT book,rev,pos,body FROM passages"+(short if len(phrase)<3 else long)+" ORDER BY book,pos"
            param=phrase if len(phrase)<3 else '"'+phrase.replace('"','""')+'"'
            rows=db.execute(sql,(param,)).fetchall()
            # SQL candidates are actual; final exact literal containment here
            # is Python only, not NSString. Fixture ranges are not re-modelled.
            return [r[:3] for r in rows if phrase in r[3]]
        def write_snapshot(book,rev,rows,stop=None):
            db.execute(delete,(book,str(len(rows))))
            changes=[]
            for n,line in enumerate(rows):
                db.execute(upsert,(book,rev,str(n),line))
                changes.append(db.execute("SELECT changes()").fetchone()[0])
                if stop=="first" and n==0: raise RuntimeError("injected before witness")
            db.execute(count,(book,rev,str(len(rows))))
            if stop=="commit": raise RuntimeError("injected before commit")
            return changes
        def replace(book,rev,rows):
            db.execute("BEGIN IMMEDIATE")
            try:
                changes=write_snapshot(book,rev,rows)
                db.execute("COMMIT");return changes
            except BaseException:
                db.execute("ROLLBACK");raise
        replace(a,ra,sourceA);replace(b,rb,sourceB)
        require(complete(a,ra,3) and complete(b,rb,2),"healthy counts")
        db.execute(rank)
        require(query("café港")==[(a,ra,0)] and query("cafe\u0301港")==[(b,rb,0)],"long canonical spelling distinction")
        require(query("\u00e9")==[(a,ra,0)] and query("e\u0301")==[(b,rb,0)],"short exact byte prefilter")
        require(set(query("木船"))=={(a,ra,0),(b,rb,0)},"shared short literal")
        healthy=state()
        db.execute(rank);require(state()==healthy,"healthy rank1 does not change any captured data")
        print("ACTUAL SQL: composed/decomposed long + short literal candidate controls pass; healthy rank1 unchanged")
        replace(a,ra,changed)
        poisoned=state()
        require(complete(a,ra,3) and complete(b,rb,2),"same-count poison metadata")
        require(result(a,ra)==(edited,),"altered cache")
        # Existing retry: rank1 passes, selected snapshots complete, source
        # generation digest remains true, so the source-pinned code returns
        # current.rows before calling replace. This is source control-flow
        # inference, not actual execution of Swift reconcile.
        db.execute(rank)
        require(state()==poisoned and complete(a,ra,3),"retry checks leave poisoned row")
        require(identity(sourceA)==a.removeprefix("owned.") and sourceA[0].encode()!=result(a,ra)[0].encode(),"same original digest; cached mismatch")
        print("ACTUAL SQL + SOURCE CONTROL FLOW: retry eligibility checks all pass, altered text remains; no Swift retry executed")
        # Proposed future explicit action contract, not an app code path.
        # Validating generation before entering, and the exact currently
        # observed cache row/revision/position + complete witness *inside*
        # BEGIN IMMEDIATE prevents a stale repair from overwriting new data.
        def targeted(book,rev,rows,expected_text,expected_pos=0,stop=None):
            if book!="owned."+identity(rows) or rev!="import-1:"+identity(rows): return False
            db.execute("BEGIN IMMEDIATE")
            try:
                if (not complete(book,rev,len(rows)) or not 0<=expected_pos<len(rows) or
                    result(book,rev,expected_pos)!=(expected_text,) or
                    rows[expected_pos].encode()==expected_text.encode()):
                    db.execute("ROLLBACK");return False
                changes=write_snapshot(book,rev,rows,stop)
                db.execute(rank)
                db.execute("COMMIT")
                return changes
            except RuntimeError:
                db.execute("ROLLBACK");return False
        require(targeted(a,ra,("wrong generation",),edited) is False and state()==poisoned,"reject wrong source generation")
        require(targeted(a,ra,sourceA,sourceA[0]) is False and state()==poisoned,"reject stale cached witness")
        require(targeted(a,ra,sourceA,edited,expected_pos=1) is False and state()==poisoned,"reject wrong position")
        require(targeted(a,ra,sourceA,edited,stop="first") is False and state()==poisoned,"rollback after first actual upsert")
        require(targeted(a,ra,sourceA,edited,stop="commit") is False and state()==poisoned,"rollback after complete writes before commit")
        db.execute(rank)
        require(state()==poisoned,"rolled-back FTS data stays intact")
        print("ACTUAL SQL: wrong generation, stale cache, wrong position and two failure-point rollbacks preserve captured rows/counts/FTS shadow data")
        # Simulate an external/newer revision under the same book's cache.
        replace(a,ra+"-new",changed);newer=state()
        require(targeted(a,ra,sourceA,edited) is False and state()==newer,"reject stale revision under transaction")
        replace(a,ra,changed)
        b_before=tuple(db.execute("SELECT rowid,rev,pos,CAST(body AS BLOB) FROM passages WHERE book=? ORDER BY pos",(b,)))
        b_count=tuple(db.execute("SELECT * FROM passage_counts WHERE book=?",(b,)))
        require(targeted(a,ra,sourceA,edited)==[1,0,0],"repair exactly one changed row in target snapshot")
        require(tuple(db.execute("SELECT rowid,rev,pos,CAST(body AS BLOB) FROM passages WHERE book=? ORDER BY pos",(b,)))==b_before and tuple(db.execute("SELECT * FROM passage_counts WHERE book=?",(b,)))==b_count,"healthy B unchanged")
        require(result(a,ra)==(sourceA[0],) and complete(a,ra,3) and complete(b,rb,2),"repaired target matches source")
        require(query("café港")==[(a,ra,0)] and query("cafe\u0301港")==[(b,rb,0)],"restored query distinctions")
        db.execute(rank)
        fixed=state()
        require(targeted(a,ra,sourceA,edited) is False and state()==fixed,"stale retry cannot rewrite already repaired row")
        print("ACTUAL SQL: stale revision rejected; explicit targeted repair changes one row, preserves healthy B/counts, rank1 and two literal queries pass; repeat stale action no write")
        print("NO SWIFT / APP / FILES / REAL USER DB")
    finally: db.close()

def run(values):
    checks(assemble(values))

if __name__=="__main__":
    repo=sys.argv[1]
    read=lambda ref,k:subprocess.check_output(["git","-C",repo,"show",ref+":"+k]).decode("utf-8")
    v={k:read(BASE,k) for k in PINS}
    for k in PINS: require(read("HEAD",k)==v[k],"HEAD drift: "+k)
    run(v)
