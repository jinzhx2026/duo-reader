"""Dormant TXT alias state contract; supplied data only, no native/host authority."""
import hashlib,json,math,plistlib,uuid,unittest,copy
PAYLOAD="落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".encode()
PARAS=tuple(PAYLOAD.decode().splitlines())
DIGEST=hashlib.sha256(PAYLOAD).hexdigest()
FILE=DIGEST+".txt"
KEY="owned."+DIGEST
FIRST="OrbitHarbor.txt"
ALIAS="OrbitHarborAlias.txt"
RETAINED="OrbitHarbor Retained"
STAGES=("first-import","baseline","duplicate","settled")
BUNDLE_APP="com.jin.duoreader"
BUNDLE_ORIGINAL="com.jin.duoalias.original"
BUNDLE_ALIAS="com.jin.duoalias.alias"
EXPECTED=((BUNDLE_ORIGINAL,"export",FIRST,DIGEST),(BUNDLE_ORIGINAL,"check",FIRST,DIGEST),
          (BUNDLE_ALIAS,"export",ALIAS,DIGEST),(BUNDLE_ALIAS,"check",ALIAS,DIGEST),
          (BUNDLE_APP,"select",FIRST,None),(BUNDLE_APP,"select",ALIAS,None))
def need(ok,msg):
    if not ok:raise ValueError(msg)
class UniqueDict(dict):
    def __setitem__(self,key,value):
        need(key not in self,"duplicate plist key")
        super().__setitem__(key,value)
def unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,"duplicate JSON key")
        out[k]=v
    return out
def obj(raw,limit):
    need(type(raw) is bytes and 0<len(raw)<=limit,"bounded raw JSON")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
def moment(x):
    need(type(x) in (float,int) and math.isfinite(x) and x>0,"time")
    return x
def exact_uuid(x):
    try:return type(x) is str and str(uuid.UUID(x)).upper()==x
    except (ValueError,TypeError,AttributeError):return False
def snapshot(raw,stage):
    need(type(raw) is dict and set(raw)=={"manifest","prefs","originals","pending"},"snapshot schema")
    cat=obj(raw["manifest"],2<<20)
    need(type(cat) is dict and set(cat) in ({"groups","volumes","automatic"},{"groups","volumes","automatic","removed"}),"catalog schema")
    need(type(cat["groups"]) is list and type(cat["automatic"]) is bool,"groups/automatic")
    groups=cat["groups"]
    need(all(type(g) is dict and set(g)=={"id","name","words"} and type(g["id"]) is str and type(g["name"]) is str and type(g["words"]) is list and all(type(w) is str for w in g["words"]) for g in groups),"group rows")
    need(len({g["id"] for g in groups})==len(groups) and any(g["id"]=="literature" and g["name"]=="文学" for g in groups),"unique actual manual target")
    need(cat.get("removed") in (None,[]),"no history")
    live=cat["volumes"]
    need(type(live) is list and len(live)==1 and type(live[0]) is dict,"exact one live row")
    row=live[0]
    need(set(row) in ({"id","title","author","file","hints","group","manual"},{"id","title","author","file","hints","group","manual","source"}),"owned row schema")
    title="OrbitHarbor" if stage=="first-import" else RETAINED
    need((row["id"],row["title"],row["file"],row.get("source"))==(DIGEST,title,FILE,None),"actual local row")
    need(row["author"]=="作者未标注" and type(row["hints"]) is str and row["hints"].startswith(title+" " ) or
         row["author"]=="作者未标注" and type(row["hints"]) is str and row["hints"].startswith(title+"\n"),"metadata hints")
    need(row["group"] in {g["id"] for g in groups},"group membership")
    if stage=="first-import":
        need(row["manual"] is False,"initial automatic placement")
    else:
        need(row["manual"] is True and row["group"]=="literature","explicit retained manual group")
    orig=raw["originals"]
    need(type(orig) is dict and set(orig)=={FILE},"exact one archived original")
    entry=orig[FILE]
    need(type(entry) is dict and set(entry)=={"bytes","stamp"} and type(entry["bytes"]) is bytes and entry["bytes"]==PAYLOAD,"original same bytes")
    stamp=entry["stamp"]
    need(type(stamp) is tuple and len(stamp)==6 and all(type(i) is int and i>=0 for i in stamp) and stamp[1]>0 and stamp[2]==1 and stamp[3]==len(PAYLOAD),"dev,inode,nlink,size,mtime_ns,ctime_ns")
    need(type(raw["pending"]) is list and raw["pending"]==[],"no visible/hidden Incoming/Inbox")
    prefs_raw=raw["prefs"]
    need(type(prefs_raw) is bytes and len(prefs_raw)<=4<<20,"bounded actual preferences bytes")
    prefs=plistlib.loads(prefs_raw,dict_type=UniqueDict) if prefs_raw else {}
    need(isinstance(prefs,dict),"preferences map")
    owned={k:v for k,v in prefs.items() if k.startswith("owned.")}
    if stage=="first-import":
        need(owned=={},"pre-existing owned state")
    else:
        need(set(owned)=={KEY,KEY+".paragraph"},"exact reading state identities")
        rec=obj(owned[KEY],4<<20)
        need(type(owned[KEY+".paragraph"]) is int and owned[KEY+".paragraph"]==1 and type(rec.get("page")) is int and rec["page"]==1 and type(rec.get("paragraphCount")) is int and rec["paragraphCount"]==2,"actual semantic anchor")
        visited=rec.get("visited")
        need(type(visited) is list and len(visited)==1 and type(visited[0]) is int and visited[0]==1
             and rec.get("annotations") in (None,{}) and rec.get("bookmarks") in (None,[])
             and rec.get("savedPassages") in (None,[]),"genuine visited source and no seeded note/mark")
        extracts=rec.get("extracts")
        need(type(extracts) is list and 1<=len(extracts)<=2,"dwell extracts")
        seen=set()
        for e in extracts:
            need(type(e) is dict,"dwell entry")
            i=e.get("index")
            need(type(i) is int and i in (0,1) and i not in seen and e.get("text")==PARAS[i] and e.get("capturedRevision")=="import-1:"+DIGEST and e.get("dwellRevision")=="import-1:"+DIGEST,"exact revision-bound dwell")
            seen.add(i)
        need(1 in seen,"nonzero dwell")
    return cat,row,owned
def events(rows,session,prev,limit,expected):
    need(type(rows) is list and len(rows)==len(expected),"exact observed callback count")
    for row,exp in zip(rows,expected):
        need(type(row) is dict and set(row)=={"session","bundle","event","file","digest","epoch"},"callback schema")
        need(row["session"]==session and (row["bundle"],row["event"],row["file"],row["digest"])==exp,"actual separate callback identity")
        t=moment(row["epoch"])
        need(prev<t<=limit,"callback order/time")
        prev=t
def verify(seq,donors,expected_session,*,since):
    # External session and callback facts MUST be independently observed on the
    # owned native host. No process, log, device or callback collector here.
    need(type(donors) is dict and set(donors)=={FIRST,ALIAS} and all(type(v) is bytes and v==PAYLOAD for v in donors.values()),"two distinct donor Files names, exact bytes")
    need(exact_uuid(expected_session),"externally bound session")
    need(type(seq) is list and len(seq)==4,"four native snapshots required")
    prior=moment(since);seen=set();prior_callbacks=[]
    first=baseline=None
    for stage,row in zip(STAGES,seq):
        need(type(row) is dict and set(row)=={"request","ack","snapshot","callbacks"},"checkpoint schema")
        req=obj(row["request"],1024)
        need(type(req) is dict and set(req)=={"stage","session","nonce","epoch","result"} and req["stage"]==stage and req["session"]==expected_session,"request/session")
        need(req["result"]==("《"+RETAINED+"》已在馆中" if stage=="duplicate" else ""),"exact product duplicate indication")
        nonce=req["nonce"]
        need(exact_uuid(nonce) and nonce not in seen and row["ack"]==nonce.encode(),"unique actual ACK")
        seen.add(nonce)
        t=moment(req["epoch"]);need(t>prior,"request chronology")
        callbacks=row["callbacks"]
        k=5 if stage in ("first-import","baseline") else 6
        events(callbacks,expected_session,since,t,EXPECTED[:k])
        need(callbacks[:len(prior_callbacks)]==prior_callbacks,"callback prefix drift")
        if stage=="duplicate":
            need(moment(callbacks[-1]["epoch"])>prior,"alias callback before baseline")
        raw=row["snapshot"];cat,book,owned=snapshot(raw,stage)
        if stage=="first-import":first=(cat,book,raw)
        elif stage=="baseline":
            fc,fb,fr=first
            need(cat["groups"]==fc["groups"] and cat["automatic"] is fc["automatic"] and cat.get("removed")==fc.get("removed"),"unchanged catalog structure")
            need({k:v for k,v in book.items() if k not in ("title","hints","group","manual")}=={k:v for k,v in fb.items() if k not in ("title","hints","group","manual")},"unchanged imported identity")
            need(book["hints"]==RETAINED+fb["hints"][len("OrbitHarbor"):],"real rename of display metadata")
            need(raw["originals"]==fr["originals"],"initial original preserved during baseline")
            baseline=(raw,owned)
        else:
            br,bo=baseline
            need(raw["manifest"]==br["manifest"] and raw["originals"]==br["originals"] and owned==bo,"duplicate changed original/metadata/group/reading")
        prior=t;prior_callbacks=callbacks
    return {"duplicateStateContract":True,"hostIdentityProven":False,"nativeAccepted":False}
def fixture():
    sess=str(uuid.uuid4()).upper()
    donors={FIRST:PAYLOAD,ALIAS:PAYLOAD}
    cb=[dict(session=sess,bundle=b,event=e,file=f,digest=d,epoch=(i+1 if i<5 else 15)) for i,(b,e,f,d) in enumerate(EXPECTED)]
    rows=[]
    groups=[dict(id="literature",name="文学",words=["文学"]),dict(id="inbox",name="待整理",words=[])]
    rec=json.dumps(dict(page=1,paragraphCount=2,visited=[1],extracts=[dict(index=1,text=PARAS[1],capturedRevision="import-1:"+DIGEST,dwellRevision="import-1:"+DIGEST)])).encode()
    for i,stage in enumerate(STAGES):
        title="OrbitHarbor" if i==0 else RETAINED
        book=dict(id=DIGEST,title=title,author="作者未标注",file=FILE,hints=title+"\n"+PARAS[0],group="inbox" if i==0 else "literature",manual=i!=0)
        cat=json.dumps(dict(groups=groups,volumes=[book],automatic=True)).encode()
        prefs=plistlib.dumps({} if i==0 else {KEY:rec,KEY+".paragraph":1})
        n=str(uuid.uuid4()).upper()
        t=(i+1)*6
        raw=dict(manifest=cat,prefs=prefs,originals={FILE:dict(bytes=PAYLOAD,stamp=(10,20,1,len(PAYLOAD),30,40))},pending=[])
        rows.append(dict(request=json.dumps(dict(stage=stage,session=sess,nonce=n,epoch=t,result="《"+RETAINED+"》已在馆中" if stage=="duplicate" else "")).encode(),ack=n.encode(),snapshot=raw,callbacks=copy.deepcopy(cb[:5 if i<2 else 6])))
    return rows,donors,sess
class Tests(unittest.TestCase):
    def bad(self,fn):
        rows,donors,sess=fixture();fn(rows,donors,sess)
        with self.assertRaises((ValueError,KeyError,TypeError)):verify(rows,donors,sess,since=.5)
    def test_positive(self):
        rows,donors,sess=fixture()
        self.assertEqual(verify(rows,donors,sess,since=.5),{"duplicateStateContract":True,"hostIdentityProven":False,"nativeAccepted":False})
    def test_missing_alias(self):self.bad(lambda r,d,s:d.pop(ALIAS))
    def test_same_length_changed_alias(self):self.bad(lambda r,d,s:d.update({ALIAS:PAYLOAD.replace("落".encode(),"涨".encode())}))
    def test_same_name_callback(self):self.bad(lambda r,d,s:r[2]["callbacks"][-1].update(file=FIRST))
    def test_early_alias_callback(self):self.bad(lambda r,d,s:r[2]["callbacks"][-1].update(epoch=10))
    def test_repeated_callback(self):self.bad(lambda r,d,s:r[3]["callbacks"].append(r[3]["callbacks"][-1]))
    def test_extra_volume(self):
        self.bad(lambda r,d,s:r[2]["snapshot"].update(manifest=r[2]["snapshot"]["manifest"].replace(b'"volumes": [',b'"volumes": [{},')))
    def test_metadata_changed(self):self.bad(lambda r,d,s:r[2]["snapshot"].update(manifest=r[2]["snapshot"]["manifest"].replace(RETAINED.encode(),b"OrbitHarborAlias")))
    def test_group_reset(self):self.bad(lambda r,d,s:r[2]["snapshot"].update(manifest=r[2]["snapshot"]["manifest"].replace(b'"manual": true',b'"manual": false')))
    def test_byte_identical_but_replaced_original(self):self.bad(lambda r,d,s:r[2]["snapshot"]["originals"][FILE].update(stamp=(10,21,1,len(PAYLOAD),30,40)))
    def test_raw_manifest_drift(self):self.bad(lambda r,d,s:r[3]["snapshot"].update(manifest=r[3]["snapshot"]["manifest"]+b" "))
    def test_anchor_reset(self):
        def reset(r,d,s):
            p=plistlib.loads(r[2]["snapshot"]["prefs"]);p[KEY+".paragraph"]=0;r[2]["snapshot"]["prefs"]=plistlib.dumps(p)
        self.bad(reset)
    def test_record_changed(self):
        def mutate(r,d,s):
            p=plistlib.loads(r[2]["snapshot"]["prefs"]);p[KEY]+=b" ";r[2]["snapshot"]["prefs"]=plistlib.dumps(p)
        self.bad(mutate)
    def test_boolean_visit(self):
        def mutate(r,d,s):
            p=plistlib.loads(r[1]["snapshot"]["prefs"])
            rec=json.loads(p[KEY]);rec["visited"]=[True]
            p[KEY]=json.dumps(rec).encode();r[1]["snapshot"]["prefs"]=plistlib.dumps(p)
        self.bad(mutate)
    def test_duplicate_plist_key(self):
        def mutate(r,d,s):
            old=r[1]["snapshot"]["prefs"]
            other=plistlib.dumps({KEY+".paragraph":0})
            pair=other.split(b"<dict>",1)[1].split(b"</dict>",1)[0]
            r[1]["snapshot"]["prefs"]=old.replace(b"<dict>",b"<dict>"+pair,1)
        self.bad(mutate)
    def test_pending_hidden(self):self.bad(lambda r,d,s:r[2]["snapshot"]["pending"].append(".alias"))
    def test_missing_settled(self):self.bad(lambda r,d,s:r.pop())
    def test_callback_without_duplicate_result(self):
        def mutate(r,d,s):
            q=json.loads(r[2]["request"]);q["result"]="";r[2]["request"]=json.dumps(q).encode()
        self.bad(mutate)
if __name__=="__main__":unittest.main()
