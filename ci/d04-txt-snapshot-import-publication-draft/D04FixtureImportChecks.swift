import Foundation
import Glibc

@main struct D04FixtureImportChecks {
    typealias T=D04FixtureImportTransaction
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("D04_IMPORT_FIXTURE_FAIL code="+code+"\n").utf8))
        fatalError("bounded synthetic import fixture")
    }
    static func stage(_ code:String) {
        FileHandle.standardOutput.write(Data(("D04_IMPORT_FIXTURE_STAGE "+code+"\n").utf8))
    }
    static func require(_ condition:Bool,_ code:String) {
        guard condition else{fail(code)}
    }
    @MainActor static func fresh(_ body:(URL,T)throws->Void)throws {
        let root=URL(fileURLWithPath:"/tmp/duo-d04-fixture-"+UUID().uuidString,isDirectory:true)
        let fm=FileManager.default
        guard !fm.fileExists(atPath:root.path) else{fail("fresh")}
        try fm.createDirectory(at:root,withIntermediateDirectories:false,attributes:[.posixPermissions:0o700])
        defer { try? fm.removeItem(at:root) }
        try body(root,T(root:root))
    }
    static func file(_ root:URL,_ name:String)->URL { root.appendingPathComponent(name) }
    static let old=Data("原文 第一段。\nOrbit old ending.\n".utf8)
    static let other=Data("原文 第二段。\nOrbit new ending.\n".utf8)
    static func seed(_ root:URL,_ bytes:Data=old)throws { try bytes.write(to:file(root,"incoming.txt"),options:[]) }
    static func names(_ root:URL)throws->Set<String> {
        Set(try FileManager.default.contentsOfDirectory(atPath:root.path))
    }
    static func inode(_ file:URL)throws->UInt64 {
        var st=stat();guard lstat(file.path,&st)==0 else{fail("stat")};return UInt64(st.st_ino)
    }
    @MainActor static func main()throws {
        stage("positive")
        // Successful genuine no-replace publication from exact stock bytes.
        try fresh { root,t in
            try seed(root)
            let opened=try t.openSource(),c=try t.capture(opened),dest=file(root,c.digest+".txt")
            require(c.bytes==old && c.paragraphs==["原文 第一段。","Orbit old ending."] && c.digest.count==64,"parse")
            require(t.fixtureNestedEntryIsRejected(),"nested")
            require(t.publish(c) == .acknowledged,"ack")
            let bytes=try Data(contentsOf:dest)
            let hash=try D04FixtureSHA.digest(bytes).map{String(format:"%02x",$0)}.joined()
            require(bytes==old && hash==c.digest && t.publications==1,"readback")
            require(try names(root)==["incoming.txt",c.digest+".txt"],"members")
            require(t.publish(c) == .rejected(.stale) && t.publications==1,"oneUse")
        }
        stage("changedBytes")
        // Actual same-path replacement after a valid capture. Snapshot arm
        // remains original while historical path arm reads alternate text;
        // publication must reject, not reopen or silently adopt the named URL.
        try fresh { root,t in
            try seed(root)
            let opened=try t.openSource(),c=try t.capture(opened),source=file(root,"incoming.txt"),replacement=file(root,"swap.txt")
            let before=try inode(source)
            try other.write(to:replacement)
            require(rename(replacement.path,source.path)==0,"replace")
            require(try inode(source) != before,"differentInode")
            let replay=try StockTXTExcerpt.read(source,snapshot:c.bytes)
            let stockPath=try StockTXTExcerpt.read(source,snapshot:nil)
            require(replay==c.paragraphs && stockPath==["原文 第二段。","Orbit new ending."] && old.count==other.count,"snapshot")
            require(t.publish(c) == .rejected(.source) && t.publications==0,"replacement")
            require(try names(root)==["incoming.txt"],"replacement")
            require(try Data(contentsOf:source)==other,"replacement")
        }
        stage("sameBytes")
        // Same bytes under a new inode are also not the admitted source.
        try fresh { root,t in
            try seed(root)
            let c=try t.capture(t.openSource()),source=file(root,"incoming.txt"),replacement=file(root,"same.txt")
            let before=try inode(source)
            try old.write(to:replacement)
            require(rename(replacement.path,source.path)==0,"sameRename")
            require(try inode(source) != before && Data(contentsOf:source)==old,"sameRename")
            require(t.publish(c) == .rejected(.source) && t.publications==0,"sameInode")
            require(try names(root)==["incoming.txt"],"sameInode")
        }
        stage("shortRead")
        // Open descriptor held, then genuine source truncation before read.
        try fresh { root,t in
            try seed(root)
            let handle=try t.openSource(),source=file(root,"incoming.txt")
            require(truncate(source.path,off_t(old.count-1))==0,"truncate")
            do { _=try t.capture(handle);fail("shortAccepted") }
            catch T.Stop.shortRead {}
            catch { fail("shortClass") }
            require(try t.publications==0 && names(root)==["incoming.txt"],"short")
        }
        stage("collision")
        // A nonempty destination exists, of different or identical bytes;
        // no-replace link fails, no auto adoption, exact inode and bytes remain.
        for existing in [other,old] {
            try fresh { root,t in
                try seed(root)
                let c=try t.capture(t.openSource()),dest=file(root,c.digest+".txt")
                try existing.write(to:dest)
                let before=try inode(dest)
                require(t.publish(c) == .rejected(.collision) && t.publications==0,"collision")
                require(try inode(dest)==before && Data(contentsOf:dest)==existing,"collisionBytes")
                require(try names(root)==["incoming.txt",c.digest+".txt"],"collisionMembers")
                do { _=try t.openSource();fail("collisionReopen") }
                catch T.Stop.stale {}
                catch { fail("collisionReopen") }
            }
        }
        stage("membership")
        // Synthetic membership retire/recover invalidates old captured action,
        // even though actual original inode and bytes stay the same.
        try fresh { root,t in
            try seed(root)
            let c=try t.capture(t.openSource())
            require(t.retire() && t.recover() && t.publish(c) == .rejected(.stale),"membership")
            require(try t.publications==0 && names(root)==["incoming.txt"],"membership")
            let current=try t.capture(t.openSource())
            require(t.publish(current) == .acknowledged && t.publications==1,"newMembership")
        }
        stage("symlink")
        // No follow on an actual synthetic leaf symlink.
        try fresh { root,t in
            let alt=file(root,"other.txt"),source=file(root,"incoming.txt")
            try old.write(to:alt)
            require(symlink(alt.path,source.path)==0,"symlinkSetup")
            do { _=try t.openSource();fail("symlinkAccepted") }
            catch T.Stop.source {}
            catch { fail("symlinkClass") }
            require(try t.publications==0 && names(root)==["incoming.txt","other.txt"],"symlink")
        }
        stage("complete")
        FileHandle.standardOutput.write(Data("D04_TXT_SNAPSHOT_IMPORT_PUBLICATION_FIXTURE_OK\n".utf8))
    }
}
