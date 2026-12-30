import Foundation
import Glibc

/// Linux-only cooperating private fixture; no App or Quick Look call.
/// Digest must be a trusted SHA-256 implementation on the actual supplied bytes.
/// A requested mode is user intent, not proof that any preview rendered.
final class WordPrivatePreviewLease {
    enum Fault: Error { case directory, source, digest, create, write, changed, stale, cleanup }
    enum Requested: String { case adaptive, originalRequested }
    struct Source {
        let owner, digest, file: String
    }
    struct Ticket: Equatable {
        let owner, token: String
        // Only this isolated URL can be returned to a future preview adapter.
        let previewURL: URL
    }
    private struct Identity: Equatable {
        let dev, ino: UInt64
    }
    private struct Shape: Equatable {
        let id: Identity
        let size: Int
        let mode: mode_t
    }
    private struct HeldDirectory {
        let path: String
        let fd: Int32
        let id: Identity
    }
    private struct Lease {
        let ticket: Ticket
        let member: String
        let shape: Shape
        let digest: String
    }
    private let originals, previews: HeldDirectory
    private let hash: (Data) throws -> String
    private let cap = 8 << 20
    private var leases: [String:Lease] = [:]
    private var latest: [String:String] = [:]
    private var wants: [String:Requested] = [:]
    private(set) var active: Ticket?
    // This code never reports a confirmed original layout.
    func requested(_ owner: String) -> Requested { wants[owner] ?? .adaptive }

    private static func identity(_ s: stat) -> Identity {
        Identity(dev: UInt64(s.st_dev), ino: UInt64(s.st_ino))
    }
    private static func directory(_ path: String) throws -> HeldDirectory {
        let url=URL(fileURLWithPath:path).standardizedFileURL
        guard path.hasPrefix("/tmp/duo-word-preview."), url.path == path,
              url.resolvingSymlinksInPath().path == path else { throw Fault.directory }
        let fd=Glibc.open(path,O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard fd>=0 else { throw Fault.directory }
        var s=stat(), t=stat()
        guard fstat(fd,&s)==0,lstat(path,&t)==0,
              s.st_uid==geteuid(),t.st_uid==geteuid(),
              s.st_mode & mode_t(S_IFMT)==mode_t(S_IFDIR),
              t.st_mode & mode_t(S_IFMT)==mode_t(S_IFDIR),
              s.st_mode & 0o7777==0o700,t.st_mode & 0o7777==0o700,
              identity(s)==identity(t) else { _=Glibc.close(fd); throw Fault.directory }
        return .init(path:path,fd:fd,id:identity(s))
    }
    init(originals:String,previews:String,digest:@escaping (Data)throws->String) throws {
        let a=try Self.directory(originals)
        do {
            let b=try Self.directory(previews)
            guard a.id != b.id else { _=Glibc.close(b.fd); throw Fault.directory }
            self.originals=a;self.previews=b;self.hash=digest
        } catch { _=Glibc.close(a.fd);throw error }
    }
    deinit { _=Glibc.close(originals.fd);_=Glibc.close(previews.fd) }
    private func checkDirectory(_ d:HeldDirectory) throws {
        var a=stat(),b=stat()
        guard fstat(d.fd,&a)==0,lstat(d.path,&b)==0,
              Self.identity(a)==d.id,Self.identity(b)==d.id,
              a.st_uid==geteuid(),b.st_uid==geteuid(),
              a.st_mode & mode_t(S_IFMT)==mode_t(S_IFDIR),
              b.st_mode & mode_t(S_IFMT)==mode_t(S_IFDIR),
              a.st_mode & 0o7777==0o700,b.st_mode & 0o7777==0o700 else { throw Fault.directory }
    }
    private func shape(_ s:stat,_ mode:mode_t) throws -> Shape {
        guard s.st_mode & mode_t(S_IFMT)==mode_t(S_IFREG),s.st_mode & 0o7777==mode,
              s.st_uid==geteuid(),s.st_nlink==1,s.st_size>=0,s.st_size<=off_t(cap) else { throw Fault.source }
        return .init(id:Self.identity(s),size:Int(s.st_size),mode:mode)
    }
    private func visible(_ d:HeldDirectory,_ member:String,_ mode:mode_t)throws->Shape {
        try checkDirectory(d)
        var s=stat()
        guard fstatat(d.fd,member,&s,AT_SYMLINK_NOFOLLOW)==0 else { throw Fault.source }
        return try shape(s,mode)
    }
    private func held(_ fd:Int32,_ mode:mode_t)throws->Shape {
        var s=stat()
        guard fstat(fd,&s)==0 else { throw Fault.source }
        return try shape(s,mode)
    }
    private func read(_ d:HeldDirectory,_ member:String,_ mode:mode_t)throws->(Data,Shape) {
        try checkDirectory(d)
        let fd=Glibc.openat(d.fd,member,O_RDONLY | O_NOFOLLOW | O_CLOEXEC | O_NONBLOCK)
        guard fd>=0 else { throw Fault.source }
        defer { _=Glibc.close(fd) }
        let before=try held(fd,mode)
        guard try visible(d,member,mode)==before else { throw Fault.changed }
        var data=Data(), buffer=[UInt8](repeating:0,count:8192)
        while true {
            let n=buffer.withUnsafeMutableBytes { Glibc.read(fd,$0.baseAddress!,$0.count) }
            if n==0 { break }
            if n<0 && errno==EINTR { continue }
            guard n>0,n<=cap-data.count else { throw Fault.source }
            data.append(contentsOf:buffer.prefix(n))
        }
        guard !data.isEmpty,data.count==before.size,try held(fd,mode)==before,
              try visible(d,member,mode)==before else { throw Fault.changed }
        return (data,before)
    }
    private func write(_ fd:Int32,_ data:Data)throws {
        try data.withUnsafeBytes { b in
            var i=0
            while i<b.count {
                let n=Glibc.write(fd,b.baseAddress!.advanced(by:i),b.count-i)
                if n<0 && errno==EINTR {continue}
                guard n>0 else {throw Fault.write}
                i+=n
            }
        }
    }
    private func valid(_ source:Source)->Bool {
        source.digest.count==64 && source.digest.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) } &&
        source.owner=="owned."+source.digest && source.file==source.digest+".docx"
    }
    func requestOriginal(_ source:Source)throws->Ticket {
        guard valid(source),leases.count<4 else {throw Fault.source}
        let (bytes,originalShape)=try read(originals,source.file,0o600)
        guard try hash(bytes)==source.digest else {throw Fault.digest}
        let token=UUID().uuidString.lowercased(), member=token+".docx"
        try checkDirectory(previews)
        let fd=Glibc.openat(previews.fd,member,O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC,mode_t(0o600))
        guard fd>=0 else {throw Fault.create}
        defer { _=Glibc.close(fd) }
        let initial=try held(fd,0o600)
        var admitted=false
        defer {
            // A failed prepare may clean only its own still-identical member.
            // Failure to establish identity is HOLD, not authority to unlink.
            if !admitted,let current=(try? visible(previews,member,0o600)) ?? (try? visible(previews,member,0o400)),
               current.id==initial.id { _=unlinkat(previews.fd,member,0) }
        }
        guard try visible(previews,member,0o600)==initial else {throw Fault.changed}
        try write(fd,bytes)
        guard fchmod(fd,mode_t(0o400))==0,fsync(fd)==0 else {throw Fault.write}
        let current=try held(fd,0o400), (copy,copyShape)=try read(previews,member,0o400)
        let (again,againShape)=try read(originals,source.file,0o600)
        guard current.id==initial.id,current==copyShape,initial.id != originalShape.id,
              copy==bytes,again==bytes,againShape==originalShape,try hash(copy)==source.digest else {throw Fault.changed}
        let ticket=Ticket(owner:source.owner,token:token,previewURL:URL(fileURLWithPath:previews.path).appendingPathComponent(member))
        guard ticket.previewURL.path != originals.path+"/"+source.file else {throw Fault.changed}
        leases[token]=Lease(ticket:ticket,member:member,shape:copyShape,digest:source.digest)
        latest[source.owner]=token; wants[source.owner] = .originalRequested; active=ticket
        admitted=true
        return ticket
    }
    // An actual future adapter must still obtain current canPreview evidence.
    // No callback is treated as success here.
    func preparedURL(_ ticket:Ticket)throws->URL {
        guard active==ticket,latest[ticket.owner]==ticket.token,
              let lease=leases[ticket.token],lease.ticket==ticket else {throw Fault.stale}
        let (bytes,current)=try read(previews,lease.member,0o400)
        guard current==lease.shape,try hash(bytes)==lease.digest else {throw Fault.changed}
        return ticket.previewURL
    }
    // A genuine explicit adaptive *request* is owner-local; no implicit
    // preview dismissal can alter another owner's active or newer request.
    func requestAdaptive(_ owner:String) {
        wants[owner] = .adaptive
        latest[owner] = nil
        if active?.owner==owner { active=nil }
    }
    func cleanup(_ ticket:Ticket)throws {
        guard let lease=leases[ticket.token],lease.ticket==ticket else {throw Fault.stale}
        let (bytes,current)=try read(previews,lease.member,0o400)
        guard current==lease.shape,try hash(bytes)==lease.digest,
              try visible(previews,lease.member,0o400)==lease.shape else {throw Fault.cleanup}
        guard unlinkat(previews.fd,lease.member,0)==0 else {throw Fault.cleanup}
        var absent=stat()
        guard fstatat(previews.fd,lease.member,&absent,AT_SYMLINK_NOFOLLOW) != 0,errno==ENOENT else {throw Fault.cleanup}
        leases[ticket.token]=nil
        if latest[ticket.owner]==ticket.token {
            latest[ticket.owner]=nil; wants[ticket.owner] = .adaptive
        }
        if active==ticket {active=nil}
    }
}
