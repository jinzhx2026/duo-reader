import Foundation
import Glibc

@main struct D04EPUBFDImportChecks {
    typealias T=D04FixtureImportTransaction
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("D04_EPUB_FD_FAIL code="+code+"\n").utf8))
        fatalError("bounded synthetic EPUB fixture")
    }
    static func stage(_ code:String) {
        FileHandle.standardOutput.write(Data(("D04_EPUB_FD_STAGE "+code+"\n").utf8))
    }
    static func require(_ condition:Bool,_ code:String) { guard condition else{fail(code)} }
    static func exact(_ lhs:[String],_ rhs:[String])->Bool {
        lhs.map{Data($0.utf8)}==rhs.map{Data($0.utf8)}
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
    static func seed(_ root:URL,_ bytes:Data)throws { try bytes.write(to:file(root,"incoming.epub"),options:[]) }
    static func names(_ root:URL)throws->Set<String> {
        Set(try FileManager.default.contentsOfDirectory(atPath:root.path))
    }
    static func inode(_ file:URL)throws->UInt64 {
        var st=stat();guard lstat(file.path,&st)==0 else{fail("stat")};return UInt64(st.st_ino)
    }
    static func digest(_ data:Data)throws->String {
        try D04FixtureSHA.digest(data).map{String(format:"%02x",$0)}.joined()
    }
    @MainActor static func main()throws {
        stage("inputs")
        let args=CommandLine.arguments
        guard args.count==6 else{fail("args")}
        let originalURL=URL(fileURLWithPath:args[1]),alternateURL=URL(fileURLWithPath:args[2]),duplicateURL=URL(fileURLWithPath:args[3])
        let originals=try [originalURL,alternateURL,duplicateURL].map{try Data(contentsOf:$0)}
        let old=originals[0],other=originals[1],duplicate=originals[2]
        let expected=try JSONDecoder().decode([String].self,from:Data(contentsOf:URL(fileURLWithPath:args[4])))
        let alternate=try JSONDecoder().decode([String].self,from:Data(contentsOf:URL(fileURLWithPath:args[5])))
        require(try old.count==5481 && other.count==old.count && old != other && duplicate != old &&
                digest(old)=="c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a" && digest(other)=="7b5ec7deec99790b1c5908944c947f554a480ea2af7353834f8856f50b9f0067" && digest(duplicate)=="53cf93ad5e2613321966836607307933479fcfa5d72e7186f8535a4cfdf4ffff","inputs")
        require(expected.count==16 && alternate.count==16 && expected[7] != alternate[7] &&
                (0..<16).filter{expected[$0] != alternate[$0]}==[7],"ordinal")
        stage("positive")
        try fresh { root,t in
            try seed(root,old)
            let c=try t.capture(t.openSource()),dest=file(root,c.digest+".epub"),absent=file(root,"not-created.epub")
            let actual=try ImportedBook.openSnapshot(c.bytes,named:absent)
            require(c.bytes==old && exact(c.paragraphs,expected) && exact(actual.paragraphs,expected) &&
                    actual.publicationTitle=="潮汐回声" && actual.creator=="合成校验" &&
                    actual.language=="zh-CN" && !FileManager.default.fileExists(atPath:absent.path),"decode")
            require(t.fixtureNestedEntryIsRejected(),"nested")
            require(t.publish(c) == .acknowledged,"ack")
            let copied=try Data(contentsOf:dest)
            require(try copied==old && digest(copied)==c.digest && t.publications==1,"readback")
            require(try exact(ImportedBook.open(dest).paragraphs,expected),"stockReadback")
            require(try names(root)==["incoming.epub",c.digest+".epub"],"members")
            require(t.publish(c) == .rejected(.stale) && t.publications==1,"oneUse")
        }
        stage("replay")
        try fresh { root,t in
            try seed(root,old)
            let c=try t.capture(t.openSource()),source=file(root,"incoming.epub"),replacement=file(root,"swap.epub")
            let before=try inode(source)
            try other.write(to:replacement)
            require(rename(replacement.path,source.path)==0,"replace")
            require(try inode(source) != before,"differentInode")
            let snapshot=try ImportedBook.openSnapshot(c.bytes,named:source)
            let path=try ImportedBook.open(source)
            require(exact(snapshot.paragraphs,expected) && exact(path.paragraphs,alternate) &&
                    exact(c.paragraphs,expected),"snapshot")
            require(t.publish(c) == .rejected(.source) && t.publications==0,"replacement")
            require(try names(root)==["incoming.epub"] && Data(contentsOf:source)==other,"replacement")
        }
        stage("duplicate")
        try fresh { root,t in
            try seed(root,duplicate)
            let source=file(root,"incoming.epub")
            let second=Array(expected.dropFirst(8))
            require(try exact(ImportedBook.openSnapshot(duplicate,named:source).paragraphs,second+second),"legacyDuplicate")
            do{_ = try t.capture(t.openSource());fail("strictDuplicate")}
            catch ImportedBook.Failure.invalid {}
            catch{fail("strictClass")}
            require(try t.publications==0 && names(root)==["incoming.epub"] &&
                    Data(contentsOf:source)==duplicate,"duplicateHeld")
        }
        stage("sameBytes")
        try fresh { root,t in
            try seed(root,old)
            let c=try t.capture(t.openSource()),source=file(root,"incoming.epub"),replacement=file(root,"same.epub")
            let before=try inode(source)
            try old.write(to:replacement)
            require(rename(replacement.path,source.path)==0,"sameRename")
            require(try inode(source) != before && Data(contentsOf:source)==old,"sameRename")
            require(t.publish(c) == .rejected(.source) && t.publications==0,"sameInode")
            require(try names(root)==["incoming.epub"],"sameInode")
        }
        stage("shortRead")
        try fresh { root,t in
            try seed(root,old)
            let handle=try t.openSource(),source=file(root,"incoming.epub")
            require(truncate(source.path,off_t(old.count-1))==0,"truncate")
            do{_ = try t.capture(handle);fail("shortAccepted")}
            catch T.Stop.shortRead {}
            catch{fail("shortClass")}
            require(try t.publications==0 && names(root)==["incoming.epub"],"short")
        }
        stage("collision")
        for existing in [other,old] {
            try fresh { root,t in
                try seed(root,old)
                let c=try t.capture(t.openSource()),dest=file(root,c.digest+".epub")
                try existing.write(to:dest)
                let before=try inode(dest)
                require(t.publish(c) == .rejected(.collision) && t.publications==0,"collision")
                require(try inode(dest)==before && Data(contentsOf:dest)==existing,"collisionBytes")
                require(try names(root)==["incoming.epub",c.digest+".epub"],"collisionMembers")
                do{_ = try t.openSource();fail("collisionReopen")}
                catch T.Stop.stale {}
                catch{fail("collisionReopen")}
            }
        }
        stage("membership")
        try fresh { root,t in
            try seed(root,old)
            let c=try t.capture(t.openSource())
            require(t.retire() && t.recover() && t.publish(c) == .rejected(.stale),"membership")
            require(try t.publications==0 && names(root)==["incoming.epub"],"membership")
            let current=try t.capture(t.openSource())
            require(t.publish(current) == .acknowledged && t.publications==1,"newMembership")
        }
        stage("symlink")
        try fresh { root,t in
            let alt=file(root,"other.epub"),source=file(root,"incoming.epub")
            try old.write(to:alt)
            require(symlink(alt.path,source.path)==0,"symlinkSetup")
            do{_ = try t.openSource();fail("symlinkAccepted")}
            catch T.Stop.source {}
            catch{fail("symlinkClass")}
            require(try t.publications==0 && names(root)==["incoming.epub","other.epub"],"symlink")
        }
        require(try [originalURL,alternateURL,duplicateURL].map{try Data(contentsOf:$0)}==originals,"originals")
        stage("complete")
        FileHandle.standardOutput.write(Data("D04_EPUB_SNAPSHOT_FD_PUBLICATION_FIXTURE_OK\n".utf8))
    }
}
