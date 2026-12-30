import Foundation
import Glibc

@main struct WordPrivatePreviewFixtures {
    static let a="8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2"
    static let b="19298706a99364aadbf2e10d048d9b1e1f50d433162f6dd41b38b04c7b06d486"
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
    static func read(_ p:String)throws->Data {try Data(contentsOf:URL(fileURLWithPath:p))}
    static func inode(_ p:String)->String {
        var s=stat()
        precondition(lstat(p,&s)==0 && s.st_mode & mode_t(S_IFMT)==mode_t(S_IFREG) && s.st_nlink==1)
        return "\(s.st_dev):\(s.st_ino)"
    }
    static func main() throws {
        let args=CommandLine.arguments
        precondition(args.count==2)
        let root=args[1], originals=root+"/originals", previews=root+"/previews"
        let A=source(a), B=source(b), ap=originals+"/"+A.file,bp=originals+"/"+B.file
        let aRaw=try read(ap), bRaw=try read(bp), aID=inode(ap),bID=inode(bp)
        let startSHAa=try sha(aRaw),startSHAb=try sha(bRaw)
        precondition(startSHAa==a && startSHAb==b && aRaw != bRaw)
        let gate=try WordPrivatePreviewLease(originals:originals,previews:previews,digest:sha)
        var n=0
        func check(_ ok:Bool){precondition(ok);n+=1}
        func denial(_ block:()throws->Void) {do {try block();preconditionFailure("expected HOLD")}catch {n+=1}}
        func empty()->Bool {(try? FileManager.default.contentsOfDirectory(atPath:previews).isEmpty)==true}
        check(empty())
        check(gate.requested(A.owner) == .adaptive && gate.requested(B.owner) == .adaptive)
        denial{_ = try gate.requestOriginal(.init(owner:B.owner,digest:A.digest,file:A.file))}
        denial{_ = try gate.requestOriginal(.init(owner:A.owner,digest:A.digest,file:A.digest+".doc"))}
        denial{_ = try gate.requestOriginal(.init(owner:A.owner,digest:A.digest,file:"../"+A.file))}
        let wrong=String(repeating:"0",count:64), wp=originals+"/"+wrong+".docx"
        precondition(FileManager.default.createFile(atPath:wp,contents:aRaw,attributes:[.posixPermissions:0o600]))
        denial{_ = try gate.requestOriginal(source(wrong))}
        precondition(unlink(wp)==0)
        check(empty())
        let sy=String(repeating:"1",count:64), sp=originals+"/"+sy+".docx"
        precondition(symlink(ap,sp)==0)
        denial{_ = try gate.requestOriginal(source(sy))}
        precondition(unlink(sp)==0)
        let first=try gate.requestOriginal(A), firstURL=try gate.preparedURL(first)
        check(firstURL.path != ap && firstURL.path != bp && firstURL.pathExtension=="docx")
        check(try read(firstURL.path)==aRaw && inode(firstURL.path) != aID)
        check(gate.requested(A.owner) == .originalRequested && gate.requested(B.owner) == .adaptive)
        let second=try gate.requestOriginal(B), secondURL=try gate.preparedURL(second)
        check(secondURL.path != firstURL.path && secondURL.path != bp && secondURL.path != ap)
        check(try read(secondURL.path)==bRaw && inode(secondURL.path) != bID)
        denial{_ = try gate.preparedURL(first)}
        try gate.cleanup(first)
        check(!FileManager.default.fileExists(atPath:firstURL.path) && FileManager.default.fileExists(atPath:secondURL.path))
        check(gate.active==second && gate.requested(B.owner) == .originalRequested && gate.requested(A.owner) == .adaptive)
        denial{try gate.cleanup(first)}
        let third=try gate.requestOriginal(B), thirdURL=try gate.preparedURL(third)
        check(thirdURL.path != secondURL.path)
        try gate.cleanup(second)
        check(gate.active==third && gate.requested(B.owner) == .originalRequested && FileManager.default.fileExists(atPath:thirdURL.path))
        denial{_ = try gate.preparedURL(second)}
        gate.requestAdaptive(A.owner)
        check(gate.active==third && gate.requested(B.owner) == .originalRequested)
        gate.requestAdaptive(B.owner)
        check(gate.active==nil && gate.requested(B.owner) == .adaptive)
        denial{_ = try gate.preparedURL(third)}
        try gate.cleanup(third)
        check(empty())
        let fourth=try gate.requestOriginal(A), fourthURL=try gate.preparedURL(fourth)
        let displaced=fourthURL.path+".displaced"
        precondition(rename(fourthURL.path,displaced)==0)
        precondition(FileManager.default.createFile(atPath:fourthURL.path,contents:bRaw,attributes:[.posixPermissions:0o400]))
        denial{try gate.cleanup(fourth)}
        check(try read(fourthURL.path)==bRaw && read(displaced)==aRaw)
        precondition(unlink(fourthURL.path)==0 && rename(displaced,fourthURL.path)==0)
        try gate.cleanup(fourth)
        check(empty() && gate.active==nil)
        check(try read(ap)==aRaw && read(bp)==bRaw && inode(ap)==aID && inode(bp)==bID)
        check(try sha(read(ap))==a && sha(read(bp))==b)
        check(gate.requested(A.owner) == .adaptive && gate.requested(B.owner) == .adaptive)
        precondition(n==30)
        print("DOCX_PRIVATE_PREVIEW_REQUEST_LEASE_FIXTURE_ONLY_OK controls=30")
    }
}
