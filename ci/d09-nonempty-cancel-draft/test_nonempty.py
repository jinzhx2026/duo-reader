import hashlib, json, math, unittest, copy, uuid
PAYLOAD = "落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".encode()
ID = hashlib.sha256(PAYLOAD).hexdigest()
STAGES = ["baseline", "cancel-1", "cancel-2", "settled"]
KEYS = {"stage", "nonce", "ack", "epoch", "session", "manifest", "originals", "pending", "ownedPrefs", "callbacks"}
EXPECTED = [["selected"], ["selected","cancelled"], ["selected","cancelled","cancelled"], ["selected","cancelled","cancelled"]]
def require(ok, reason):
    if not ok: raise ValueError(reason)
def object_unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out, "duplicate JSON key")
        out[k]=v
    return out
def uuid_exact(value):
    try: return str(uuid.UUID(value)).upper() == value
    except (TypeError,ValueError,AttributeError): return False
def verify(rows):
    require(type(rows) is list and len(rows)==4, "four exact checkpoints")
    prior_epoch=-1.0
    nonces=set()
    base=rows[0]
    for i,row in enumerate(rows):
        require(type(row) is dict and set(row)==KEYS, "schema")
        require(row["stage"]==STAGES[i], "stage")
        nonce=row["nonce"]
        require(uuid_exact(nonce) and nonce not in nonces and row["ack"]==nonce.encode(), "nonce/ack")
        nonces.add(nonce)
        require(type(row["epoch"]) in (int,float) and math.isfinite(row["epoch"]) and row["epoch"]>prior_epoch, "chronology")
        prior_epoch=row["epoch"]
        require(uuid_exact(row["session"]) and row["session"]==base["session"], "session")
        require(row["callbacks"]==EXPECTED[i], "ordered selected/cancel callbacks")
        require(type(row["pending"]) is list and not row["pending"], "no visible/hidden staging residue")
        require(type(row["manifest"]) is bytes and len(row["manifest"])<=1<<20, "raw manifest")
        model=json.loads(row["manifest"].decode("utf-8"),object_pairs_hook=object_unique)
        require(type(model) is dict and model.get("removed") in (None,[]), "no trash")
        vols=model.get("volumes")
        require(type(vols) is list and len(vols)==1 and type(vols[0]) is dict, "single live row")
        v=vols[0]
        require((v.get("id"),v.get("file"),v.get("title"),v.get("source"))==(ID,ID+".txt","OrbitHarbor",None), "exact local live row")
        original=row["originals"]
        require(type(original) is dict and set(original)=={ID+".txt"}, "exact originals")
        file=original[ID+".txt"]
        require(type(file) is dict and set(file)=={"bytes","stamp"}, "file fields")
        require(file["bytes"]==PAYLOAD and type(file["bytes"]) is bytes, "byte match")
        stamp=file["stamp"]
        require(type(stamp) is tuple and len(stamp)==6 and all(type(x) is int and x>=0 for x in stamp) and stamp[1]>0 and stamp[2]==1 and stamp[3]==len(PAYLOAD), "actual read-only dev/inode/nlink/size/mtime/ctime tuple required")
        require(type(row["ownedPrefs"]) is dict and all(type(k) is str and type(v) is bytes for k,v in row["ownedPrefs"].items()), "exact owned preference bytes mapping")
        for key in ("manifest","originals","ownedPrefs"):
            require(row[key]==base[key], "changed "+key)
    return {"stateContract":True,"hostIdentityProven":False,"nativeAccepted":False}
def fixtures():
    key=ID+".txt"
    manifest=json.dumps({"volumes":[{"id":ID,"file":key,"title":"OrbitHarbor","group":"inbox","manual":False}],"groups":[{"id":"inbox","name":"待整理","words":[]}],"automatic":True},separators=(",",":")).encode()
    session=str(uuid.uuid4()).upper()
    rows=[]
    for i,stage in enumerate(STAGES):
        nonce=str(uuid.uuid4()).upper()
        rows.append(dict(stage=stage,nonce=nonce,ack=nonce.encode(),epoch=i+1,session=session,manifest=manifest,originals={key:dict(bytes=PAYLOAD,stamp=(1,2,1,len(PAYLOAD),3,4))},pending=[],ownedPrefs={},callbacks=EXPECTED[i][:]))
    return rows
class Test(unittest.TestCase):
    def fail_mutation(self, fn):
        rows=fixtures();fn(rows)
        with self.assertRaises((ValueError,KeyError,TypeError)): verify(rows)
    def test_valid(self): self.assertEqual(verify(fixtures()),{"stateContract":True,"hostIdentityProven":False,"nativeAccepted":False})
    def test_extra_selection(self): self.fail_mutation(lambda r:r[2]["callbacks"].append("selected"))
    def test_extra_cancel(self): self.fail_mutation(lambda r:r[3]["callbacks"].append("cancelled"))
    def test_pending_hidden(self): self.fail_mutation(lambda r:r[2]["pending"].append(".hidden"))
    def test_manifest_drift(self): self.fail_mutation(lambda r:r[1].update(manifest=r[1]["manifest"]+b" "))
    def test_duplicate_key(self): self.fail_mutation(lambda r:r[1].update(manifest=r[1]["manifest"].replace(b'"automatic":true',b'"automatic":true,"automatic":true')))
    def test_same_length_mutation(self): self.fail_mutation(lambda r:r[2]["originals"][ID+".txt"].update(bytes=PAYLOAD.replace("落".encode(),"涨".encode())))
    def test_stamp_change(self): self.fail_mutation(lambda r:r[1]["originals"][ID+".txt"].update(stamp=(1,3,1,len(PAYLOAD),3,4)))
    def test_pref_change(self): self.fail_mutation(lambda r:r[3]["ownedPrefs"].update(test=b"changed"))
    def test_wrong_source(self):
        self.fail_mutation(lambda r:r[0].update(manifest=r[0]["manifest"].replace(b'"group":"inbox"',b'"source":{"title":"invalid"},"group":"inbox"')))
    def test_nonce_reuse(self): self.fail_mutation(lambda r:r[1].update(nonce=r[0]["nonce"],ack=r[0]["ack"]))
    def test_session_change(self): self.fail_mutation(lambda r:r[1].update(session=str(uuid.uuid4()).upper()))
    def test_no_settled(self): self.fail_mutation(lambda r:r.pop())
if __name__=="__main__": unittest.main()
