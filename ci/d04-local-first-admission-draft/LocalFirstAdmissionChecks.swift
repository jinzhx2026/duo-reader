// Synthetic immutable proposed manifest only. No canonical catalog/CAS or stage release.
import Foundation
import Glibc
@main struct LocalFirstAdmissionChecks {
    enum Fault:Error {case invalid}
    enum Format:String {case html,htm,csv,tsv,json}
    enum Result:Equatable {case proposed,duplicateHold,formatConflict,binHold,rejected,sourceConflict,orphanHold,stageHold,generationHold,digestHold}
    struct Snapshot:Codable {let generation:Int;let index:CollectionIndex}
    struct Stage {
        let request:UUID; let format:Format; let bytes:Data
        let ticket:PendingFixtureStore.Ticket;let id:String
    }
    static func encode(_ snapshot:Snapshot)throws -> Data {
        let encoder=JSONEncoder();encoder.outputFormatting=[.sortedKeys];return try encoder.encode(snapshot)
    }
    static func volume(_ id:String,_ ext:String)->OwnedVolume {
        OwnedVolume(id:id,title:"Synthetic",author:"作者未标注",file:id+"."+ext,source:nil,hints:"Synthetic",group:"inbox",manual:false)
    }
    @MainActor static func main()throws {
        guard CommandLine.arguments.count==2 else {throw Fault.invalid}
        let inputs=URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true)
        let hashes=try JSONDecoder().decode([String:String].self,from:Data(contentsOf:inputs.appendingPathComponent("hashes.json")))
        var count=0
        func run(_ name:String,_ format:Format,_ scenario:String,_ expected:Result)throws {
            guard let id=hashes[name],id.count==64 else {throw Fault.invalid}
            let raw=try Data(contentsOf:inputs.appendingPathComponent(name))
            var template=Array("/tmp/duo-record-file.XXXXXX".utf8CString)
            guard let dir=template.withUnsafeMutableBufferPointer({ b -> String? in
                guard let base=b.baseAddress,let path=mkdtemp(base) else{return nil};return String(cString:path)
            }) else {throw Fault.invalid}
            let root=URL(fileURLWithPath:dir,isDirectory:true)
            defer {try? FileManager.default.removeItem(at:root)}
            let src=root.appendingPathComponent("copy",isDirectory:true)
            let pendingRoot=root.appendingPathComponent("pending-root",isDirectory:true)
            for d in [src,pendingRoot] {guard d.path.withCString({mkdir($0,0o700)})==0 else {throw Fault.invalid}}
            let selected=src.appendingPathComponent("selected."+format.rawValue)
            try raw.write(to:selected)
            guard selected.path.withCString({chmod($0,0o600)})==0,
                  let input=StrictCopiedSourceRead.Format(rawValue:format.rawValue),
                  let output=PendingFixtureStore.Format(rawValue:format.rawValue) else {throw Fault.invalid}
            let fd=pendingRoot.path.withCString{open($0,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)}
            guard fd>=0 else {throw Fault.invalid};defer {_=close(fd)}
            let store=try PendingFixtureStore(ownedSyntheticParent:fd)
            let request=UUID()
            let bytes=try StrictCopiedSourceRead.capture(selected,format:input,trustedRoot:src)
            guard raw==bytes else {throw Fault.invalid}
            let ticket=try store.stage(request:request,format:output,bytes:bytes)
            let stage=Stage(request:request,format:format,bytes:bytes,ticket:ticket,id:id)
            let leaf=pendingRoot.appendingPathComponent("AdmissionPending").appendingPathComponent(request.uuidString.lowercased()+"."+format.rawValue)
            // Fixture's digest is independently computed and checked by host over exact mounted donor;
            // this equality binds the actual captured/staged Data, not a Swift crypto authority.
            let base=try IsolatedNoReplaceFile(path:dir,member:.catalogBase)
            let original=try IsolatedNoReplaceFile(path:dir,member:.original)
            let next=try IsolatedNoReplaceFile(path:dir,member:.catalogNext)
            var index=CollectionIndex()
            switch scenario {
            case "duplicate": index.volumes=[volume(id,format.rawValue)]
            case "cross": index.volumes=[volume(id,"txt")]
            case "bin": index.volumes=[volume(id,format.rawValue)];index.archive([id])
            default: break
            }
            let before=Snapshot(generation:7,index:index)
            let beforeRaw=try encode(before)
            let baseline=try base.publishNoReplace(beforeRaw)
            if scenario=="source-conflict" {_=try original.publishNoReplace(Data("different existing bytes".utf8))}
            if scenario=="replaced-stage" {
                // Deliberate synthetic inode replacement with identical bytes only.
                try FileManager.default.moveItem(at:leaf,to:leaf.appendingPathExtension("held"))
                try raw.write(to:leaf);guard leaf.path.withCString({chmod($0,0o600)})==0 else {throw Fault.invalid}
            }
            func propose(expectedGeneration:Int,expectedDigest:String)throws -> Result {
                guard store.retainedObservation(stage.ticket) else {return .stageHold}
                guard stage.id==expectedDigest,stage.bytes==raw else {return .digestHold}
                guard try base.readCurrent()==baseline else {return .generationHold}
                let current=try JSONDecoder().decode(Snapshot.self,from:baseline.raw)
                guard current.generation==expectedGeneration else {return .generationHold}
                let live=current.index.volumes.filter{$0.id==stage.id},bin=current.index.bin.filter{$0.id==stage.id}
                if !bin.isEmpty {return .binHold}
                if !live.isEmpty {return live.count==1 && live[0].file==stage.id+"."+stage.format.rawValue ? .duplicateHold : .formatConflict}
                do {
                    switch stage.format {
                    case .html,.htm:
                        guard case .source(let s)=try LocalHTMLPreview.prepare(stage.bytes),s.utf8.elementsEqual(stage.bytes) else {return .rejected}
                    case .csv,.tsv:
                        guard case .source(let s)=try LocalDelimitedPreview.prepare(stage.bytes,format:stage.format == .csv ? .csv : .tsv),s.utf8.elementsEqual(stage.bytes) else {return .rejected}
                    case .json:
                        guard case .source(let s)=try LocalJSONPreview.prepare(stage.bytes),s.utf8.elementsEqual(stage.bytes) else {return .rejected}
                    }
                } catch {return .rejected}
                guard store.retainedObservation(stage.ticket),try base.readCurrent()==baseline else {return .stageHold}
                let published:IsolatedNoReplaceFile.Image
                do {published=try original.publishNoReplace(stage.bytes)}
                catch IsolatedNoReplaceFile.Fault.destinationExists {return .sourceConflict}
                guard try original.readCurrent()==published,published.raw==stage.bytes else {return .orphanHold}
                // Known injection of a stop after immutable original publication; not a real crash.
                if scenario=="stop-after-original" {return .orphanHold}
                guard store.retainedObservation(stage.ticket),try base.readCurrent()==baseline else {return .orphanHold}
                var proposed=current.index
                proposed.volumes.insert(volume(stage.id,stage.format.rawValue),at:0)
                let newRaw=try encode(Snapshot(generation:expectedGeneration+1,index:proposed))
                let receipt=try next.publishNoReplace(newRaw)
                guard try next.readCurrent()==receipt,receipt.raw==newRaw,
                      try original.readCurrent()==published,try base.readCurrent()==baseline,
                      store.retainedObservation(stage.ticket) else {return .orphanHold}
                // No stage release and no actual catalog publication. Proposed file immutable only.
                return .proposed
            }
            let actual=try propose(expectedGeneration:scenario=="generation" ? 6 : 7,
                                   expectedDigest:scenario=="digest" ? String(repeating:"0",count:64):id)
            guard actual==expected,try base.readCurrent()==baseline,
                  try Data(contentsOf:selected)==raw,try Data(contentsOf:leaf)==raw else {throw Fault.invalid}
            let reopenedOriginal=try IsolatedNoReplaceFile(path:dir,member:.original)
            let reopenedNext=try IsolatedNoReplaceFile(path:dir,member:.catalogNext)
            switch actual {
            case .proposed:
                let recovered=try JSONDecoder().decode(Snapshot.self,from:reopenedNext.readCurrent().raw)
                guard recovered.generation==8,recovered.index.volumes==[volume(id,format.rawValue)],
                      recovered.index.bin.isEmpty,try reopenedOriginal.readCurrent().raw==raw,
                      store.retainedObservation(stage.ticket) else {throw Fault.invalid}
            case .orphanHold:
                guard case .absent=try reopenedNext.presence(),try reopenedOriginal.readCurrent().raw==raw,
                      store.retainedObservation(stage.ticket) else {throw Fault.invalid}
            case .sourceConflict:
                guard case .absent=try reopenedNext.presence(),
                      try reopenedOriginal.readCurrent().raw==Data("different existing bytes".utf8),
                      store.retainedObservation(stage.ticket) else {throw Fault.invalid}
            default:
                guard case .absent=try reopenedOriginal.presence(),case .absent=try reopenedNext.presence() else {throw Fault.invalid}
                if actual == .stageHold {
                    guard !store.retainedObservation(stage.ticket),try Data(contentsOf:leaf.appendingPathExtension("held"))==raw else {throw Fault.invalid}
                } else {guard store.retainedObservation(stage.ticket) else {throw Fault.invalid}}
            }
            count+=1
        }
        try run("good.html",.html,"normal",.proposed)
        try run("good.csv",.csv,"normal",.proposed)
        try run("good.json",.json,"normal",.proposed)
        try run("good.csv",.csv,"duplicate",.duplicateHold)
        try run("good.csv",.tsv,"cross",.formatConflict)
        try run("good.json",.json,"bin",.binHold)
        try run("good.json",.json,"digest",.digestHold)
        try run("good.json",.json,"replaced-stage",.stageHold)
        try run("malformed.json",.json,"malformed",.rejected)
        try run("good.html",.html,"generation",.generationHold)
        try run("good.csv",.csv,"source-conflict",.sourceConflict)
        try run("good.json",.json,"stop-after-original",.orphanHold)
        guard count==12 else {throw Fault.invalid}
        print("D04 LOCAL FIRST ADMISSION PROPOSED MANIFEST SYNTHETIC OK 12")
    }
}
