import Foundation
import CryptoKit

// Actual product plan/helper/model host tests. All files are synthetic donors
// created by the host script; no app/user state or native UI claims.
@main
enum ArchivePlanChecks {
    static func hash(_ raw: Data) -> String {
        SHA256.hash(data: raw).map { String(format: "%02x", $0) }.joined()
    }
    static func require(_ ok: Bool, _ reason: String) {
        precondition(ok, reason)
    }
    static func main() async throws {
        let fm = FileManager.default
        require(CommandLine.arguments.count == 4, "expected private root with actual TXT and EPUB donors")
        let root = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
        try fm.createDirectory(at: root, withIntermediateDirectories: false)
        let txt = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[2]))
        let epub = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[3]))
        let middle = Data("Independent archive ordering control".utf8)
        func make(_ bytes: Data, title: String, ext: String, group: String) throws -> OwnedVolume {
            let id = hash(bytes), file = id + "." + ext
            try bytes.write(to: root.appendingPathComponent(file), options: .atomic)
            return OwnedVolume(id: id,title: title, author: "Synthetic", file: file, source: nil,
                               hints: title, group: group, manual: true)
        }
        let a = try make(txt,title:"TXT",ext:"txt",group:"literature")
        let b = try make(epub,title:"EPUB",ext:"epub",group:"geography")
        let c = try make(middle,title:"Order",ext:"txt",group:"astronomy")
        let ids: Set<String> = [a.id,b.id]
        var original = CollectionIndex()
        original.volumes = [a,c,b]
        require(ArchiveRecoveryPlan.validHistory(original),"healthy group identities")
        var duplicateGroup=original;duplicateGroup.groups.append(duplicateGroup.groups[0])
        require(!ArchiveRecoveryPlan.validHistory(duplicateGroup),"duplicate group identity")
        var missingInbox=original;missingInbox.groups.removeAll { $0.id=="inbox" }
        require(!ArchiveRecoveryPlan.validHistory(missingInbox),"missing fallback group")
        var orphanedLive=original;orphanedLive.volumes[0].group="synthetic-missing-group"
        require(!ArchiveRecoveryPlan.validHistory(orphanedLive),"unmapped live group")
        var deletedAnchor=original;deletedAnchor.deleteGroup("maps")
        require(ArchiveRecoveryPlan.validHistory(deletedAnchor),"unused anchor may be removed")
        // Serialized pre-recycle-bin shape, not merely an in-memory CollectionIndex.
        // The initial public CollectionIndex encoded groups/volumes/automatic;
        // source is optional, and removed did not exist. Synthetic old values only.
        let legacyGroups: [[String: Any]] = [
            ["id":"inbox","name":"待整理","words":[String]()],
            ["id":"geography","name":"地理","words":["河流"]]
        ]
        func legacyRow(_ book: OwnedVolume, group: String, explicitNullSource: Bool) -> [String: Any] {
            var row: [String: Any] = ["id":book.id,"title":book.title,"author":book.author,
                "file":book.file,"hints":book.hints,"group":group,"manual":book.manual]
            if explicitNullSource { row["source"] = NSNull() }
            return row
        }
        let legacyRows = [legacyRow(a,group:"inbox",explicitNullSource:false),
                          legacyRow(b,group:"geography",explicitNullSource:true)]
        func legacyFixture(_ name: String, groups: [[String: Any]], rows: [[String: Any]],
                           removed: Any?, accepted: Bool, expectNil: Bool) throws {
            var fields: [String: Any] = ["groups":groups,"volumes":rows,"automatic":false]
            if let removed { fields["removed"] = removed }
            let raw = try JSONSerialization.data(withJSONObject: fields, options:[.sortedKeys])
            let file = root.appendingPathComponent("synthetic-legacy-" + name + ".json")
            try raw.write(to:file,options:.withoutOverwriting)
            let read = try Data(contentsOf:file)
            let decoded = try JSONDecoder().decode(CollectionIndex.self,from:read)
            require(decoded.volumes.map(\.id)==[a.id,b.id] && decoded.volumes.allSatisfy{$0.source==nil},
                    name+" exact legacy identity")
            require((decoded.removed==nil)==expectNil && decoded.bin.isEmpty && !decoded.automatic,
                    name+" legacy removed/default semantics")
            require(ArchiveRecoveryPlan.validHistory(decoded)==accepted &&
                    ArchiveRecoveryPlan.canArchive([a.id],in:decoded)==accepted,
                    name+" group/route admission")
            require(ArchiveRecoveryPlan([a.id],in:decoded,generation:UUID())==nil,
                    name+" no fabricated archive")
            let after = try Data(contentsOf:file)
            require(after==raw,name+" host read-only raw manifest")
        }
        try legacyFixture("absent",groups:legacyGroups,rows:legacyRows,removed:nil,accepted:true,expectNil:true)
        try legacyFixture("null",groups:legacyGroups,rows:legacyRows,removed:NSNull(),accepted:true,expectNil:true)
        try legacyFixture("empty",groups:legacyGroups,rows:legacyRows,removed:[Any](),accepted:true,expectNil:false)
        try legacyFixture("duplicate-group",groups:legacyGroups+[legacyGroups[1]],rows:legacyRows,
                          removed:nil,accepted:false,expectNil:true)
        let inboxFreeRows = [legacyRow(a,group:"geography",explicitNullSource:false),legacyRows[1]]
        try legacyFixture("missing-inbox",groups:[legacyGroups[1]],rows:inboxFreeRows,
                          removed:nil,accepted:false,expectNil:true)
        let orphanRows = [legacyRows[0],legacyRow(b,group:"legacy-missing",explicitNullSource:true)]
        try legacyFixture("orphaned-live",groups:legacyGroups,rows:orphanRows,
                          removed:nil,accepted:false,expectNil:true)
        var deletedOccupiedAnchor = original
        deletedOccupiedAnchor.deleteGroup("literature")
        let deletedOccupiedWire = try JSONEncoder().encode(deletedOccupiedAnchor)
        let deletedOccupied = try JSONDecoder().decode(CollectionIndex.self,from:deletedOccupiedWire)
        require(ArchiveRecoveryPlan.validHistory(deletedOccupied) &&
                deletedOccupied.volumes.first(where:{$0.id==a.id})?.group=="inbox" &&
                deletedOccupied.volumes.first(where:{$0.id==a.id})?.manual==false &&
                !deletedOccupied.groups.contains(where:{$0.id=="literature"}),
                "serialized legitimate occupied anchor deletion remaps live book")
        require(ArchiveRecoveryPlan.canArchive(ids,in:original),"archive exact selection")
        require(!ArchiveRecoveryPlan.canArchive([a.id,"absent"],in:original),"partial stale archive")
        require(!ArchiveRecoveryPlan.canArchive([],in:original),"empty archive")
        var archived=original
        archived.archive(ids)
        require(archived.volumes.map(\.id)==[c.id] && archived.bin.map(\.id)==[a.id,b.id],"actual model archive")
        let token=UUID()
        guard let plan=ArchiveRecoveryPlan(ids,in:archived,generation:token) else { fatalError("valid plan missing") }
        func proofs(_ plan: ArchiveRecoveryPlan) throws -> [ArchiveFileCheck.Proof] {
            try plan.originals.map { try ArchiveFileCheck.verify(root:root,id:$0.0,file:$0.1) }
        }
        let first=try proofs(plan)
        let manifest=root.appendingPathComponent("index.json")
        let originalManifest=try JSONEncoder().encode(archived)
        try originalManifest.write(to:manifest,options:.atomic)
        var current=archived
        var calls=0
        func publish(_ candidate:CollectionIndex)->Bool {
            calls += 1
            do {
                try JSONEncoder().encode(candidate).write(to:manifest,options:.atomic)
                current=candidate
                return true
            } catch { return false }
        }
        func unchanged(_ label:String) throws {
            require(calls==0,label+" invoked publication")
            let bytes=try Data(contentsOf:manifest)
            require(bytes==originalManifest,label+" changed durable archive")
            require(current.volumes.map(\.id)==[c.id] && current.bin.map(\.id)==[a.id,b.id],label+" changed catalog")
        }
        require(plan.commit(current:current,generation:UUID(),proofs:first,root:root,publish:publish) == .stale,"stale generation")
        var mutated=archived
        mutated.groups[0].name="Changed"
        require(plan.commit(current:mutated,generation:token,proofs:first,root:root,publish:publish) == .stale,"uncounted catalog mutation")
        require(plan.commit(current:current,generation:token,proofs:Array(first.reversed()),root:root,publish:publish) == .stale,"swapped proofs")
        require(plan.commit(current:current,generation:token,proofs:[first[0],first[0]],root:root,publish:publish) == .stale,"duplicate proof")
        require(plan.commit(current:current,generation:token,proofs:[first[0]],root:root,publish:publish) == .stale,"partial proof")
        require(ArchiveRecoveryPlan([a.id,"absent"],in:archived,generation:token)==nil,"partial restore selection")
        var duplicate=archived;duplicate.removed!.append(duplicate.bin[0])
        require(!ArchiveRecoveryPlan.validHistory(duplicate) && ArchiveRecoveryPlan([b.id],in:duplicate,generation:token)==nil,"unrelated duplicate bin")
        duplicate=archived;duplicate.volumes.append(a)
        require(!ArchiveRecoveryPlan.validHistory(duplicate) && !ArchiveRecoveryPlan.canArchive([c.id],in:duplicate),"live/bin overlap")
        duplicate=archived;duplicate.volumes.append(c)
        require(!ArchiveRecoveryPlan.validHistory(duplicate),"duplicate live")
        try unchanged("selection and stale proofs")
        let aPath=root.appendingPathComponent(a.file),bPath=root.appendingPathComponent(b.file)
        var changed=txt;changed[changed.startIndex] ^= 1
        try changed.write(to:aPath,options:.atomic)
        require(plan.commit(current:current,generation:token,proofs:first,root:root,publish:publish) == .stale,"same-length changed original")
        do { _=try proofs(plan);fatalError("accepted corrupt original") } catch ArchiveFileCheck.Failure.changed {}
        let stillChanged=try Data(contentsOf:aPath)
        require(stillChanged==changed,"corrupt original replaced")
        try txt.write(to:aPath,options:.atomic)
        let epubProof=try proofs(plan)
        var zipChanged=epub
        guard let header=zipChanged.range(of:Data([0x50,0x4b,0x01,0x02])) else { fatalError("missing donor ZIP central header") }
        zipChanged[header.lowerBound+12] ^= 1 // ZIP central metadata, same length and unchanged XML
        try zipChanged.write(to:bPath,options:.atomic)
        require(plan.commit(current:current,generation:token,proofs:epubProof,root:root,publish:publish) == .stale,"same-length valid EPUB change")
        do { _=try proofs(plan);fatalError("accepted changed EPUB") } catch ArchiveFileCheck.Failure.changed {}
        let untouchedZIP=try Data(contentsOf:bPath)
        require(untouchedZIP==zipChanged,"changed ZIP original replaced")
        try fm.removeItem(at:bPath) // synthetic fixture only
        do { _=try proofs(plan);fatalError("accepted missing original") } catch ArchiveFileCheck.Failure.missing {}
        try unchanged("corrupt or missing")
        // Healthy individual restore is permitted despite unrelated missing file.
        let single=ArchiveRecoveryPlan([a.id],in:archived,generation:token)!
        let singleProof=try proofs(single)
        var individual:CollectionIndex?
        require(single.commit(current:archived,generation:token,proofs:singleProof,root:root,publish:{individual=$0;return true}) == .restored,"healthy individual")
        require(individual?.volumes.map(\.id)==[a.id,c.id] && individual?.bin.map(\.id)==[b.id],"individual model scope")
        let donor=URL(fileURLWithPath:CommandLine.arguments[3])
        try ArchiveFileCheck.refillMissing(root:root,id:b.id,file:b.file,incoming:donor)
        let refilled=try Data(contentsOf:bPath), donorAfter=try Data(contentsOf:donor)
        require(refilled==epub && donorAfter==epub,"exact duplicate refill preserves donor")
        let fresh=try proofs(plan)
        // Manifest publication failure uses the real atomic Data.write against a
        // nonexistent parent; publication is invoked once, existing manifest
        // and current index must remain unchanged. Store.change uses same
        // write-before-publish ordering; full app native path remains separate.
        let failed=plan.commit(current:current,generation:token,proofs:fresh,root:root,publish:{ candidate in
            calls += 1
            do {
                try JSONEncoder().encode(candidate).write(to:root.appendingPathComponent("absent/index.json"),options:.atomic)
                fatalError("expected publication failure")
            } catch { return false }
        })
        require(failed == .publicationFailed && calls == 1,"rollback/publication invocation count")
        calls=0;try unchanged("manifest publication failure")
        let canceled=await Task {
            withUnsafeCurrentTask { $0?.cancel() }
            return plan.commit(current:archived,generation:token,proofs:fresh,root:root,publish:{_ in fatalError("cancelled publication")})
        }.value
        require(canceled == .stale,"cancelled commit")
        // Incoming duplicate is independently checked against actual bytes and
        // format; a same-length change during await must not consume or restore.
        let staged=root.appendingPathComponent("staged.txt")
        try txt.write(to:staged,options:.atomic)
        require(ArchiveRecoveryPlan.acceptsDuplicate(a,id:a.id,incoming:staged),"same format")
        require(!ArchiveRecoveryPlan.acceptsDuplicate(a,id:a.id,incoming:root.appendingPathComponent("staged.epub")),"wrong format")
        let incoming=try ArchiveFileCheck.verifyIncoming(staged,id:a.id,file:a.file)
        require(ArchiveFileCheck.stillMatchesIncoming(staged,proof:incoming),"fresh incoming")
        try changed.write(to:staged,options:.atomic)
        require(!ArchiveFileCheck.stillMatchesIncoming(staged,proof:incoming),"stale incoming stamp")
        require(single.commit(current:archived,generation:token,proofs:try proofs(single),root:root,incoming:(staged,incoming),publish:publish) == .stale,"stale incoming must not restore")
        let retained=try Data(contentsOf:staged)
        require(retained==changed,"changed staging deleted")
        try unchanged("incoming stale")
        try txt.write(to:staged,options:.atomic)
        let freshIncoming=try ArchiveFileCheck.verifyIncoming(staged,id:a.id,file:a.file)
        var validDuplicate:CollectionIndex?
        require(single.commit(current:archived,generation:token,proofs:try proofs(single),root:root,incoming:(staged,freshIncoming),publish:{validDuplicate=$0;return true}) == .restored,"exact incoming duplicate")
        require(validDuplicate?.volumes.filter{$0.id==a.id}.count==1,"duplicate history")
        // Deleted group only falls back after a fresh plan is created.
        var regrouped=archived;regrouped.deleteGroup("geography")
        require(ArchiveRecoveryPlan.validHistory(regrouped),"archived former group may be absent")
        let regroupedWire = try JSONEncoder().encode(regrouped)
        regrouped = try JSONDecoder().decode(CollectionIndex.self,from:regroupedWire)
        require(ArchiveRecoveryPlan.validHistory(regrouped) &&
                regrouped.bin.first(where:{$0.id==b.id})?.book.group=="geography" &&
                !regrouped.groups.contains(where:{$0.id=="geography"}),
                "serialized archive keeps historical deleted group")
        let regroupToken=UUID(),regroupPlan=ArchiveRecoveryPlan(ids,in:regrouped,generation:regroupToken)!
        var grouped:CollectionIndex?
        require(regroupPlan.commit(current:regrouped,generation:regroupToken,proofs:try proofs(regroupPlan),root:root,publish:{grouped=$0;return true}) == .restored,"fresh group fallback")
        require(grouped?.volumes.first(where:{$0.id==a.id})?.manual==true,"surviving explicit group")
        require(grouped?.volumes.first(where:{$0.id==b.id})?.group=="inbox" && grouped?.volumes.first(where:{$0.id==b.id})?.manual==false,"deleted group fallback")
        require(plan.commit(current:current,generation:token,proofs:try proofs(plan),root:root,publish:publish) == .restored,"healthy atomic publish")
        require(calls==1 && current.volumes.map(\.id)==[a.id,c.id,b.id] && current.bin.isEmpty,"restored one time exact order")
        let disk=try JSONDecoder().decode(CollectionIndex.self,from:Data(contentsOf:manifest))
        require(disk.volumes==current.volumes && disk.bin.isEmpty,"durable publication")
        require(ArchiveRecoveryPlan(ids,in:current,generation:UUID())==nil,"repeat restore refused")
        let finalTXT=try Data(contentsOf:aPath),finalEPUB=try Data(contentsOf:bPath)
        require(finalTXT==txt && finalEPUB==epub,"original bytes unchanged after commit")
        print("ARCHIVE_RECOVERY_PLAN_HOST_OK")
    }
}
