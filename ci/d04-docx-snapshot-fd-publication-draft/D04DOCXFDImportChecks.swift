import Foundation
import Glibc

@main struct D04DOCXFDImportChecks {
    typealias T=D04FixtureImportTransaction
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("D04_DOCX_FD_FAIL code="+code+"\n").utf8))
        fatalError("bounded synthetic DOCX fixture")
    }
    static func stage(_ code:String) {
        FileHandle.standardOutput.write(Data(("D04_DOCX_FD_STAGE "+code+"\n").utf8))
    }
    static func require(_ condition:Bool,_ code:String) { guard condition else{fail(code)} }
    static func exact(_ lhs:[String],_ rhs:[String])->Bool { lhs.map{Data($0.utf8)}==rhs.map{Data($0.utf8)} }
    @MainActor static func fresh(_ body:(URL,T)throws->Void)throws {
        let root=URL(fileURLWithPath:"/tmp/duo-d04-fixture-"+UUID().uuidString,isDirectory:true)
        let fm=FileManager.default
        guard !fm.fileExists(atPath:root.path) else{fail("fresh")}
        try fm.createDirectory(at:root,withIntermediateDirectories:false,attributes:[.posixPermissions:0o700])
        defer { try? fm.removeItem(at:root) }
        try body(root,T(root:root))
    }
    static func file(_ root:URL,_ name:String)->URL { root.appendingPathComponent(name) }
    static func seed(_ root:URL,_ bytes:Data)throws { try bytes.write(to:file(root,"incoming.docx"),options:[]) }
    static func names(_ root:URL)throws->Set<String> { Set(try FileManager.default.contentsOfDirectory(atPath:root.path)) }
    static func inode(_ file:URL)throws->UInt64 {
        var st=stat();guard lstat(file.path,&st)==0 else{fail("stat")};return UInt64(st.st_ino)
    }
    static func digest(_ data:Data)throws->String { try D04FixtureSHA.digest(data).map{String(format:"%02x",$0)}.joined() }
    @MainActor static func main()throws {
        stage("inputs")
        let args=CommandLine.arguments
        guard args.count==2 else{fail("args")}
        let folder=URL(fileURLWithPath:args[1],isDirectory:true)
        let specs:[(String,Int,String)]=[
            ("compressed.docx",34090,"8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2"),
            ("stored.docx",818493,"0637e5fd3befe93d25cb52cb3f671e1bc37a69935e2ac69432fb04a4948a0707"),
            ("alternate.docx",818493,"6ec2d601f648d284b1e8d43d6c276339230d0d526cdb7d16e2284e9b65e199f9"),
            ("embedding.docx",818629,"cc307e986e3e12079f42f1fc88982d2136c0fe4220d1b9e0f559d52339e40912"),
            ("crc.docx",818493,"c744146c23e03c1749f18a66208b831e7c21adcd7924c14afa2aca0728894e82"),
            ("missing.docx",818176,"a7ba9356a55e2b1e8ed1fc2d8ab40ce9ba3f27d88cfe0d023d5aab5078d4410f")
        ]
        require(try names(folder)==Set(specs.map{$0.0}),"members")
        var input=[String:Data]()
        for (name,size,hash) in specs {
            let data=try Data(contentsOf:file(folder,name))
            require(try data.count==size && digest(data)==hash,"inputs")
            input[name]=data
        }
        guard let compressed=input["compressed.docx"],let old=input["stored.docx"],let other=input["alternate.docx"],
              let embedding=input["embedding.docx"],let crc=input["crc.docx"],let missing=input["missing.docx"]
        else{fail("inputs")}
        let expected=["雾港观测记录","清晨，白鹭停在石桥尽头。〔脚注1〕","第一节 潮线",
                      "表1 第1行 第1列：区域","表1 第1行 第2列：水位","表1 第2行 第1列：东岸",
                      "表1 第2行 第2列：三米","〔图形仅保留于原件〕","图一：蓝色与绿色柱。",
                      "原文末句：潮线 D09。","〔脚注1〕此处为合成读数。"]
        var alternate=expected;alternate[9]="原文末句：潮线 E09。"
        let headings=[0:1,2:2]
        require(compressed != old && old != other && old.count==other.count,"sameLength")
        stage("positive")
        for data in [compressed,old] {
            try fresh { root,t in
                try seed(root,data)
                let c=try t.capture(t.openSource()),dest=file(root,c.digest+".docx"),absent=file(root,"not-created.docx")
                let stock=try ImportedBook.openSnapshot(c.bytes,named:absent)
                require(c.bytes==data && exact(c.paragraphs,expected) && c.headings==headings &&
                        exact(stock.paragraphs,expected) && stock.wordHeadings==headings &&
                        !FileManager.default.fileExists(atPath:absent.path),"decode")
                require(t.fixtureNestedEntryIsRejected() && t.publish(c) == .acknowledged,"ack")
                let copied=try Data(contentsOf:dest)
                let parsed=try ImportedBook.open(dest)
                require(try copied==data && digest(copied)==c.digest && t.publications==1 &&
                        exact(parsed.paragraphs,expected) && parsed.wordHeadings==headings,"readback")
                require(try names(root)==["incoming.docx",c.digest+".docx"],"members")
                require(t.publish(c) == .rejected(.stale) && t.publications==1,"oneUse")
            }
        }
        stage("replay")
        try fresh { root,t in
            try seed(root,old)
            let c=try t.capture(t.openSource()),source=file(root,"incoming.docx"),replacement=file(root,"swap.docx")
            let before=try inode(source)
            try other.write(to:replacement)
            require(rename(replacement.path,source.path)==0,"replace")
            require(try inode(source) != before,"differentInode")
            let held=try ImportedBook.openSnapshot(c.bytes,named:source)
            let named=try ImportedBook.open(source)
            require(exact(held.paragraphs,expected) && exact(named.paragraphs,alternate) &&
                    exact(c.paragraphs,expected) && named.wordHeadings==headings,"snapshot")
            require(t.publish(c) == .rejected(.source) && t.publications==0,"replacement")
            require(try names(root)==["incoming.docx"] && Data(contentsOf:source)==other,"replacement")
        }
        stage("embedding")
        try fresh { root,t in
            try seed(root,embedding)
            let source=file(root,"incoming.docx")
            let legacy=try ImportedBook.openSnapshot(embedding,named:source)
            require(exact(legacy.paragraphs,expected) && legacy.wordHeadings==headings,"legacyEmbedding")
            do{_ = try t.capture(t.openSource());fail("strictEmbedding")}
            catch ImportedBook.Failure.invalid {}
            catch{fail("strictClass")}
            require(try t.publications==0 && names(root)==["incoming.docx"] &&
                    Data(contentsOf:source)==embedding,"embeddingHeld")
        }
        stage("damage")
        for damaged in [crc,missing] {
            try fresh { root,t in
                try seed(root,damaged)
                let source=file(root,"incoming.docx")
                do{_ = try ImportedBook.openSnapshot(damaged,named:source);fail("legacyDamage")}
                catch ImportedBook.Failure.invalid {}
                catch{fail("legacyDamageClass")}
                do{_ = try t.capture(t.openSource());fail("damageAccepted")}
                catch ImportedBook.Failure.invalid {}
                catch{fail("damageClass")}
                require(try t.publications==0 && names(root)==["incoming.docx"] &&
                        Data(contentsOf:source)==damaged,"damageHeld")
            }
        }
        stage("sameBytes")
        try fresh { root,t in
            try seed(root,old)
            let c=try t.capture(t.openSource()),source=file(root,"incoming.docx"),replacement=file(root,"same.docx")
            let before=try inode(source)
            try old.write(to:replacement)
            require(rename(replacement.path,source.path)==0,"sameRename")
            require(try inode(source) != before && Data(contentsOf:source)==old,"sameRename")
            require(t.publish(c) == .rejected(.source) && t.publications==0,"sameInode")
            require(try names(root)==["incoming.docx"],"sameInode")
        }
        stage("shortRead")
        try fresh { root,t in
            try seed(root,old)
            let handle=try t.openSource(),source=file(root,"incoming.docx")
            require(truncate(source.path,off_t(old.count-1))==0,"truncate")
            do{_ = try t.capture(handle);fail("shortAccepted")}
            catch T.Stop.shortRead {}
            catch{fail("shortClass")}
            require(try t.publications==0 && names(root)==["incoming.docx"],"short")
        }
        stage("collision")
        for existing in [other,old] {
            try fresh { root,t in
                try seed(root,old)
                let c=try t.capture(t.openSource()),dest=file(root,c.digest+".docx")
                try existing.write(to:dest)
                let before=try inode(dest)
                require(t.publish(c) == .rejected(.collision) && t.publications==0,"collision")
                require(try inode(dest)==before && Data(contentsOf:dest)==existing,"collisionBytes")
                require(try names(root)==["incoming.docx",c.digest+".docx"],"collisionMembers")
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
            require(try t.publications==0 && names(root)==["incoming.docx"],"membership")
            let current=try t.capture(t.openSource())
            require(t.publish(current) == .acknowledged && t.publications==1,"newMembership")
        }
        stage("symlink")
        try fresh { root,t in
            let alt=file(root,"other.docx"),source=file(root,"incoming.docx")
            try old.write(to:alt)
            require(symlink(alt.path,source.path)==0,"symlinkSetup")
            do{_ = try t.openSource();fail("symlinkAccepted")}
            catch T.Stop.source {}
            catch{fail("symlinkClass")}
            require(try t.publications==0 && names(root)==["incoming.docx","other.docx"],"symlink")
        }
        for (name,_,_) in specs { require(try Data(contentsOf:file(folder,name))==input[name],"originals") }
        stage("complete")
        FileHandle.standardOutput.write(Data("D04_DOCX_SNAPSHOT_FD_PUBLICATION_FIXTURE_OK\n".utf8))
    }
}
