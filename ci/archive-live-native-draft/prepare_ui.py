"""Dormant exact source generator. No product writes, native runner or CI."""
import ast,hashlib,subprocess
from pathlib import Path
BASE="a57f7ebd8e2a68eb06ad920723eb201a8fb225a3"
PINS={"ci/txt-passage-d09/FilesPassageTests.swift":"93822b946c6419ecfee5a75bee1c1c96ffbca853274b6127eba1011bb46fc9ac",
      "ci/duo-files-picker-draft/picker_prepare.py":"05e46975542b09d95505939fd88239ca1673d0bae415344f173a39bd461df7ec",
      "ci/share-persistence-draft/save_root.swift.txt":"02ba2a47cb855a17686b5ce71ec1faf3cf7e3b30de36f6632068487c8c0bc0c0",
      "ci/d09/Donor/Courier.swift":"e19ed3bee49633996e1e7336b91c725b6a6360ea4f271096a087dee42ff2d2d0",
      "ci/d09/Donor/project.yml":"eb5cb70cff8641a3cf0a106f1acd940ea0128990ed36f932211deaf00360d157",
      "DuoReader/LibraryView.swift":"34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1",
      "ci/archive-transaction-draft/archive-transaction.patch":"2f630c85f9e405e68a0e163ebaf9c2a61d68271df10541f9c3b1126153e01815",
      "ci/archive-transaction-followup-draft/archive-recovery-followup.patch":"b1dad5f98549829092706007fe98397160f2e87d22035313bff5c318e2411b4d"}
PRODUCT_POST={"DuoReader/ArchiveRecoveryPlan.swift":"e7eb4bba593b66d440fd4dd7ea153756126852410b93e208d46eb638270cc43f",
              "DuoReader/CollectionStore.swift":"da289e27d296b49c819cf2e617f30593a5001e723c9e00aa56db036751548ad4",
              "DuoReader/ArchiveFileCheck.swift":"da16708792f6deaa9a0f917ca13d86b0f911ea8850e9bb34274e5c304f75fbbd",
              "DuoReader/PersonalShelf.swift":"c81efd649bb8ae072b12d3f416740c247e23067eee3e7e5ebf5d6e42d9f79f29",
              "DuoReaderUITests/DrawerTests.swift":"5b09597bbaacfa6331a6ce3a4d77a9e7acfa372ce986aeaf0508c3cdbdd21935"}
CASE="DuoReaderUITests/ArchiveLiveRestoreTests/testArchiveRecoverRealTXT"
RENDER_POST={"DuoReaderUITests/ArchiveLiveRestoreTests.swift":"cffd286c072815958f4f28f85a90f794eb88844128c78e3da70e0e9eb037a743",
             "DuoReader/LibraryView.swift":"0e3b811e88c50f6cb61076520ee0299951b156764d75d3df935370ba43e6ce7b",
             "Donor/Courier.swift":"6740166c9a365ba8b4449452b562873f6db99833bd3a4f6e9034a32a4ab16498",
             "Donor/project.yml":"eb5cb70cff8641a3cf0a106f1acd940ea0128990ed36f932211deaf00360d157"}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def once(raw,a,b):
    need(raw.count(a)==1,"source anchor drift")
    return raw.replace(a,b,1)
def pinned(repo,name):
    p=repo/name;need(p.is_file() and not p.is_symlink(),"missing pinned source")
    raw=p.read_bytes();need(sha(raw)==PINS[name],"input drift "+name);return raw
def verify_candidate(candidate):
    candidate=Path(candidate)
    need(subprocess.check_output(["git","-C",str(candidate),"rev-parse","HEAD"],text=True).strip()==BASE,"candidate base drift")
    for path,digest in PRODUCT_POST.items():
        p=candidate/path;need(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==digest,"archive combined patch drift "+path)
    need(pinned(candidate,"DuoReader/LibraryView.swift") is not None,"observer input")
    status=subprocess.check_output(["git","-C",str(candidate),"status","--short","--untracked-files=all","--","DuoReader","DuoReaderUITests"],text=True)
    need({row[3:] for row in status.splitlines()}==set(PRODUCT_POST),"unexpected product changes")
def render(repo):
    repo=Path(repo)
    need(subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD:DuoReader"],text=True).strip()=="8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77","formal product tree drift")
    src={p:pinned(repo,p) for p in PINS}
    prefix=src["ci/txt-passage-d09/FilesPassageTests.swift"].decode().split("    private func atRoot(",1)[0]
    prefix=once(prefix,"final class FilesRootTests: XCTestCase","final class ArchiveLiveRestoreTests: XCTestCase")
    root=ast.parse(src["ci/duo-files-picker-draft/picker_prepare.py"].decode())
    vars=[n for n in root.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="READER_ROOT" for t in n.targets)]
    need(len(vars)==1,"semantic root anchor")
    helpers=ast.literal_eval(vars[0].value)
    save=src["ci/share-persistence-draft/save_root.swift.txt"].decode()
    need(save.count("    private func verifyOriginalSource(")==1,"save-only anchor")
    save=save.split("    private func verifyOriginalSource(",1)[0]
    route=(Path(__file__).parent/"ArchiveRoute.swift.in").read_text()
    # Log-only real callback copies; no source open, staging change, URL
    # forwarding, app seed or synthetic callback. Original two archive patches
    # do not touch LibraryView; never replace formal source.
    library=src["DuoReader/LibraryView.swift"].decode()
    library=once(library,"import SwiftUI\n","import SwiftUI\nimport OSLog\n")
    anchor="                collection.receive(urls)"
    added='''                let matched = urls.count == 1 && urls[0].isFileURL && urls[0].lastPathComponent == "OrbitHarbor.txt"
                let message = matched ? "D10|select|OrbitHarbor.txt|-" : "D10|invalid|-|-"
                Logger(subsystem: "com.jin.archive.probe", category: "callback").notice("\\(message, privacy: .public)")
'''
    library=once(library,anchor,added+anchor)
    donor=src["ci/d09/Donor/Courier.swift"].decode()
    donor=once(donor,"import UIKit\n","import UIKit\nimport OSLog\nimport CryptoKit\n")
    anchor='                parent.finish(url.standardizedFileURL != source.standardizedFileURL ? "saved" : "not-exported")'
    added='''                if url.standardizedFileURL != source.standardizedFileURL {
                    let digest = SHA256.hash(data: payload).map { String(format: "%02x", $0) }.joined()
                    let message = "D10|export|OrbitHarbor.txt|" + digest
                    Logger(subsystem: "com.jin.archive.probe", category: "callback").notice("\\(message, privacy: .public)")
                }
'''
    donor=once(donor,anchor,added+anchor)
    result={"DuoReaderUITests/ArchiveLiveRestoreTests.swift":(prefix+helpers+save+route).encode(),
            "DuoReader/LibraryView.swift":library.encode(),"Donor/Courier.swift":donor.encode(),
            "Donor/project.yml":src["ci/d09/Donor/project.yml"]}
    need({k:sha(v) for k,v in result.items()}==RENDER_POST,"diagnostic render drift")
    return result
