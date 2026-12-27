"""Synthetic exact V3 sender/framing + fail-closed receiver tests; no private files."""
import hashlib,io,json,os,stat,subprocess as sp,sys,tempfile,unittest,warnings,zipfile
from pathlib import Path
from unittest.mock import patch
import verify as r
RUN="123456";COMMIT="a"*40;PHASE="SOURCE_CHECK";RC=1;LINE=141
BOOT_SHA="35229fbd4b63f76cf4176f984b8024ded0332712ed2b1925c2f26bdf9b6615e4"
def sha(b):return hashlib.sha256(b).hexdigest()
def files(phase=PHASE,rc=RC,line=LINE):
    result={n:None for n in r.NAMES}
    result["input-journal"]=r.expected_journal(phase,rc,line)
    result["inputs.log"]=b"synthetic only\nFILE input-journal bytes=999\n\0" # opaque content
    for n,stage in r.LOG_STAGE.items():
        if r.STAGES.index(stage)<=r.STAGES.index(phase):result[n]=b"synthetic log "+n.encode()
    return result
def header(phase=PHASE,rc=RC,line=LINE):
    return dict(schema=r.SCHEMA,status="fail",phase=phase,exit=rc,line=line,commit=COMMIT,run=RUN)
def frame(obj=None,logs=None):
    obj=header() if obj is None else obj;logs=files() if logs is None else logs
    raw=(json.dumps(obj,sort_keys=True)+"\n").encode()
    for n in r.NAMES:
        data=logs[n]
        if data is None:raw+=f"\nFILE {n} MISSING\n".encode();continue
        size=len(data);raw+=f"\nFILE {n} bytes={size}\n".encode()
        raw+=data if size<=2*r.LIMIT else data[:r.LIMIT]+r.SEP+data[-r.LIMIT:]
    return raw
def parse(raw,phase=PHASE,rc=RC,run=RUN,commit=COMMIT):
    return r._parse_authenticated(io.BytesIO(raw),run,commit,phase,rc)
class Tests(unittest.TestCase):
    def test_exact_sender_interop_and_truncation(self):
        source=BOOT.read_bytes();self.assertEqual(sha(source),BOOT_SHA)
        # Run actual pinned encoder alone on only invented journal/log bytes.
        script=source.decode().split("<<'PY_EARLY'\n",1)[1].split("          PY_EARLY\n",1)[0]
        script="\n".join(line[10:] for line in script.splitlines())+"\n"
        with tempfile.TemporaryDirectory() as t:
            path=Path(t).resolve();data=files()
            data["inputs.log"]=b"a"*r.LIMIT+b"OMITTED"*100+b"z"*r.LIMIT
            for n,b in data.items():
                if b is not None:(path/n).write_bytes(b)
            sp.run([sys.executable,"-I","-B","-",str(path),PHASE,str(RC),str(LINE),COMMIT,RUN],input=script.encode(),check=True,timeout=20)
            raw=(path/"early-diagnostics.log").read_bytes()
            self.assertEqual(raw,frame(logs=data))
            result=parse(raw)
            self.assertEqual((result.kind,result.result,result.compiler_result),(r.SCHEMA,"fail",None))
            self.assertEqual(result.logs["inputs.log"].retained,b"a"*r.LIMIT+r.SEP+b"z"*r.LIMIT)
            self.assertTrue(result.logs["inputs.log"].truncated)
            self.assertNotIn("OMITTED",repr(result))
    def test_exact_headers_and_outcome(self):
        result=parse(frame())
        self.assertEqual((result.run,result.commit,result.phase,result.exit_status,result.line),(RUN,COMMIT,PHASE,RC,LINE))
        self.assertIsNone(result.logs["e07-admission-prepare.log"])
        self.assertNotIn("synthetic only",repr(result));self.assertNotIn("synthetic only",repr(result.logs["inputs.log"]))
        for name,bad in (("status","pass"),("schema","compiler"),("schema","COMBINED39-B-V3-EARLY-1"),("schema","COMBINED37-OPT-EARLY-1"),("run","999"),("commit","b"*40),("phase","FETCH"),("exit",0),("exit",True),("exit",1.0),("line",0),("line",1.0),("line",100001)):
            o=header();o[name]=bad
            with self.subTest(name=name,bad=bad),self.assertRaises((r.ReceiptError,ValueError)):parse(frame(o))
        for raw in (frame().replace(b'"run":',b'"run":"123456","run":',1),frame().replace(b'"commit":',b'"extra":1,"commit":',1),frame().replace(b'"commit": ',b'"commit":  ',1)):
            with self.assertRaises((r.ReceiptError,ValueError)):parse(raw)
        with self.assertRaises(r.ReceiptError):parse(frame(),run="999")
        with self.assertRaises(r.ReceiptError):parse(frame(),commit="b"*40)
    def test_order_duplicate_and_malformed_frames(self):
        original=frame()
        cases=(original+b"\nFILE input-journal MISSING\n",original[:-1],
               original.replace(b"FILE input-journal bytes=",b"FILE inputs.log bytes=",1),
               original.replace(b"FILE inputs.log bytes=",b"FILE inputsXlog bytes=",1),
               original.replace(b"FILE inputs.log bytes=",b"FILE inputs.log bytes=0",1),
               original.replace(b"FILE inputs.log bytes=",b"FILE inputs.log bytes=9223372036854775808",1),
               original.replace(b"FILE e07-admission-prepare.log MISSING",b"FILE /tmp/private MISSING",1),
               original.replace(b"FILE e07-admission-prepare.log MISSING",b"FILE e07-admission-prepare.log bytes=2",1))
        for raw in cases:
            with self.assertRaises((r.ReceiptError,ValueError)):parse(raw)
        logs=files();logs["inputs.log"]=b"x"*(2*r.LIMIT+1)
        raw=frame(logs=logs)
        self.assertTrue(parse(raw).logs["inputs.log"].truncated)
        with self.assertRaises(r.ReceiptError):parse(raw.replace(r.SEP,b"\n[incorrect truncated boundary]\n",1))
    def test_exact_journal_and_stage_presence(self):
        for phase in r.STAGES[1:]:
            data=files(phase);self.assertEqual(parse(frame(header(phase),data),phase=phase).phase,phase)
        data=files();data["input-journal"]=None
        with self.assertRaises(r.ReceiptError):parse(frame(logs=data))
        for bad in (b"BEGIN FETCH\n",r.expected_journal(PHASE,RC,LINE+1),r.expected_journal(PHASE,RC,LINE)+b"BEGIN PREPARE\n"):
            data=files();data["input-journal"]=bad
            with self.assertRaises(r.ReceiptError):parse(frame(logs=data))
        data=files();data["e07-admission-runner-regressions.log"]=None
        with self.assertRaises(r.ReceiptError):parse(frame(logs=data))
        data=files();data["e07-admission-prepare.log"]=b"future"
        with self.assertRaises(r.ReceiptError):parse(frame(logs=data))
        # Failed stage log can be absent (e.g. redirection failed).
        data=files();data["e07-admission-source-check.log"]=None
        self.assertIsNone(parse(frame(logs=data)).logs["e07-admission-source-check.log"])
    def test_zip_and_authentication_before_parse(self):
        cipher=r.AGE_HEADER+b"\nsynthetic-cipher-not-real-age"
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);path=root/"artifact.zip";identity=root/"synthetic-identity"
            def make(entries):
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore",UserWarning)
                    with zipfile.ZipFile(path,"w") as z:
                        for name,b in entries:z.writestr(name,b)
                return sha(path.read_bytes())
            digest=make([(r.MEMBER,cipher)])
            def mock_age(cmd,stdin,stdout,stderr,timeout):
                self.assertEqual(cmd,["synthetic-age","--decrypt","-i",str(identity)])
                self.assertEqual(stdin.read(),cipher);self.assertEqual(timeout,180)
                stdout.write(frame())
                return sp.CompletedProcess(cmd,0)
            with patch.object(r.sp,"run",side_effect=mock_age) as age:
                result=r.verify(path,digest,sha(cipher),RUN,COMMIT,PHASE,RC,identity,"synthetic-age")
                self.assertEqual(result.result,"fail");self.assertEqual(age.call_count,1)
            for zip_digest,cipher_digest in (("b"*64,sha(cipher)),(digest,"b"*64)):
                with patch.object(r.sp,"run") as age:
                    with self.assertRaises(r.ReceiptError):r.verify(path,zip_digest,cipher_digest,RUN,COMMIT,PHASE,RC,identity)
                    age.assert_not_called()
            with patch.object(r.sp,"run",return_value=sp.CompletedProcess([],1)),patch.object(r,"_parse_authenticated") as decode:
                with self.assertRaises(r.ReceiptError):r.verify(path,digest,sha(cipher),RUN,COMMIT,PHASE,RC,identity)
                decode.assert_not_called()
            def oversized(cmd,stdin,stdout,stderr,timeout):
                stdout.write(b"x"*(r.MAX_PLAIN+1));return sp.CompletedProcess(cmd,0)
            with patch.object(r.sp,"run",side_effect=oversized),patch.object(r,"_parse_authenticated") as decode:
                with self.assertRaises(r.ReceiptError):r.verify(path,digest,sha(cipher),RUN,COMMIT,PHASE,RC,identity)
                decode.assert_not_called()
            symlink=zipfile.ZipInfo(r.MEMBER);symlink.create_system=3;symlink.external_attr=(stat.S_IFLNK|0o777)<<16
            for entries in ((("object.age",cipher),),((r.MEMBER,cipher),("extra",b"x")),((r.MEMBER,cipher),(r.MEMBER,cipher)),((symlink,cipher),),((r.MEMBER,b"not age"),)):
                digest=make(entries)
                with patch.object(r.sp,"run") as age:
                    with self.assertRaises(r.ReceiptError):r.verify(path,digest,sha(entries[0][1]),RUN,COMMIT,PHASE,RC,identity)
                    age.assert_not_called()
if __name__=="__main__":
    BOOT=Path(sys.argv.pop(1)).resolve();unittest.main()
