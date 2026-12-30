import Foundation
import Glibc

@main struct D04PDFIdentityStageChecks {
    typealias T=D04FixtureImportTransaction
    static let aHash="dcecc5d59705c32a3e84977ed75a716a196e79b97823b71c874b6d867e92aee7"
    static let bHash="44d1d3e2d157d94b5040d0cee88837297365003f3de7ba65496946f0eff314b2"
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("D04_PDF_IDENTITY_FAIL code="+code+"\n").utf8))
        fatalError("bounded synthetic PDF identity fixture")
    }
    static func stage(_ code:String) {
        FileHandle.standardOutput.write(Data(("D04_PDF_IDENTITY_STAGE "+code+"\n").utf8))
    }
    static func require(_ condition:Bool,_ code:String) { guard condition else{fail(code)} }
    @MainActor static func fresh(_ body:(URL,T)throws->Void)throws {
        let root=URL(fileURLWithPath:"/tmp/duo-d04-fixture-"+UUID().uuidString,isDirectory:true)
        let fm=FileManager.default
        guard !fm.fileExists(atPath:root.path) else{fail("fresh")}
        try fm.createDirectory(at:root,withIntermediateDirectories:false,attributes:[.posixPermissions:0o700])
        defer{try? fm.removeItem(at:root)}
        try body(root,T(root:root))
    }
    static func file(_ root:URL,_ name:String)->URL { root.appendingPathComponent(name) }
    static func seed(_ root:URL,_ bytes:Data)throws { try bytes.write(to:file(root,"incoming.pdf"),options:[]) }
    static func names(_ root:URL)throws->Set<String> { Set(try FileManager.default.contentsOfDirectory(atPath:root.path)) }
    static func inode(_ file:URL)throws->UInt64 {
        var st=stat();guard lstat(file.path,&st)==0 else{fail("stat")};return UInt64(st.st_ino)
    }
    static func digest(_ data:Data)throws->String { try D04FixtureSHA.digest(data).map{String(format:"%02x",$0)}.joined() }
    @MainActor static func main()throws {
        stage("inputs")
        let args=CommandLine.arguments
        guard args.count==3 else{fail("args")}
        let aURL=URL(fileURLWithPath:args[1]),bURL=URL(fileURLWithPath:args[2])
        let a=try Data(contentsOf:aURL),b=try Data(contentsOf:bURL)
        require(try a.count==150675 && b.count==47038 && a != b && digest(a)==aHash && digest(b)==bHash,"inputs")
        stage("twoPending")
        try fresh { root,t in
            try seed(root,a)
            let c=try t.capture(t.openSource(),expectedDigest:aHash)
            let delayed=try t.capture(t.openSource(),expectedDigest:aHash)
            require(t.fixtureNestedEntryIsRejected() && c.bytes==a && c.digest==aHash,"candidate")
            require(t.publish(c) == .stagedIdentityOnly && t.publications==1,"stageA")
            let aPending=file(root,aHash+".pdf.pending"),aIdentity=try inode(aPending)
            let source=file(root,"incoming.pdf"),replacement=file(root,"swap.pdf")
            try b.write(to:replacement)
            require(rename(replacement.path,source.path)==0,"replace")
            require(t.publish(delayed) == .rejected(.source),"delayed")
            let cb=try t.capture(t.openSource(),expectedDigest:bHash)
            require(cb.bytes==b && cb.digest==bHash && t.publish(cb) == .stagedIdentityOnly,"stageB")
            let bPending=file(root,bHash+".pdf.pending")
            let ar=try Data(contentsOf:aPending),br=try Data(contentsOf:bPending)
            require(try ar==a && br==b && digest(ar)==aHash && digest(br)==bHash &&
                    inode(aPending)==aIdentity && inode(aPending) != inode(bPending) && t.publications==2,"readback")
            require(try names(root)==["incoming.pdf",aHash+".pdf.pending",bHash+".pdf.pending"],"pendingOnly")
            require(t.publish(cb) == .rejected(.stale),"oneUse")
        }
        stage("wrongIdentity")
        try fresh { root,t in
            try seed(root,a)
            do{_ = try t.capture(t.openSource(),expectedDigest:bHash);fail("wrongDigest")}
            catch T.Stop.source {}
            catch{fail("wrongClass")}
            var sameLength=a
            sameLength[sameLength.count-2]^=1
            try sameLength.write(to:file(root,"incoming.pdf"),options:[])
            require(sameLength.count==a.count && sameLength != a,"mutation")
            do{_ = try t.capture(t.openSource(),expectedDigest:aHash);fail("mutatedDigest")}
            catch T.Stop.source {}
            catch{fail("wrongClass")}
            require(try t.publications==0 && names(root)==["incoming.pdf"],"noStage")
        }
        stage("sameBytes")
        try fresh { root,t in
            try seed(root,a)
            let c=try t.capture(t.openSource(),expectedDigest:aHash),source=file(root,"incoming.pdf"),replacement=file(root,"same.pdf")
            let before=try inode(source)
            try a.write(to:replacement)
            require(rename(replacement.path,source.path)==0,"sameRename")
            require(try inode(source) != before && Data(contentsOf:source)==a,"sameRename")
            require(t.publish(c) == .rejected(.source) && t.publications==0,"sameInode")
            require(try names(root)==["incoming.pdf"],"sameInode")
        }
        stage("shortRead")
        try fresh { root,t in
            try seed(root,b)
            let handle=try t.openSource()
            require(truncate(file(root,"incoming.pdf").path,off_t(b.count-1))==0,"truncate")
            do{_ = try t.capture(handle,expectedDigest:bHash);fail("shortAccepted")}
            catch T.Stop.shortRead {}
            catch{fail("shortClass")}
            require(try t.publications==0 && names(root)==["incoming.pdf"],"short")
        }
        stage("collision")
        for existing in [b,a] {
            try fresh { root,t in
                try seed(root,a)
                let c=try t.capture(t.openSource(),expectedDigest:aHash),dest=file(root,aHash+".pdf.pending")
                try existing.write(to:dest)
                let before=try inode(dest)
                require(t.publish(c) == .rejected(.collision) && t.publications==0,"collision")
                require(try inode(dest)==before && Data(contentsOf:dest)==existing,"collisionBytes")
                require(try names(root)==["incoming.pdf",aHash+".pdf.pending"],"collisionMembers")
                do{_ = try t.openSource();fail("collisionReopen")}
                catch T.Stop.stale {}
                catch{fail("collisionReopen")}
            }
        }
        stage("membership")
        try fresh { root,t in
            try seed(root,b)
            let c=try t.capture(t.openSource(),expectedDigest:bHash)
            require(t.retire() && t.recover() && t.publish(c) == .rejected(.stale),"membership")
            require(try t.publications==0 && names(root)==["incoming.pdf"],"membership")
            let current=try t.capture(t.openSource(),expectedDigest:bHash)
            require(t.publish(current) == .stagedIdentityOnly && t.publications==1,"newMembership")
        }
        stage("symlink")
        try fresh { root,t in
            let alt=file(root,"other.pdf"),source=file(root,"incoming.pdf")
            try a.write(to:alt)
            require(symlink(alt.path,source.path)==0,"symlinkSetup")
            do{_ = try t.openSource();fail("symlinkAccepted")}
            catch T.Stop.source {}
            catch{fail("symlinkClass")}
            require(try t.publications==0 && names(root)==["incoming.pdf","other.pdf"],"symlink")
        }
        require(try Data(contentsOf:aURL)==a && Data(contentsOf:bURL)==b,"originals")
        stage("complete")
        FileHandle.standardOutput.write(Data("D04_PDF_STAGED_IDENTITY_ONLY_OK\n".utf8))
    }
}
