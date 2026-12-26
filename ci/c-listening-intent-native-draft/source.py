"""Dormant real EPUB listening intent source-only preparation; no native/audio action."""
import argparse,hashlib,importlib.util,json,subprocess as sp,sys
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/c-listening-intent-native-draft"
BASE="d29614dc33e13cd942c7c51e0afd39724de86fcf";TREE="9643a43e0a1d57e7ddc359cd5e83e52872d518a1"
COMBINED="ci/combined35-compile-draft/check.py"
A06="ci/a06-owned-cold-native-draft/OwnedReadingAppearanceColdTests.swift"
LAMP="DuoReader/ReadingLamp.swift";SHELF="DuoReader/PersonalShelf.swift";LIBRARY="DuoReader/LibraryView.swift"
TEST="DuoReaderUITests/CListeningIntentTests.swift";CASE="DuoReaderUITests/CListeningIntentTests/testRealFilesEPUBPauseResumeAndBothExits"
PINS={COMBINED:"86581f0944f1df87f21260de91ebacf4caf3f8567a80ab040765daa52592c73a",
"ci/combined35-compile-draft/manifest.json":"5cb0ba4cec2546ba3c44471f2588cb10f8329af4e5c445fe1ef2e8c49f9af261",
A06:"966f35890c70c2c0e5177de361b86840515fdb3c03f4b5d63d9857b54f95cff2",
"ci/epub-d09/build_fixture.py":"dcdae80bf1058bdafcefed1f9888f700b6af956276eea5d04ec2cf30d9c39567",
"ci/epub-d09/Courier.swift":"1057514e8ae62fd94c7deec1794ccd7d3ca63cab8dd3c81ee49fe6394e50910a",
"ci/epub-d09/project.yml":"6c6503910d3f3c932f6febb590b46b244448af18b63b659c88737d3d5113d13a",
"ci/audio-session-intent-draft/listening-intent.patch":"f8b661f2370b2c6e0f84b398cd9a0a9d5f4741031c80aee45029cc6b153211fc",
"DuoReader/LampText.swift":"be8ccc4a6d6ecd5bdbebcbff99d4df23e39eff5f560c52ae6cf5b5e44ce0651b",
LIBRARY:"34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1"}
LAMP_POST="a3ce55fb5a9d114f7dadff285f9264b157e3749366995b0c81ec3c3bd93f9e34"
MANIFEST_SHA="2d0460d7c4851e1c6848c002f782b698f466e62a4fefca3efc25649896abd700"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=60)
def blob(root,ref,p):return git(root,"show",ref+":"+p)
def exact(root,ref,p,h):
    r=blob(root,ref,p);f=root/p
    need(f.is_file() and not f.is_symlink() and f.stat().st_nlink==1 and sha(f.read_bytes())==sha(r)==h,"exact C input drift "+p)
    return r
def load(root,ref,p,name):
    exact(root,ref,p,PINS[p]);s=importlib.util.spec_from_file_location(name,root/p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def once(s,a,b):
    need(s.count(a)==1,"exact passive C anchor drift "+a[:70]);return s.replace(a,b,1)
def test_source(raw,tail):
    s=raw.decode();s=once(s,"final class OwnedReadingAppearanceTests","final class CListeningIntentTests");s=once(s,"func testRealFilesTXTSharedAppearanceCold() throws","func testRealFilesEPUBPauseResumeAndBothExits() throws")
    a="        // Insert only into a new reviewed real donor/Files route";b='        tap(reader.buttons["personal-shelf"], "inventory")'
    need(s.count(a)==s.count(b)==1,"exact A06 route boundary");s=s[:s.index(a)]+s[s.index(b):]
    s=once(s,'        let owned = reader.buttons["owned-OrbitHarbor"]','        let owned = reader.buttons["owned-潮汐回声"]')
    s=once(s,'#"^OrbitHarbor(\\.txt)?([,，\\n].*)?$"#, #"^OrbitHarbor(\\.txt)?$"#','#"^PocketOrbit(\\.epub)?([,，\\n].*)?$"#, #"^PocketOrbit(\\.epub)?$"#')
    end='        tap(owned, "read")';need(s.count(end)==1,"exact original reader entry")
    return (s[:s.index(end)]+tail.decode()).encode()
def instrument(raw,audit):
    need(sha(raw)==LAMP_POST,"exact C patched real source")
    s=raw.decode()
    s=once(s,"import UniformTypeIdentifiers\n","import UniformTypeIdentifiers\nimport CryptoKit\n\n"+audit.decode())
    s=once(s,"private final class LampRequest: @unchecked Sendable {","private final class LampRequest: @unchecked Sendable {\n    let cAuditID = UUID().uuidString.lowercased()")
    s=once(s,"            submitted = true\n            return true","            submitted = true\n            CIntentAudit.shared.emit(\"authorize\", request: cAuditID)\n            return true")
    s=once(s,"    func cancel() { lock.withLock { cancelled = true } }","    func cancel() { lock.withLock { cancelled = true; CIntentAudit.shared.emit(\"cancel\", request: cAuditID) } }")
    s=once(s,"            speaker.speak(item)","            CIntentAudit.shared.emit(\"system-before\", request: request.cAuditID, digest: CIntentAudit.digest(line))\n            speaker.speak(item)\n            CIntentAudit.shared.emit(\"system-after\", request: request.cAuditID, digest: CIntentAudit.digest(line))")
    s=once(s,"final class LampVoice: ObservableObject {","final class LampVoice: ObservableObject {\n    let cAuditOwner = UUID().uuidString.lowercased()")
    s=once(s,'    func stop() {\n        notice = ""\n        active?.cancel()','    func stop() {\n        let cStoppedRequest = active?.cAuditID ?? ""\n        notice = ""\n        active?.cancel()')
    s=once(s,"        speaker.stop()\n        releaseMedia()\n    }","        speaker.stop()\n        releaseMedia()\n        CIntentAudit.shared.emit(\"stop-settled\", owner: cAuditOwner, request: cStoppedRequest, index: index, offset: offset)\n    }")
    s=once(s,"        active = request\n        notice = started","        active = request\n        CIntentAudit.shared.emit(imported ? \"open-owned\" : \"open-other\", owner: cAuditOwner, request: request.cAuditID, index: index, offset: start, length: lines[index].utf16.count, digest: CIntentAudit.digest(lines[index]))\n        notice = started")
    s=once(s,"                    self.highlight = absolute\n                } else if let error {","                    self.highlight = absolute\n                    CIntentAudit.shared.emit(\"range\", owner: self.cAuditOwner, request: request.cAuditID, index: self.index, offset: absolute.location, length: absolute.length)\n                } else if let error {\n                    CIntentAudit.shared.emit(\"request-error\", owner: self.cAuditOwner, request: request.cAuditID, index: self.index)")
    s=once(s,"                    self.active = nil\n                    self.offset = 0","                    self.active = nil\n                    CIntentAudit.shared.emit(\"finish\", owner: self.cAuditOwner, request: request.cAuditID, index: self.index)\n                    self.offset = 0")
    s=once(s,"                        self.active = pause\n                        let punctuation","                        self.active = pause\n                        CIntentAudit.shared.emit(\"interline-wait\", owner: self.cAuditOwner, request: pause.cAuditID, index: self.index)\n                        let punctuation")
    s=once(s,"            requestedStart = true\n            voice.toggle(text.lines, profile: playbackProfile, imported: localImport)","            requestedStart = true\n            CIntentAudit.shared.emit(\"entry-action\", owner: voice.cAuditOwner)\n            voice.toggle(text.lines, profile: playbackProfile, imported: localImport)")
    s=once(s,"ReaderServiceDesk(start: .voice, voice: voice, returnToBook: { stopForExit(); close() })","ReaderServiceDesk(start: .voice, voice: voice, returnToBook: { CIntentAudit.shared.emit(\"settings-return\", owner: voice.cAuditOwner); stopForExit(); close() })")
    s=once(s,"Button { stopForExit(); settings = true }","Button { CIntentAudit.shared.emit(\"settings-open\", owner: voice.cAuditOwner); stopForExit(); settings = true }")
    s=once(s,"Button { stopForExit(); close() }","Button { CIntentAudit.shared.emit(\"direct-close\", owner: voice.cAuditOwner); stopForExit(); close() }")
    s=once(s,"                        return\n                    }\n                    voice.toggle(text.lines, profile: playbackProfile, imported: localImport)","                        return\n                    }\n                    CIntentAudit.shared.emit(voice.playing ? \"pause-action\" : \"resume-action\", owner: voice.cAuditOwner)\n                    voice.toggle(text.lines, profile: playbackProfile, imported: localImport)")
    return s.encode()
def observe_pickers(final,library):
    result=dict(final);result[LIBRARY]=library
    for p,statement,name in ((LIBRARY,"                localPickerOpen = true","handoff"),(SHELF,"        picker.delegate = context.coordinator","created"),(SHELF,"            resolve(nil)","cancelled"),(LIBRARY,"            // Includes a swipe dismissal without a document-picker delegate call.","dismissed")):
        indent=statement[:len(statement)-len(statement.lstrip())]
        marker='try? Data([1]).write(to: FileManager.default.temporaryDirectory.appendingPathComponent("d09-'+name+'"), options: .atomic)'
        result[p]=once(result[p].decode(),statement,statement+"\n"+indent+marker).encode()
    statement="                collection.receive(urls)"
    result[LIBRARY]=once(result[LIBRARY].decode(),statement,statement+'''
                let matched = urls.count == 1 && urls[0].isFileURL && urls[0].lastPathComponent == "PocketOrbit.epub"
                let marker = FileManager.default.temporaryDirectory.appendingPathComponent("d09-selected")
                try? Data((matched ? "single-match" : "other").utf8).write(to: marker, options: .atomic)
                let durable = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("c-intent-files-observed")
                let wasObserved = FileManager.default.fileExists(atPath: durable.path)
                try? Data((wasObserved ? "duplicate" : (matched ? "single-match" : "other")).utf8).write(to: durable, options: .atomic)''').encode()
    return result
def maps(root,ref,fixture,audit,tail):
    git(root,"merge-base","--is-ancestor",BASE,ref)
    need(git(root,"show","-s","--format=%T",BASE).decode().strip()==TREE,"exact C source anchor")
    for p,h in PINS.items():need(sha(blob(root,BASE,p))==h,"exact source frozen hash");exact(root,ref,p,h)
    c=load(root,ref,COMBINED,"c_listening_combined35")
    third,prior,old,base,m,g,first=c.load(root,ref);initial,final=base.reconstruct(root,ref,fixture_bytes=False)
    need(len(final)==35 and initial==m["initial"] and {n:sha(v) for n,v in final.items()}==m["final"],"exact current combined35 product")
    need(sha(final[LAMP])==LAMP_POST and sha(final["DuoReader/ListeningIntent.swift"])=="3631bc8cbf8dd88b14a99d3d00a6d928ab78a1ed5371c67ea6a34904e5a1027e","exact C candidate")
    need(fixture==test_source(blob(root,ref,A06),tail),"exact real Files XCTest source")
    need(LIBRARY not in final and TEST not in final and g.blob(root,ref,TEST,True) is None,"distinct test/observer paths")
    result=observe_pickers(final,blob(root,ref,LIBRARY));result[LAMP]=instrument(final[LAMP],audit);result[TEST]=fixture
    initial.update({LIBRARY:PINS[LIBRARY],TEST:None})
    need(len(initial)==len(result)==37 and all(v==result[n] for n,v in final.items() if n not in (LAMP,SHELF)),"only passive diagnostics plus distinct native test")
    return old,g,initial,result
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=("check","prepare"));a.add_argument("--ref",required=True);args=a.parse_args();root=Path.cwd();d=root/DIR
    m=json.loads(exact(root,args.ref,DIR+"/manifest.json",MANIFEST_SHA))
    raws={p:exact(root,args.ref,DIR+"/"+p,m["inputs"][p]) for p in m["inputs"]}
    old,g,initial,final=maps(root,args.ref,raws["CListeningIntentTests.swift"],raws["IntentAudit.swift.in"],raws["ListenTail.swift.in"])
    need(m["case"]==CASE and m["initial"]==initial and m["final"]=={n:sha(v) for n,v in final.items()},"exact C source manifest")
    if args.mode=="prepare":
        class Overlay:
            def reconstruct(self,rr,rf):return initial,final
        old.prepare(root,args.ref,Overlay(),g)
    print("C_LISTENING_INTENT_SOURCE_ONLY_"+args.mode.upper()+" OK",flush=True)
if __name__=="__main__":main()
