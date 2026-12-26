"""Render passive log-only observer source copies, never apply to product.
Needed because current formal picker callback has no independently readable event.
Review/render only; no Swift compile or native observer verification.
"""
from pathlib import Path
import hashlib

PINS={
"DuoReader/PersonalShelf.swift":"baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89",
"ci/d09/Donor/Courier.swift":"e19ed3bee49633996e1e7336b91c725b6a6360ea4f271096a087dee42ff2d2d0",
"ci/epub-d09/Courier.swift":"1057514e8ae62fd94c7deec1794ccd7d3ca63cab8dd3c81ee49fe6394e50910a"}
def once(s,a,b):
    if s.count(a)!=1:raise ValueError("observer anchor drift")
    return s.replace(a,b,1)
def render(repo):
    src={}
    for name,expected in PINS.items():
        raw=(Path(repo)/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError("observer input drift")
        src[name]=raw.decode()
    shelf=src["DuoReader/PersonalShelf.swift"]
    shelf=once(shelf,"import UIKit\n","import UIKit\nimport OSLog\n")
    old="            resolve(urls)"
    new="""            // Passive diagnostic: no source open, mutation or navigation.
            let known = ["OrbitHarbor.txt", "PocketOrbit.epub"]
            let name = urls.count == 1 && urls[0].isFileURL && known.contains(urls[0].lastPathComponent)
                ? urls[0].lastPathComponent : "invalid"
            let event = name == "invalid" ? "invalid" : "import"
            let message = "K2|" + event + "|" + name + "|-"
            Logger(subsystem: "com.jin.knowledge.probe", category: "callback").notice("\\(message, privacy: .public)")
            resolve(urls)"""
    shelf=once(shelf,old,new)
    result={"DuoReader/PersonalShelf.swift":shelf.encode()}
    for key,path in (("txt","ci/d09/Donor/Courier.swift"),("epub","ci/epub-d09/Courier.swift")):
        s=src[path]
        s=once(s,"import UIKit\n","import UIKit\nimport OSLog\nimport CryptoKit\n")
        # The export callback is emitted only for a real new external destination;
        # the independently reopened byte hash follows from the actual Files URL.
        old='                parent.finish(url.standardizedFileURL != source.standardizedFileURL ? "saved" : "not-exported")'
        payload='payload' if key=="txt" else 'payload ?? Data()'
        new=f'''                if url.standardizedFileURL != source.standardizedFileURL {{
                    let digest = SHA256.hash(data: {payload}).map {{ String(format: "%02x", $0) }}.joined()
                    let message = "K2|export|" + filename + "|" + digest
                    Logger(subsystem: "com.jin.knowledge.probe", category: "callback").notice("\\(message, privacy: .public)")
                }}
'''+old
        s=once(s,old,new)
        old='            parent.finish((try? Data(contentsOf: url)) == payload ? "bytes-confirmed" : "mismatch")'
        new='''            let actual = try? Data(contentsOf: url)
            if let actual, actual == payload {
                let digest = SHA256.hash(data: actual).map { String(format: "%02x", $0) }.joined()
                let message = "K2|reopen|" + filename + "|" + digest
                Logger(subsystem: "com.jin.knowledge.probe", category: "callback").notice("\\(message, privacy: .public)")
            }
            parent.finish(actual == payload ? "bytes-confirmed" : "mismatch")'''
        s=once(s,old,new)
        result[key+"/Courier.swift"]=s.encode()
    return result
