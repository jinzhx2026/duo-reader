import Foundation
import Glibc

/// Linux-only synthetic TXT import publication. No App, manifest, UserDefaults,
/// general picker, arbitrary file access, cross-process CAS or crash proof.
@MainActor final class D04FixtureImportTransaction {
    enum Stop:Error,Equatable { case scope,source,shortRead,tooLarge,stale,collision,uncertain,io }
    enum Outcome:Equatable { case acknowledged, rejected(Stop), hold }
    struct Stamp:Equatable {
        let dev:UInt64,ino:UInt64,size:Int64,mode:UInt32,uid:UInt32,links:UInt64
        let mtSec:Int64,mtNano:Int64,ctSec:Int64,ctNano:Int64
        init(_ s:stat) {
            dev=UInt64(s.st_dev);ino=UInt64(s.st_ino);size=Int64(s.st_size);mode=UInt32(s.st_mode)
            uid=UInt32(s.st_uid);links=UInt64(s.st_nlink)
            mtSec=Int64(s.st_mtim.tv_sec);mtNano=Int64(s.st_mtim.tv_nsec)
            ctSec=Int64(s.st_ctim.tv_sec);ctNano=Int64(s.st_ctim.tv_nsec)
        }
        var regular:Bool { (mode & UInt32(S_IFMT)) == UInt32(S_IFREG) && uid==UInt32(getuid()) && links==1 }
    }
    final class Opened {
        fileprivate let fd:Int32,stamp:Stamp,issuer:UUID,member:UUID
        fileprivate var used=false
        fileprivate init(fd:Int32,stamp:Stamp,issuer:UUID,member:UUID) {
            self.fd=fd;self.stamp=stamp;self.issuer=issuer;self.member=member
        }
        deinit{_ = Glibc.close(fd)}
    }
    struct Candidate {
        let bytes:Data,digest:String,paragraphs:[String]
        fileprivate let source:Stamp,issuer:UUID,member:UUID,action:UUID
    }
    private let root:URL,dir:Int32,rootIdentity:Stamp,issuer=UUID()
    private var member=UUID(),live=true,busy=false,held=false,actions=Set<UUID>()
    private static let cap=1<<18
    private static let sourceName="incoming.txt"
    private(set) var publications=0
    private static func stamp(_ fd:Int32)throws->Stamp {
        var s=stat();guard fstat(fd,&s)==0 else{throw Stop.io};return Stamp(s)
    }
    private func named(_ name:String)throws->Stamp {
        var s=stat()
        guard fstatat(dir,name,&s,AT_SYMLINK_NOFOLLOW)==0 else{throw Stop.source}
        return Stamp(s)
    }
    init(root:URL)throws {
        let base=URL(fileURLWithPath:"/tmp",isDirectory:true).standardizedFileURL
        let p=root.standardizedFileURL
        let prefix="duo-d04-fixture-"
        guard p.deletingLastPathComponent().path==base.path,
              p.lastPathComponent.hasPrefix(prefix),
              UUID(uuidString:String(p.lastPathComponent.dropFirst(prefix.count))) != nil
        else{throw Stop.scope}
        let fd=Glibc.open(p.path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)
        guard fd>=0 else{throw Stop.scope}
        do {
            let st=try Self.stamp(fd)
            guard st.uid==UInt32(getuid()),st.mode&0o777==0o700,
                  st.mode&UInt32(S_IFMT)==UInt32(S_IFDIR) else{throw Stop.scope}
            self.root=p;dir=fd;rootIdentity=st
        } catch{_ = Glibc.close(fd);throw error}
    }
    deinit{_ = Glibc.close(dir)}
    private func rootCurrent()->Bool {
        var s=stat()
        guard lstat(root.path,&s)==0 else{return false}
        let now=Stamp(s)
        return now.dev==rootIdentity.dev && now.ino==rootIdentity.ino &&
               now.mode==rootIdentity.mode && now.uid==rootIdentity.uid
    }
    private func withFence<T>(_ reject:T,_ work:()->T)->T {
        guard !busy else{return reject}
        busy=true;defer{busy=false};return work()
    }
    private func readExact(_ fd:Int32,opening:Stamp)throws->Data {
        guard opening.regular,opening.size>0,opening.size<=Int64(Self.cap) else{throw Stop.tooLarge}
        var bytes=Data(),buf=[UInt8](repeating:0,count:4096)
        while true {
            let n=buf.withUnsafeMutableBytes { Glibc.read(fd,$0.baseAddress,$0.count) }
            if n<0 && errno==EINTR { continue }
            guard n>=0 else{throw Stop.io}
            if n==0 { break }
            guard n<=Self.cap-bytes.count else{throw Stop.tooLarge}
            bytes.append(contentsOf:buf.prefix(n))
        }
        guard bytes.count==Int(opening.size) else{throw Stop.shortRead}
        guard try Self.stamp(fd)==opening else{throw Stop.source}
        return bytes
    }
    func openSource()throws->Opened {
        try withFence(Result<Opened,Error>.failure(Stop.stale)) {
            Result {
                guard live,!held,rootCurrent() else{throw Stop.stale}
                let fd=openat(dir,Self.sourceName,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC)
                guard fd>=0 else{throw Stop.source}
                do {
                    let stamp=try Self.stamp(fd)
                    guard stamp.regular,try named(Self.sourceName)==stamp else{throw Stop.source}
                    guard stamp.size>0,stamp.size<=Int64(Self.cap) else{throw Stop.tooLarge}
                    return Opened(fd:fd,stamp:stamp,issuer:issuer,member:member)
                } catch{_ = Glibc.close(fd);throw error}
            }
        }.get()
    }
    func capture(_ opened:Opened)throws->Candidate {
        try withFence(Result<Candidate,Error>.failure(Stop.stale)) {
            Result {
                guard live,!held,opened.issuer==issuer,opened.member==member,!opened.used,rootCurrent()
                else{throw Stop.stale}
                opened.used=true
                let bytes=try readExact(opened.fd,opening:opened.stamp)
                guard try named(Self.sourceName)==opened.stamp else{throw Stop.source}
                let url=root.appendingPathComponent(Self.sourceName)
                // The exact stock TXT decoder's snapshot arm receives the
                // same independent owned Data used for SHA and publication.
                let paragraphs=try StockTXTExcerpt.read(url,snapshot:bytes)
                let digest=try D04FixtureSHA.digest(bytes)
                guard try named(Self.sourceName)==opened.stamp else{throw Stop.source}
                let id=UUID();actions.insert(id)
                return Candidate(bytes:bytes,digest:digest.map{String(format:"%02x",$0)}.joined(),
                                 paragraphs:paragraphs,source:opened.stamp,issuer:issuer,member:member,action:id)
            }
        }.get()
    }
    private func writeExact(_ bytes:Data,fd:Int32)throws {
        var done=0
        try bytes.withUnsafeBytes { raw in
            while done<raw.count {
                let n=Glibc.write(fd,raw.baseAddress!.advanced(by:done),raw.count-done)
                if n<0 && errno==EINTR { continue }
                guard n>0 else{throw Stop.io};done+=n
            }
        }
        guard fsync(fd)==0 else{throw Stop.io}
    }
    func publish(_ candidate:Candidate)->Outcome {
        withFence(.rejected(.stale)) {
            guard live,!held,rootCurrent(),candidate.issuer==issuer,candidate.member==member,
                  actions.remove(candidate.action) != nil else{return .rejected(.stale)}
            guard (try? named(Self.sourceName))==candidate.source else{return .rejected(.source)}
            let dest=candidate.digest+".txt",tmp="copy-"+UUID().uuidString
            let fd=openat(dir,tmp,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0o600)
            guard fd>=0 else{return .rejected(.io)}
            var linked=false,temporary=true
            defer {
                _ = Glibc.close(fd)
                if temporary && !linked { _ = unlinkat(dir,tmp,0) }
            }
            do {
                try writeExact(candidate.bytes,fd:fd)
                let written=try Self.stamp(fd)
                guard written.regular,written.size==Int64(candidate.bytes.count),
                      try named(tmp)==written,rootCurrent(),
                      try named(Self.sourceName)==candidate.source else{throw Stop.source}
                guard linkat(dir,tmp,dir,dest,0)==0 else {
                    if errno==EEXIST { throw Stop.collision };throw Stop.io
                }
                linked=true
                // After link succeeds, any uncertainty retains dest/temp as
                // observed, never guesses rollback or reuses this action.
                guard unlinkat(dir,tmp,0)==0 else{throw Stop.uncertain}
                temporary=false
                guard fsync(dir)==0,rootCurrent(),try named(Self.sourceName)==candidate.source
                else{throw Stop.uncertain}
                let finalFD=openat(dir,dest,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC)
                guard finalFD>=0 else{throw Stop.uncertain}
                defer{_ = Glibc.close(finalFD)}
                let finalStamp=try Self.stamp(finalFD)
                guard finalStamp.regular,finalStamp.dev==written.dev,finalStamp.ino==written.ino,
                      try named(dest)==finalStamp else{throw Stop.uncertain}
                let actual=try readExact(finalFD,opening:finalStamp)
                guard actual==candidate.bytes,try D04FixtureSHA.digest(actual).map({String(format:"%02x",$0)}).joined()==candidate.digest,
                      try named(dest)==finalStamp,try named(Self.sourceName)==candidate.source,rootCurrent()
                else{throw Stop.uncertain}
                publications+=1;return .acknowledged
            } catch {
                if linked { held=true;actions.removeAll();return .hold }
                if (error as? Stop) == .collision { held=true;actions.removeAll() }
                return .rejected((error as? Stop) ?? .io)
            }
        }
    }
    // Synthetic membership only; no actual manifest/UI observer.
    func retire()->Bool { withFence(false){ live=false;member=UUID();actions.removeAll();return true } }
    func recover()->Bool { withFence(false){ guard !held,!live else{return false};live=true;member=UUID();return true } }
    func fixtureNestedEntryIsRejected()->Bool {
        withFence(false){ !retire() && !recover() }
    }
}
