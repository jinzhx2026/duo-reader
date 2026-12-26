"""Bounded warm local SQLite measurements with exact public baseline synthetic fixture."""
import hashlib,json,os,platform,re,sqlite3,statistics,subprocess,sys,tempfile,time
from pathlib import Path
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
source=subprocess.check_output(["git","-C",sys.argv[1],"show",BASE+":DuoReader/PassageIndex.swift"],text=True)
schema=re.findall(r'try execute\("([^"\n]+)"\)',source.split("    deinit")[0]);assert len(schema)==6
SNAPSHOT="SELECT book,MIN(rev),MAX(rev),COUNT(*),MIN(pos),MAX(pos) FROM passages GROUP BY book"
FIND="SELECT book,rev,pos,body FROM passages WHERE rowid IN (SELECT rowid FROM terms WHERE terms MATCH ?) ORDER BY book,pos"
REVISIONS="SELECT book,rev FROM passages GROUP BY book,rev"
CHECK="INSERT INTO terms(terms,rank) VALUES('integrity-check',1)"
MISS='"OrbitLanternAcrossTheReefAbsent"'
HIT='"OrbitLanternAcrossTheReef"'
N=7
deadline=time.monotonic()+150
def now():return time.perf_counter_ns()
def timed(fn):
    assert time.monotonic()<deadline
    t=now();value=fn();return (now()-t)/1e6,value
def summary(values):
    return {"n":len(values),"median_ms":round(statistics.median(values),3),"min_ms":round(min(values),3),"max_ms":round(max(values),3),"samples_ms":[round(x,3) for x in values]}
def open_db(path):
    c=sqlite3.connect(path,isolation_level=None,timeout=3)
    for sql in schema:c.execute(sql)
    return c
def checked(c,sql,args=()):
    c.set_progress_handler(lambda:int(time.monotonic()>=deadline),1000)
    try:return c.execute(sql,args).fetchall()
    finally:c.set_progress_handler(None,0)

with tempfile.TemporaryDirectory(prefix="synthetic-f03-benchmark-") as t:
    root=Path(t);db=root/"index.sqlite";files={}
    c=open_db(db)
    seed_start=now()
    for n in range(169):
        paragraphs=[]
        for i in range(128):
            target="雾灯 OrbitLanternAcrossTheReef" if (n,i)==(168,117) else "波光"
            paragraphs.append(f"航行手记第{n}册第{i}段。{target}。渡船绕过岛屿，海鸟在码头边低飞。The tide turns near the northern pier.")
        raw="\n".join(paragraphs).encode()
        digest=hashlib.sha256(raw).hexdigest();file=root/(digest+".txt");file.write_bytes(raw);files[digest]=file
        c.execute("BEGIN IMMEDIATE")
        c.executemany("INSERT INTO passages(book,rev,pos,body) VALUES(?,?,?,?)",
                      (("owned."+digest,"import-1:"+digest,i,body) for i,body in enumerate(paragraphs)))
        c.execute("COMMIT")
    seed_ms=(now()-seed_start)/1e6
    source_bytes=sum(f.stat().st_size for f in files.values())
    assert source_bytes==2757715,(source_bytes,"historical exact fixture")
    assert c.execute("SELECT COUNT(*) FROM passages").fetchone()[0]==21632
    assert len(checked(c,FIND,(HIT,)))==1
    assert len(checked(c,FIND,(MISS,)))==0
    checked(c,CHECK);c.close()
    metrics={name:[] for name in ("miss_find","snapshot_aggregate","rank1","rare_hit_find","open_snapshot_miss_baseline",
                                "open_snapshot_miss_plus_rank1","healthy_force_retry_baseline","healthy_force_retry_plus_rank1")}
    def single(sql,args=()):
        c=open_db(db)
        try:return timed(lambda:checked(c,sql,args))[0]
        finally:c.close()
    def chain(validate):
        def run():
            c=open_db(db)
            try:
                assert len(checked(c,SNAPSHOT))==169
                assert checked(c,FIND,(MISS,))==[]
                if validate:checked(c,CHECK)
            finally:c.close()
        return timed(run)[0]
    def retry(validate):
        # Reproduce bounded healthy-cache SQLite lifecycle and synthetic
        # source stat+read+SHA256, no real parser. No rebuild is issued.
        def run():
            c=open_db(db)
            try:
                if validate:checked(c,CHECK)
                snapshots=checked(c,SNAPSHOT);assert len(snapshots)==169
                for key,rev,maxrev,rows,lo,hi in snapshots:
                    digest=key.removeprefix("owned.");f=files[digest]
                    a=f.stat();raw=f.read_bytes();b=f.stat()
                    assert hashlib.sha256(raw).hexdigest()==digest and (a.st_ino,a.st_size,a.st_ctime_ns)==(b.st_ino,b.st_size,b.st_ctime_ns)
                    assert rev==maxrev=="import-1:"+digest and rows==128 and lo==0 and hi==127
            finally:c.close()
        return timed(run)[0]
    # Warm run + alternating order; no cold cache claims.
    chain(False);chain(True);retry(False);retry(True)
    for i in range(N):
        for key,sql,args in (("miss_find",FIND,(MISS,)),("snapshot_aggregate",SNAPSHOT,()),
                             ("rank1",CHECK,()),("rare_hit_find",FIND,(HIT,))):
            metrics[key].append(single(sql,args))
        for validate in ((False,True) if i%2==0 else (True,False)):
            metrics["open_snapshot_miss_"+("plus_rank1" if validate else "baseline")].append(chain(validate))
            metrics["healthy_force_retry_"+("plus_rank1" if validate else "baseline")].append(retry(validate))
    c=open_db(db);assert c.execute("SELECT count(*) FROM passages").fetchone()==(21632,);assert len(checked(c,FIND,(HIT,)))==1
    checked(c,CHECK);c.close()
    print(json.dumps({"fixture":{"books":169,"rows":21632,"source_bytes":source_bytes,"db_bytes":db.stat().st_size,"seed_ms":round(seed_ms,3)},
          "environment":{"system":platform.system(),"machine":platform.machine(),"sqlite":sqlite3.sqlite_version,"cpu_count":os.cpu_count(),"python":platform.python_version(),"storage":"temporary local file; warm OS cache; no live data"},
          "metrics":{name:summary(values) for name,values in metrics.items()}},sort_keys=True,indent=2))
