import hashlib, math, json, uuid, unittest, copy
STAGES = ("baseline","cancel-1","cancel-2","settled")
KIND=("selected","cancelled","cancelled")
COUNTS=(1,2,3,3)
KEYS={"session","ordinal","pid","kind","count","matched","completionAvailable","epoch","uptime"}
def need(ok,why):
    if not ok: raise ValueError(why)
def exact_uuid(s):
    try: return str(uuid.UUID(s)).upper()==s
    except (TypeError,ValueError,AttributeError): return False
def unique(pairs):
    result={}
    for k,v in pairs:
        need(k not in result,"duplicate event key")
        result[k]=v
    return result
def number(v):
    return type(v) in (int,float) and math.isfinite(v) and v>0
def line(flag,session,n,pid): return f"D09_NONEMPTY_DELEGATE_{flag} {session} {n} {pid}"
def expected_log(session,pid,n): return [line(flag,session,i,pid) for i in range(1,n+1) for flag in ("ENTER","WRITTEN")]
def verify_observations(rows, expected_session, expected_pid, terminal_log, state_verify):
    # expected_session and expected_pid must originate in separate actual host observation. This
    # parser has no process, app, log capture, file authority, runtime or cleanup capabilities.
    need(exact_uuid(expected_session),"expected session")
    need(type(expected_pid) is int and 0<expected_pid<2**31,"expected PID")
    need(type(rows) is list and len(rows)==4,"four checkpoint snapshots")
    prior_epoch=0
    prior_files={}
    prior_log=[]
    state=[]
    for stage,n,row in zip(STAGES,COUNTS,rows):
        need(type(row) is dict and set(row)=={"state","callback_files","callback_log"},"row schema")
        st=row["state"]
        need(type(st) is dict and st.get("stage")==stage and st.get("session")==expected_session,"state/session")
        need("callbacks" not in st,"callbacks must be derived, not user assertion")
        epoch=st.get("epoch")
        need(number(epoch) and epoch>prior_epoch,"request chronology")
        files=row["callback_files"]
        logs=row["callback_log"]
        need(type(files) is dict and set(files)=={f"{i:04d}.json" for i in range(1,n+1)},"exact callback inventory")
        need(type(logs) is list and logs==expected_log(expected_session,expected_pid,n),"ordered complete journal logs (enter/written)")
        need(logs[:len(prior_log)]==prior_log,"logs prefix drift")
        need(all(files.get(k)==v for k,v in prior_files.items()),"raw callback prefix drift")
        last_time=last_up=0
        derived=[]
        for i in range(1,n+1):
            raw=files[f"{i:04d}.json"]
            need(type(raw) is bytes and 0<len(raw)<=1024,"event bytes")
            ev=json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
            need(type(ev) is dict and set(ev)==KEYS,"event schema")
            need(ev["session"]==expected_session and type(ev["pid"]) is int and ev["pid"]==expected_pid,
                 "event session/PID")
            need(type(ev["ordinal"]) is int and ev["ordinal"]==i and ev["kind"]==KIND[i-1],
                 "ordinal and kind")
            need(type(ev["count"]) is int and ev["count"]==(1 if i==1 else 0) and
                 ev["matched"] is (i==1) and ev["completionAvailable"] is True,
                 "exact callback selection/cancel")
            e,u=ev["epoch"],ev["uptime"]
            need(number(e) and number(u) and last_time<e<=epoch and u>last_up,
                 "callback chronology")
            if i>len(prior_files): need(e>prior_epoch,"new callback before prior checkpoint")
            last_time=e;last_up=u
            derived.append(ev["kind"])
        state.append(dict(st,callbacks=derived))
        prior_files=files.copy()
        prior_log=logs[:]
        prior_epoch=epoch
    need(type(terminal_log) is list and terminal_log==prior_log,"terminal capture incomplete or extra callback")
    result=state_verify(state)
    need(result=={"stateContract":True,"hostIdentityProven":False,"nativeAccepted":False},"scope")
    return {"callbackContract":True,"stateContract":True,"hostIdentityProven":False,"nativeAccepted":False}
def fixture():
    session=str(uuid.uuid4()).upper();pid=110
    base=fixtures()
    all_events={}
    for i,kind in enumerate(KIND,1):
        all_events[f"{i:04d}.json"]=json.dumps(dict(session=session,ordinal=i,pid=pid,kind=kind,count=1 if i==1 else 0,matched=i==1,completionAvailable=True,epoch=2*i-1,uptime=i)).encode()
    rows=[]
    for i,n in enumerate(COUNTS):
        st=base[i].copy();del st["callbacks"];st.update(session=session,epoch=2*i+2)
        rows.append(dict(state=st,callback_files={k:v for k,v in list(all_events.items())[:n]},callback_log=expected_log(session,pid,n)))
    return rows,session,pid,expected_log(session,pid,3)
class CallbackTests(unittest.TestCase):
    def bad(self,fn):
        rows,session,pid,terminal=fixture();fn(rows,session,pid,terminal)
        with self.assertRaises((ValueError,KeyError,TypeError)):verify_observations(rows,session,pid,terminal,verify)
    def test_positive(self):
        rows,session,pid,t=fixture()
        self.assertEqual(verify_observations(rows,session,pid,t,verify),{"callbackContract":True,"stateContract":True,"hostIdentityProven":False,"nativeAccepted":False})
    def test_asserted_callback(self):self.bad(lambda r,s,p,t:r[0]["state"].update(callbacks=["selected"]))
    def test_duplicate_extra_file(self):self.bad(lambda r,s,p,t:r[3]["callback_files"].update({"0004.json":b"{}"}))
    def test_extra_enter_only(self):self.bad(lambda r,s,p,t:t.append(line("ENTER",s,4,p)))
    def test_failed_write(self):self.bad(lambda r,s,p,t:r[2]["callback_log"].append(line("WRITE_FAILED",s,3,p)))
    def test_missing_enter(self):self.bad(lambda r,s,p,t:r[1]["callback_log"].pop(0))
    def test_prefix_mutated(self):self.bad(lambda r,s,p,t:r[2]["callback_files"].update({"0001.json":r[2]["callback_files"]["0001.json"]+b" "}))
    def mutate_event(self,rows,index,**kw):
        key=f"{index+1:04d}.json"
        for row in rows:
            if key in row["callback_files"]:
                ev=json.loads(row["callback_files"][key]);ev.update(kw)
                row["callback_files"][key]=json.dumps(ev).encode()
    def test_stale_session(self):self.bad(lambda r,s,p,t:self.mutate_event(r,0,session=str(uuid.uuid4()).upper()))
    def test_wrong_pid(self):self.bad(lambda r,s,p,t:self.mutate_event(r,1,pid=p+1))
    def test_bool_ordinal(self):self.bad(lambda r,s,p,t:self.mutate_event(r,0,ordinal=True))
    def test_duplicate_consumed(self):self.bad(lambda r,s,p,t:self.mutate_event(r,2,completionAvailable=False))
    def test_wrong_match(self):self.bad(lambda r,s,p,t:self.mutate_event(r,0,matched=False))
    def test_future_event(self):self.bad(lambda r,s,p,t:self.mutate_event(r,1,epoch=8))
    def test_stale_event(self):self.bad(lambda r,s,p,t:self.mutate_event(r,1,epoch=1.5))
    def test_uptime_regression(self):self.bad(lambda r,s,p,t:self.mutate_event(r,1,uptime=.5))
    def test_duplicate_key(self):
        self.bad(lambda r,s,p,t:r[0]["callback_files"].update({"0001.json":r[0]["callback_files"]["0001.json"].replace(b'"pid": 110',b'"pid": 110, "pid": 110')}))
    def test_state_regression(self): self.bad(lambda r,s,p,t:r[3]["state"]["pending"].append(".hidden"))
