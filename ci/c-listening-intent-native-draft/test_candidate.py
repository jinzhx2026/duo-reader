"""Exact source prep, independent synthetic ledger/storage negatives; no audio/native."""
import importlib.util,json,os,re,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
def load(name):
    p=HERE/(name+".py");s=importlib.util.spec_from_file_location("c_"+name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
src=load("source");host=load("host")
def git(r,*a):return sp.check_output(["git","--no-replace-objects","-C",str(r),*a],timeout=90)
def trace(sentences):
    rows=[];o1="11111111-1111-4111-8111-111111111111";o2="22222222-2222-4222-8222-222222222222"
    q1="33333333-3333-4333-8333-333333333333";q2="44444444-4444-4444-8444-444444444444";q3="55555555-5555-4555-8555-555555555555"
    def emit(k,o="",q="",j=-1,a=-1,b=-1,h=""):
        i=len(rows)+1;rows.append(dict(seq=i,epoch=100+i*.1,kind=k,owner=o,request=q,index=j,offset=a,length=b,digest=h))
    def speak(o,q,a):
        full=sentences[0];emit("open-owned",o,q,0,a,len(full),host.sha(full.encode()));emit("authorize",q=q)
        digest=host.sha(full[a:].encode());emit("system-before",q=q,h=digest);emit("system-after",q=q,h=digest);emit("range",o,q,0,a,2)
    def stop(o,q,a):
        emit("cancel",q=q);emit("stop-settled",o,q,0,a)
    emit("entry-action",o1);speak(o1,q1,0);emit("range",o1,q1,0,2,2)
    emit("pause-action",o1);stop(o1,q1,2);emit("resume-action",o1);speak(o1,q2,2)
    emit("direct-close",o1);stop(o1,q2,2)
    emit("entry-action",o2);speak(o2,q3,0);emit("settings-open",o2);stop(o2,q3,0);emit("settings-return",o2);emit("stop-settled",o2,"",0,0)
    return rows
def serialize(rows):
    return ("\n".join(json.dumps(dict(r,seq=i+1,epoch=100+(i+1)*.1)) for i,r in enumerate(rows))+"\n").encode()
class Tests(unittest.TestCase):
    def test_actual_source_preparation(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t)/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(r)],check=True)
            git(r,"checkout","-q","--detach",src.BASE);dest=r/src.DIR;dest.mkdir()
            for p in ("source.py","manifest.json","CListeningIntentTests.swift","IntentAudit.swift.in","ListenTail.swift.in"):(dest/p).write_bytes((HERE/p).read_bytes())
            git(r,"add",src.DIR);git(r,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","synthetic C source test")
            ref=git(r,"rev-parse","HEAD").decode().strip()
            for mode in ("check","prepare"):sp.run([sys.executable,"-I","-B",str(dest/"source.py"),mode,"--ref",ref],cwd=r,check=True,timeout=180)
            m=json.loads((dest/"manifest.json").read_bytes());self.assertEqual(len(m["final"]),37)
            for n,h in m["final"].items():self.assertEqual(src.sha((r/n).read_bytes()),h)
            lamp=(r/src.LAMP).read_text();self.assertIn('CIntentAudit.shared.emit("system-before"',lamp);self.assertIn('CIntentAudit.shared.emit("range"',lamp)
            speaker=lamp.split("private final class LampSpeaker",1)[1].split("@MainActor\nfinal class LampVoice",1)[0]
            for banned in ("URLSession","LocalNarrator","download","http://","https://","CoreML","MLModel"):self.assertNotIn(banned,speaker)
            self.assertIn("AVSpeechSynthesizer",speaker);self.assertIn("AVSpeechSynthesisVoice.speechVoices()",speaker)
            self.assertIn("let missingRecording = StudioEdition.isStudio(profile.identifier) && !StudioEdition.covers(sentences)",lamp)
            self.assertIn('profile.identifier = ""',lamp)
            settings=(r/"DuoReader/LampSettings.swift").read_text();self.assertIn('@AppStorage("lamp.voice") private var identifier = "zf_001"',settings)
            studio=(r/"DuoReader/StudioPlayer.swift").read_text();covers=studio.split("static func covers",1)[1].split("static var harborURL",1)[0]
            self.assertIn("catalog.contains($0)",covers);self.assertNotIn("URLSession",covers)
            # Second preparation cannot apply over changed product files.
            self.assertNotEqual(sp.run([sys.executable,"-I","-B",str(dest/"source.py"),"prepare","--ref",ref],cwd=r,capture_output=True,timeout=60).returncode,0)
    def test_actual_saved_fixture_and_storage(self):
        ref=git(REPO,"rev-parse","HEAD").decode().strip()
        raw,sentences=host.fixture(REPO,ref);self.assertEqual(len(raw),5481);self.assertEqual(len(sentences),3)
        d09=host.module(REPO,ref,host.D09,"c_test_d09")
        with tempfile.TemporaryDirectory() as t:
            data=Path(t);collection=data/"Library/Application Support/Collection";collection.mkdir(parents=True);(data/"tmp").mkdir()
            (data/"Library/Application Support/c-intent-files-observed").write_bytes(b"single-match")
            (data/"tmp/d09-selected").write_bytes(b"single-match")
            for n in ("handoff","created","dismissed"):(data/"tmp"/("d09-"+n)).write_bytes(b"\x01")
            f=collection/(host.DIGEST+".epub");f.write_bytes(raw)
            cat=dict(volumes=[dict(id=host.DIGEST,title="潮汐回声",author="合成校验",source=None,file=f.name)])
            (collection/"index.json").write_text(json.dumps(cat));d09.successful_checks(host.storage(data,raw,d09))
            f.write_bytes(b"wrong")
            with self.assertRaises(RuntimeError):host.storage(data,raw,d09)
            f.write_bytes(raw);cat["volumes"][0]["author"]="different";(collection/"index.json").write_text(json.dumps(cat))
            with self.assertRaises(RuntimeError):host.storage(data,raw,d09)
    def test_passive_trace_negatives(self):
        _,sentences=host.fixture(REPO,git(REPO,"rev-parse","HEAD").decode().strip())
        rows=trace(sentences);valid=serialize(rows);out=host.validate_trace(valid,sentences)
        self.assertEqual(out["acceptedIntentIntervals"],3);self.assertFalse(out["physicalAudio"]);self.assertFalse(out["nonzeroAnchor"])
        def mutate(fn):
            altered=[dict(x) for x in rows];fn(altered);return serialize(altered)
        first_req=rows[1]["request"];pause=next(i for i,r in enumerate(rows) if r["kind"]=="pause-action")
        for bad in (
          mutate(lambda r:r[1].update(digest="0"*64)),
          mutate(lambda r:r.insert(pause+2,dict(rows[3]))), # stale system callback after cancel
          mutate(lambda r:r.__delitem__(next(i for i,x in enumerate(r) if x["kind"]=="system-after"))),
          mutate(lambda r:r.__delitem__(slice(5,7))),
          mutate(lambda r:r[next(i for i,x in enumerate(r) if x["kind"]=="resume-action")+1].update(offset=0)),
          mutate(lambda r:r[next(i for i,x in enumerate(r) if x["kind"]=="settings-return")].update(kind="direct-close")),
          mutate(lambda r:r.append(dict(rows[5]))),
          mutate(lambda r:r.insert(0,r.pop(1))),
          mutate(lambda r:r[next(i for i,x in enumerate(r) if x["kind"]=="stop-settled")].update(offset=0)),
          valid[:-1]):
            with self.assertRaises(RuntimeError):host.validate_trace(bad,sentences)
    def test_fixture_uses_actual_local_route(self):
        s=(HERE/"CListeningIntentTests.swift").read_text()
        self.assertIn('tap(donor.buttons["courier-export"], "export")',s);self.assertIn('pick(reader, "reader", returned: owned)',s)
        self.assertIn('reader.buttons["owned-潮汐回声"]',s);self.assertEqual(s.count("coordinate(withNormalizedOffset:"),1)
        for banned in ("launchArguments","UserDefaults","-collectionFixture","-importFixture","-reader","-nosplash","openURL(","swipeUp(","scrollBy"):self.assertNotIn(banned,s)
        self.assertIn("朗读路径：系统语音（未使用录音）",s);self.assertIn("已跟读",s);self.assertIn('tap(play, "c-pause")',s);self.assertIn('tap(play, "c-resume")',s)
        self.assertIn('tap(reader.buttons["lamp-close"], "c-direct-close")',s);self.assertIn('tap(reader.buttons["listen-return"], "c-settings-return")',s)
if __name__=="__main__":unittest.main()
