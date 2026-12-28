"""Dormant TXT rejection-preservation source contract; no native/host authority."""
import hashlib,json,unittest,copy
from pathlib import Path
import plistlib

ALIAS_SHA="11bf2a06c4796888817adb8885608b8c52899a9406b00dcb4270e3c532f96ff0"
BASE_PATH=Path(__file__).resolve().parent.parent/"d09-txt-same-bytes-alias-draft"/"test_alias.py"

def load_base(raw):
    if type(raw) is not bytes or hashlib.sha256(raw).hexdigest()!=ALIAS_SHA:
        raise ValueError("pinned alias state-only baseline")
    scope={"__name__":"d09_rejection_baseline"}
    exec(compile(raw,"<exact frozen alias state checker>","exec"),scope)
    return scope

BASE=load_base(BASE_PATH.read_bytes()) if "BASE_RAW" not in globals() else load_base(BASE_RAW)
PAYLOAD=BASE["PAYLOAD"];FIRST=BASE["FIRST"];DIGEST=BASE["DIGEST"]
FILE=BASE["FILE"];KEY=BASE["KEY"];RETAINED=BASE["RETAINED"]
need=BASE["need"];obj=BASE["obj"];moment=BASE["moment"];exact_uuid=BASE["exact_uuid"]
snapshot=BASE["snapshot"];events=BASE["events"]
STAGES=("first-import","baseline","rejected","settled")
APP="com.jin.duoreader"
ORIGINAL_BUNDLE="com.jin.duoreject.original"
FAILURE="无法入馆，请核对文件格式、可用空间及是否有加密保护。"
BAD={
    "invalid-utf8":("OrbitInvalidUTF8.txt","com.jin.duoreject.invalid",bytes([0x41,0xc3,0x28,0x0a])),
    "blank":("OrbitBlankTXT.txt","com.jin.duoreject.blank",b" \t\r\n \n"),
}
def inputs(kind):
    need(type(kind) is str and kind in BAD,"exact rejection kind")
    name,bundle,raw=BAD[kind]
    need(0<len(raw)<8<<20 and raw!=PAYLOAD and not raw.startswith((b"\xff\xfe",b"\xfe\xff")) and b"\0" not in raw,"nonempty TXT stage, not BOM or NUL")
    if kind=="invalid-utf8":
        try:raw.decode("utf-8",errors="strict")
        except UnicodeDecodeError:pass
        else:raise ValueError("fixture is not malformed UTF-8")
    else:
        decoded=raw.decode("utf-8",errors="strict")
        need(decoded.isspace() and not any(c.isalnum() for c in decoded),"fixture is not whitespace-only")
    digest=hashlib.sha256(raw).hexdigest()
    expected=((ORIGINAL_BUNDLE,"export",FIRST,DIGEST),(ORIGINAL_BUNDLE,"check",FIRST,DIGEST),
              (bundle,"export",name,digest),(bundle,"check",name,digest),
              (APP,"select",FIRST,None),(APP,"select",name,None))
    return name,raw,expected
def verify(kind,seq,donors,expected_session,*,since):
    # Caller must externally prove actual native session, callback and Files state.
    # Generic product failure message is not proof of a specific parser exception.
    name,bad,expected=inputs(kind)
    need(type(donors) is dict and set(donors)=={FIRST,name} and type(donors[FIRST]) is bytes and donors[FIRST]==PAYLOAD and type(donors[name]) is bytes and donors[name]==bad,"two independently observed exact donor Files")
    need(exact_uuid(expected_session),"externally bound session")
    need(type(seq) is list and len(seq)==4,"four exact checkpoints")
    prior=moment(since);seen=set();prior_callbacks=[]
    first=baseline=None
    for stage,row in zip(STAGES,seq):
        need(type(row) is dict and set(row)=={"request","ack","snapshot","callbacks"},"checkpoint schema")
        req=obj(row["request"],1024)
        need(type(req) is dict and set(req)=={"stage","session","nonce","epoch","kind","result"} and req["stage"]==stage and req["session"]==expected_session and req["kind"]==kind,"request/session/negative identity")
        need(req["result"]==(FAILURE if stage=="rejected" else ""),"actual product failure indication")
        nonce=req["nonce"]
        need(exact_uuid(nonce) and nonce not in seen and row["ack"]==nonce.encode(),"unique actual nonce/ACK")
        seen.add(nonce)
        t=moment(req["epoch"]);need(t>prior,"request chronology")
        callbacks=row["callbacks"]
        k=5 if stage in ("first-import","baseline") else 6
        events(callbacks,expected_session,since,t,expected[:k])
        need(callbacks[:len(prior_callbacks)]==prior_callbacks,"callback prefix drift")
        if stage=="rejected":
            need(moment(callbacks[-1]["epoch"])>prior,"rejected selection before baseline")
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
            need(raw["manifest"]==br["manifest"] and raw["originals"]==br["originals"] and owned==bo,"rejected import changed original/metadata/group/reading")
        prior=t;prior_callbacks=callbacks
    return {"rejectionStateContract":True,"kind":kind,"parserFailureProven":False,"hostIdentityProven":False,"nativeAccepted":False}
def fixture(kind):
    rows,unused,session=BASE["fixture"]()
    name,bad,expected=inputs(kind)
    for stage,row in zip(STAGES,rows):
        q=json.loads(row["request"]);q.update(stage=stage,kind=kind,result=FAILURE if stage=="rejected" else "")
        row["request"]=json.dumps(q).encode()
        for callback,identity in zip(row["callbacks"],expected):
            callback.update(zip(("bundle","event","file","digest"),identity))
    return rows,{FIRST:PAYLOAD,name:bad},session
class Tests(unittest.TestCase):
    def bad(self,fn,kind="invalid-utf8"):
        rows,donors,session=fixture(kind);fn(rows,donors,session)
        with self.assertRaises((ValueError,KeyError,TypeError)):verify(kind,rows,donors,session,since=.5)
    def test_invalid_utf8_positive_contract(self):
        r,d,s=fixture("invalid-utf8")
        self.assertEqual(verify("invalid-utf8",r,d,s,since=.5),dict(rejectionStateContract=True,kind="invalid-utf8",parserFailureProven=False,hostIdentityProven=False,nativeAccepted=False))
    def test_blank_positive_contract(self):
        r,d,s=fixture("blank")
        self.assertEqual(verify("blank",r,d,s,since=.5),dict(rejectionStateContract=True,kind="blank",parserFailureProven=False,hostIdentityProven=False,nativeAccepted=False))
    def test_invalid_fixture_decoding(self):
        with self.assertRaises(UnicodeDecodeError):BAD["invalid-utf8"][2].decode("utf-8",errors="strict")
    def test_blank_fixture_valid_nonempty(self):
        r=BAD["blank"][2];self.assertTrue(r and r.decode("utf-8").isspace())
    def test_invalid_donor_not_actual_bad(self):self.bad(lambda r,d,s:d.update({BAD["invalid-utf8"][0]:b"OK"}))
    def test_blank_donor_not_actual_blank(self):self.bad(lambda r,d,s:d.update({BAD["blank"][0]:b""}),"blank")
    def test_wrong_name_callback(self):self.bad(lambda r,d,s:r[2]["callbacks"][-1].update(file=FIRST))
    def test_no_callback(self):self.bad(lambda r,d,s:r[2]["callbacks"].pop())
    def test_extra_callback(self):self.bad(lambda r,d,s:r[3]["callbacks"].append(r[3]["callbacks"][-1]))
    def test_premature_callback(self):self.bad(lambda r,d,s:r[2]["callbacks"][-1].update(epoch=10))
    def mutate_request(self,rows,idx,**kw):
        q=json.loads(rows[idx]["request"]);q.update(kw);rows[idx]["request"]=json.dumps(q).encode()
    def test_wrong_kind(self):self.bad(lambda r,d,s:self.mutate_request(r,2,kind="blank"))
    def test_callback_without_failure(self):self.bad(lambda r,d,s:self.mutate_request(r,2,result=""))
    def test_stage_copy_error_not_reader_failure(self):self.bad(lambda r,d,s:self.mutate_request(r,2,result="导入失败。请选择有效的 TXT、DOCX（各 8 MB 内）或 EPUB、PDF（各 128 MB 内）。"))
    def test_stale_message(self):self.bad(lambda r,d,s:self.mutate_request(r,1,result=FAILURE))
    def test_index_added(self):
        self.bad(lambda r,d,s:r[2]["snapshot"].update(manifest=r[2]["snapshot"]["manifest"].replace(b'"volumes": [',b'"volumes": [{},')))
    def test_extra_original(self):self.bad(lambda r,d,s:r[2]["snapshot"]["originals"].update({"unexpected.txt":{"bytes":BAD["invalid-utf8"][2],"stamp":(1,2,1,4,3,4)}}))
    def test_inode_replacement(self):self.bad(lambda r,d,s:r[3]["snapshot"]["originals"][FILE].update(stamp=(10,21,1,len(PAYLOAD),30,40)))
    def test_group_reset(self):self.bad(lambda r,d,s:r[2]["snapshot"].update(manifest=r[2]["snapshot"]["manifest"].replace(b'"manual": true',b'"manual": false')))
    def test_record_reset(self):
        def reset(r,d,s):
            p=plistlib.loads(r[2]["snapshot"]["prefs"]);p[KEY+".paragraph"]=0;r[2]["snapshot"]["prefs"]=plistlib.dumps(p)
        self.bad(reset)
    def test_staging_hidden_left(self):self.bad(lambda r,d,s:r[2]["snapshot"]["pending"].append(".bad"))
    def test_manifest_rewritten(self):self.bad(lambda r,d,s:r[2]["snapshot"].update(manifest=r[2]["snapshot"]["manifest"]+b" "))
    def test_no_settled(self):self.bad(lambda r,d,s:r.pop())
if __name__=="__main__":unittest.main()
