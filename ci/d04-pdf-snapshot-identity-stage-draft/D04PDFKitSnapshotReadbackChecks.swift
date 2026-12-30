import Foundation
import CryptoKit
import Darwin
import PDFKit

// Apple host-only future fixture, exact stock VolumePDF enum separately extracted.
// No App, actual UI, Files picker, production storage, or pixel/animation proof.
@main struct D04PDFKitSnapshotReadbackChecks {
    static let aHash="dcecc5d59705c32a3e84977ed75a716a196e79b97823b71c874b6d867e92aee7"
    static let bHash="44d1d3e2d157d94b5040d0cee88837297365003f3de7ba65496946f0eff314b2"
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("D04_PDFKIT_FAIL code="+code+"\n").utf8))
        fatalError("bounded synthetic PDFKit fixture")
    }
    static func stage(_ code:String) {
        FileHandle.standardOutput.write(Data(("D04_PDFKIT_STAGE "+code+"\n").utf8))
    }
    static func require(_ condition:Bool,_ code:String) { guard condition else{fail(code)} }
    static func digest(_ bytes:Data)->String { SHA256.hash(data:bytes).map{String(format:"%02x",$0)}.joined() }
    static func inode(_ url:URL)->UInt64 {
        var s=stat()
        guard lstat(url.path,&s)==0,(s.st_mode & mode_t(S_IFMT))==mode_t(S_IFREG) else{fail("identity")}
        return UInt64(s.st_ino)
    }
    static func checked(_ bytes:Data,scan:Bool)throws->[[Data]] {
        let pdf=try VolumePDF.checked(bytes) // actual PDFDocument(data:)
        require(pdf.pageCount==2 && !pdf.isEncrypted && !pdf.isLocked,"pages")
        var result=[[Data]]()
        for i in 0..<2 {
            guard let page=pdf.page(at:i),page.pageRef != nil else{fail("pageRef")}
            let box=page.bounds(for:.cropBox)
            require(!box.isEmpty && box.width.isFinite && box.height.isFinite,"pageBounds")
            let rows=VolumePDF.blocks(pdf,page:i)
            if scan { require(rows.isEmpty,"scanOnly") }
            else {
                let compact=rows.joined().filter{!$0.isWhitespace}
                require(compact.contains(i==0 ? "白鹭停在石桥尽头" : "潮线D09-273"),"text")
            }
            result.append(rows.map{Data($0.utf8)})
        }
        return result
    }
    @MainActor static func main()throws {
        stage("inputs")
        let args=CommandLine.arguments
        guard args.count==3 else{fail("args")}
        let aURL=URL(fileURLWithPath:args[1]),bURL=URL(fileURLWithPath:args[2])
        let a=try VolumePDF.read(aURL,id:aHash),b=try VolumePDF.read(bURL,id:bHash)
        require(a.count==150675 && b.count==47038 && digest(a)==aHash && digest(b)==bHash,"inputs")
        stage("capture")
        let parsedA=try checked(a,scan:true),parsedB=try checked(b,scan:false)
        require(parsedA==[[],[]] && parsedB.allSatisfy{!$0.isEmpty},"rows")
        let fm=FileManager.default
        let root=fm.temporaryDirectory.appendingPathComponent("duo-pdfkit-fixture-"+UUID().uuidString,isDirectory:true)
        guard !fm.fileExists(atPath:root.path) else{fail("fresh")}
        try fm.createDirectory(at:root,withIntermediateDirectories:false,attributes:[.posixPermissions:0o700])
        defer{try? fm.removeItem(at:root)}
        let stagedA=root.appendingPathComponent(aHash+".pdf.pending"),stagedB=root.appendingPathComponent(bHash+".pdf.pending")
        // Foundation exclusive synthetic copy only. This is not a production
        // filesystem transaction, no Apple durability claim.
        try a.write(to:stagedA,options:.withoutOverwriting)
        try b.write(to:stagedB,options:.withoutOverwriting)
        stage("readback")
        let ar=try VolumePDF.read(stagedA,id:aHash),br=try VolumePDF.read(stagedB,id:bHash)
        require(ar==a && br==b && inode(stagedA) != inode(stagedB),"readback")
        require(try checked(ar,scan:true)==parsedA && checked(br,scan:false)==parsedB,"renderSource")
        stage("urlReplay")
        let named=root.appendingPathComponent("incoming.pdf"),replacement=root.appendingPathComponent("swap.pdf")
        try a.write(to:named,options:.withoutOverwriting)
        let old=try VolumePDF.read(named,id:aHash)
        try b.write(to:replacement,options:.withoutOverwriting)
        require(rename(replacement.path,named.path)==0,"replace")
        do{_ = try VolumePDF.read(named,id:aHash);fail("wrongDigest")}
        catch VolumePDF.Failure.changed{}
        catch{fail("wrongClass")}
        let current=try VolumePDF.read(named,id:bHash)
        require(try old==a && current==b && checked(old,scan:true)==parsedA && checked(current,scan:false)==parsedB,"snapshot")
        stage("sameBytesWitness")
        let before=inode(named),same=root.appendingPathComponent("same.pdf")
        try b.write(to:same,options:.withoutOverwriting)
        require(rename(same.path,named.path)==0 && inode(named) != before,"sameInode")
        // Stock read verifies digest, not retained descriptor identity. A
        // successful read here is a limitation witness, not an authorization.
        require(try VolumePDF.read(named,id:bHash)==b,"stockIdentityBoundary")
        stage("malformed")
        do{_ = try VolumePDF.checked(Data("not PDF".utf8));fail("malformedAccepted")}
        catch VolumePDF.Failure.malformed{}
        catch{fail("malformedClass")}
        require(try VolumePDF.read(aURL,id:aHash)==a && VolumePDF.read(bURL,id:bHash)==b &&
                VolumePDF.read(stagedA,id:aHash)==a && VolumePDF.read(stagedB,id:bHash)==b,"originals")
        stage("complete")
        FileHandle.standardOutput.write(Data("D04_PDFKIT_SAME_BYTES_READBACK_HOST_ONLY_OK\n".utf8))
    }
}
