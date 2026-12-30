import Foundation
import Glibc

@main struct WordPreviewSourceReverifyChecks {
    static let a="8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2"
    static let b="19298706a99364aadbf2e10d048d9b1e1f50d433162f6dd41b38b04c7b06d486"
    enum Failure:Error {case refused}
    static func sha(_ bytes:Data)throws->String {
        let p=Process(), stdin=Pipe(), stdout=Pipe()
        p.executableURL=URL(fileURLWithPath:"/usr/bin/sha256sum")
        p.arguments=[];p.environment=["PATH":"/usr/bin:/bin","LC_ALL":"C"]
        p.standardInput=stdin;p.standardOutput=stdout;p.standardError=FileHandle.nullDevice
        try p.run()
        try stdin.fileHandleForWriting.write(contentsOf:bytes)
        try stdin.fileHandleForWriting.close()
        let data=stdout.fileHandleForReading.readDataToEndOfFile()
        p.waitUntilExit()
        guard p.terminationStatus==0,data.count==68,
              let str=String(data:data,encoding:.ascii),str.hasSuffix("  -\n") else {throw WordPrivatePreviewLease.Fault.digest}
        let digest=String(str.prefix(64))
        guard digest.utf8.allSatisfy({(48...57).contains($0)||(97...102).contains($0)}) else {throw WordPrivatePreviewLease.Fault.digest}
        return digest
    }
    static func source(_ d:String)->WordPrivatePreviewLease.Source {
        .init(owner:"owned."+d,digest:d,file:d+".docx")
    }
    static func inode(_ p:String)throws -> String {
        var s=stat()
        guard p.withCString({lstat($0,&s)})==0,s.st_mode & mode_t(Glibc.S_IFMT)==mode_t(Glibc.S_IFREG),s.st_nlink==1
        else {throw Failure.refused}
        return "\(s.st_dev):\(s.st_ino)"
    }
    static func main()throws {
        let args=CommandLine.arguments
        guard args.count==3,["stock","corrected"].contains(args[1]) else{throw Failure.refused}
        let corrected=args[1]=="corrected",inputs=URL(fileURLWithPath:args[2],isDirectory:true)
        let A=source(a),B=source(b)
        let aRaw=try Data(contentsOf:inputs.appendingPathComponent(A.file)),bRaw=try Data(contentsOf:inputs.appendingPathComponent(B.file))
        guard try sha(aRaw)==a,try sha(bRaw)==b,aRaw != bRaw else{throw Failure.refused}
        var tmp=Array("/tmp/duo-word-preview.XXXXXX".utf8CString)
        guard let root=tmp.withUnsafeMutableBufferPointer({p -> String? in
            guard let base=p.baseAddress,let path=mkdtemp(base) else{return nil};return String(cString:path)
        }) else{throw Failure.refused}
        defer{try? FileManager.default.removeItem(atPath:root)}
        let originals=root+"/originals",previews=root+"/previews"
        for path in [originals,previews] {guard path.withCString({mkdir($0,0o700)})==0 else{throw Failure.refused}}
        let ap=originals+"/"+A.file,bp=originals+"/"+B.file,held=ap+".fixture-held"
        for (path,raw) in [(ap,aRaw),(bp,bRaw)] {
            guard FileManager.default.createFile(atPath:path,contents:raw,attributes:[.posixPermissions:0o600]) else{throw Failure.refused}
        }
        let aID=try inode(ap),bID=try inode(bp)
        let gate=try WordPrivatePreviewLease(originals:originals,previews:previews,digest:sha)
        var count=0
        func check(_ ok:Bool)throws {guard ok else{throw Failure.refused};count+=1}
        func holdOrStock(_ ticket:WordPrivatePreviewLease.Ticket,_ expected:URL)throws -> Bool {
            do {
                let url=try gate.preparedURL(ticket)
                return !corrected && url==expected
            } catch WordPrivatePreviewLease.Fault.changed {return corrected}
        }
        func absent(_ path:String)->Bool {
            var s=stat();return path.withCString({lstat($0,&s)}) != 0 && errno==ENOENT
        }
        func move(_ from:String,_ to:String)throws {
            guard from.withCString({a in to.withCString{b in rename(a,b)}})==0 else{throw Failure.refused}
        }
        let first=try gate.requestOriginal(A),firstURL=try gate.preparedURL(first)
        try check(firstURL.path != ap && firstURL.path != bp && (try Data(contentsOf:firstURL))==aRaw && (try inode(firstURL.path)) != aID)
        // Exact source disappears after a valid preparation; copy remains unchanged.
        try move(ap,held)
        try check(absent(ap) && (try holdOrStock(first,firstURL)) && (try Data(contentsOf:firstURL))==aRaw)
        try move(held,ap)
        // Corrected ticket is latched after observed source failure; restoration is not authority.
        try check(try inode(ap)==aID && holdOrStock(first,firstURL))
        try gate.cleanup(first)
        // Same bytes but new inode under the canonical source name.
        let second=try gate.requestOriginal(A),secondURL=try gate.preparedURL(second)
        try move(ap,held)
        guard FileManager.default.createFile(atPath:ap,contents:aRaw,attributes:[.posixPermissions:0o600]) else{throw Failure.refused}
        try check(try inode(ap) != aID && Data(contentsOf:URL(fileURLWithPath:ap))==aRaw && holdOrStock(second,secondURL))
        guard ap.withCString({unlink($0)})==0 else{throw Failure.refused};try move(held,ap)
        try gate.cleanup(second)
        // Same inode and byte length, one different byte after request.
        let third=try gate.requestOriginal(A),thirdURL=try gate.preparedURL(third)
        let fd=ap.withCString{open($0,O_WRONLY|O_NOFOLLOW|O_CLOEXEC)}
        guard fd>=0,let firstByte=aRaw.first else{throw Failure.refused}
        do {
            defer{_=close(fd)}
            var changed=firstByte ^ 0x01
            guard pwrite(fd,&changed,1,0)==1,fsync(fd)==0 else{throw Failure.refused}
            let altered=try Data(contentsOf:URL(fileURLWithPath:ap))
            try check(try inode(ap)==aID && altered.count==aRaw.count && altered != aRaw && holdOrStock(third,thirdURL))
            var restore=firstByte
            guard pwrite(fd,&restore,1,0)==1,fsync(fd)==0 else{throw Failure.refused}
        }
        try gate.cleanup(third)
        // A source unavailable must not invalidate current book B's source.
        let fourth=try gate.requestOriginal(B),fourthURL=try gate.preparedURL(fourth)
        try move(ap,held)
        try check(absent(ap) && (try gate.preparedURL(fourth))==fourthURL &&
                  (try Data(contentsOf:fourthURL))==bRaw && gate.requested(B.owner) == .originalRequested)
        try move(held,ap)
        try gate.cleanup(fourth)
        // Explicit newly issued ticket after actual exact source restoration is eligible.
        let fifth=try gate.requestOriginal(A),fifthURL=try gate.preparedURL(fifth)
        try check(fifth.token != first.token && fifthURL.path != ap &&
                  (try Data(contentsOf:fifthURL))==aRaw && (try inode(ap))==aID)
        try gate.cleanup(fifth)
        try check(try inode(ap)==aID && inode(bp)==bID &&
                  Data(contentsOf:URL(fileURLWithPath:ap))==aRaw &&
                  Data(contentsOf:URL(fileURLWithPath:bp))==bRaw &&
                  sha(Data(contentsOf:URL(fileURLWithPath:ap)))==a &&
                  sha(Data(contentsOf:URL(fileURLWithPath:bp)))==b &&
                  FileManager.default.contentsOfDirectory(atPath:previews).isEmpty && gate.active==nil &&
                  gate.requested(A.owner) == .adaptive && gate.requested(B.owner) == .adaptive)
        guard count==8 else{throw Failure.refused}
        print(corrected ? "DOCX_PREVIEW_SOURCE_REVERIFY_CORRECTED_ONLY_OK 8":"DOCX_PREVIEW_SOURCE_REVERIFY_STOCK_COUNTEREXAMPLE_ONLY_OK 8")
    }
}
