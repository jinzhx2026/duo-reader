#if os(iOS) && DUO_DARWIN_PRIVATE_PROBE
import Foundation
import CryptoKit
import Darwin
import UIKit

/// Deliberately test-host only, never an App storage implementation.
/// Caller must install under a fresh independent test bundle; there is no
/// arbitrary directory/member/key/raw API exposed to a renderer or user.
@MainActor enum DuoDarwinPrivatePublicationProbe {
    enum Outcome: String {
        case acknowledged, heldBeforeMutation, heldAfterAttempt
    }
    private enum Fault: Error { case unavailable, identity, bounds, io, existing, uncertain }
    private struct Tag: Equatable { let dev: dev_t; let ino: ino_t }
    private struct Meta: Equatable { let tag: Tag; let length: Int; let links: nlink_t }
    private struct Image: Equatable { let raw: Data; let tag: Tag }
    private enum Member: String { case immutable = "probe.immutable", current = "probe.current" }
    private enum Publish { case noReplace, replace(Image) }
    private static let testBundle = "org.duoreader.darwin-private-probe"
    private static let cap = 1 << 18

    private static func available() throws {
        guard UIApplication.shared.isProtectedDataAvailable else { throw Fault.unavailable }
    }
    private static func tag(_ value: stat) -> Tag { Tag(dev:value.st_dev,ino:value.st_ino) }
    private static func folder(_ value:stat, exactPrivate:Bool) throws -> Tag {
        guard (value.st_mode & mode_t(S_IFMT)) == mode_t(S_IFDIR),
              value.st_uid == geteuid(),
              !exactPrivate || (value.st_mode & mode_t(0o7777)) == mode_t(0o700)
        else { throw Fault.identity }
        return tag(value)
    }
    private static func file(_ value:stat, links:nlink_t = 1) throws -> Meta {
        guard (value.st_mode & mode_t(S_IFMT)) == mode_t(S_IFREG),
              (value.st_mode & mode_t(0o7777)) == mode_t(0o600),
              value.st_uid == geteuid(),value.st_nlink == links else { throw Fault.identity }
        guard value.st_size >= 0,value.st_size <= off_t(cap) else { throw Fault.bounds }
        return Meta(tag:tag(value),length:Int(value.st_size),links:links)
    }
    private static func held(_ fd:Int32, links:nlink_t = 1) throws -> Meta {
        var value=stat()
        guard fstat(fd,&value)==0 else { throw Fault.identity }
        return try file(value,links:links)
    }
    private static func visible(_ dir:Int32,_ name:String,links:nlink_t = 1) throws -> Meta {
        var value=stat()
        guard fstatat(dir,name,&value,AT_SYMLINK_NOFOLLOW)==0 else { throw Fault.identity }
        return try file(value,links:links)
    }
    private static func missing(_ dir:Int32,_ name:String) throws -> Bool {
        try available()
        var value=stat()
        if fstatat(dir,name,&value,AT_SYMLINK_NOFOLLOW)==0 { return false }
        guard errno == ENOENT else { throw Fault.io }
        return true
    }
    private static func read(_ dir:Int32,_ name:String) throws -> Image {
        try available()
        let fd=Darwin.openat(dir,name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK)
        guard fd>=0 else { throw Fault.io }
        defer { _ = Darwin.close(fd) }
        let before=try held(fd)
        guard try visible(dir,name)==before else { throw Fault.identity }
        var raw=Data(),buf=[UInt8](repeating:0,count:4096)
        while true {
            let n=buf.withUnsafeMutableBytes { Darwin.read(fd,$0.baseAddress!,$0.count) }
            if n==0 { break }
            if n<0 && errno==EINTR { continue }
            guard n>0,n<=cap-raw.count else { throw Fault.io }
            raw.append(contentsOf:buf.prefix(n))
        }
        try available()
        guard raw.count==before.length,try held(fd)==before,try visible(dir,name)==before
        else { throw Fault.identity }
        return Image(raw:raw,tag:before.tag)
    }
    private static func write(_ fd:Int32,_ raw:Data) throws {
        guard !raw.isEmpty,raw.count<=cap else { throw Fault.bounds }
        try raw.withUnsafeBytes { buf in
            var off=0
            while off<buf.count {
                let n=Darwin.write(fd,buf.baseAddress!.advanced(by:off),buf.count-off)
                if n<0 && errno==EINTR { continue }
                guard n>0 else { throw Fault.io }
                off+=n
            }
        }
    }
    private static func protect(_ url:URL,dir:Int32,name:String,fd:Int32,expected:Meta) throws {
        // Path-based Foundation setting only inside the exclusive fresh host
        // sandbox. Exact descriptor/name checks bracket the operation.
        try available()
        guard try held(fd)==expected,try visible(dir,name)==expected else { throw Fault.identity }
        try FileManager.default.setAttributes([.protectionKey:FileProtectionType.complete],ofItemAtPath:url.path)
        let attrs=try FileManager.default.attributesOfItem(atPath:url.path)
        guard (attrs[.protectionKey] as? FileProtectionType) == .complete,
              try held(fd)==expected,try visible(dir,name)==expected else { throw Fault.identity }
    }
    private static func publish(_ dir:Int32,url:URL,member:Member,raw:Data,mode:Publish,
                                attempted:inout Bool) throws -> Image {
        try available()
        let name=member.rawValue
        if case .replace(let old)=mode {
            guard old.raw != raw,try read(dir,name)==old else { throw Fault.identity }
        }
        let temp="probe.tmp."+UUID().uuidString
        let fd=Darwin.openat(dir,temp,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,mode_t(0o600))
        guard fd>=0 else { throw Fault.io }
        defer { _ = Darwin.close(fd) }
        let initial=try held(fd)
        var syscallAttempted=false,knownNoReplaceExisting=false
        defer {
            // Never discard a staged name after an ambiguous publication.
            if (!syscallAttempted || knownNoReplaceExisting),
               let own=try? visible(dir,temp),own.tag==initial.tag {
                _ = unlinkat(dir,temp,0)
            }
        }
        try protect(url.appendingPathComponent(temp,isDirectory:false),dir:dir,name:temp,fd:fd,expected:initial)
        try write(fd,raw)
        guard fsync(fd)==0 else { throw Fault.io }
        let staged=try read(dir,temp),complete=try held(fd)
        guard staged.raw==raw,staged.tag==initial.tag,complete.tag==initial.tag,
              complete.length==raw.count,try visible(dir,temp)==complete else { throw Fault.identity }
        try available()
        switch mode {
        case .noReplace:
            // No preflight existence predicate replaces the no-replace syscall.
            syscallAttempted=true
            if linkat(dir,temp,dir,name,0) != 0 {
                if errno==EEXIST {
                    // Only our staged inode may be removed; prove cleanup
                    // before continuing beyond this expected negative case.
                    guard try visible(dir,temp)==complete,unlinkat(dir,temp,0)==0,
                          try missing(dir,temp),fsync(dir)==0 else { attempted=true; throw Fault.uncertain }
                    knownNoReplaceExisting=true; throw Fault.existing
                }
                attempted=true; throw Fault.uncertain
            }
            attempted=true
            let h=try held(fd,links:2),t=try visible(dir,temp,links:2),v=try visible(dir,name,links:2)
            guard h.tag==initial.tag,h.length==raw.count,h==t,h==v,
                  unlinkat(dir,temp,0)==0,try missing(dir,temp),
                  try held(fd)==complete,try visible(dir,name)==complete else { throw Fault.uncertain }
        case .replace(let old):
            guard try read(dir,name)==old,try visible(dir,temp)==complete else { throw Fault.identity }
            syscallAttempted=true;attempted=true
            guard renameat(dir,temp,dir,name)==0 else { throw Fault.uncertain }
        }
        // Do not translate an error, including directory sync refusal, into ACK.
        try available()
        guard fsync(dir)==0 else { throw Fault.uncertain }
        let actual=try read(dir,name)
        let attrs=try FileManager.default.attributesOfItem(atPath:url.appendingPathComponent(name,isDirectory:false).path)
        guard actual==staged,try missing(dir,temp),
              (attrs[.protectionKey] as? FileProtectionType) == .complete,
              try read(dir,name)==actual else { throw Fault.uncertain }
        return actual
    }

    /// One fresh sandbox-only run. All data synthetic. Never removes existing
    /// child or record. No live UserDefaults, no app-group or external bookmark.
    /// The independent disposable test app is removed by the test harness only.
    static func run() -> Outcome {
        var attempted=false
        do {
            guard Bundle.main.bundleIdentifier==testBundle else { throw Fault.identity }
            try available()
            let empty=Data(SHA256.hash(data:Data()))
            let abc=Data(SHA256.hash(data:Data("abc".utf8)))
            guard empty.count==32,empty.map({String(format:"%02x",$0)}).joined() ==
                "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
                  abc.count==32,abc.map({String(format:"%02x",$0)}).joined() ==
                  "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
            else { throw Fault.identity }
            let fm=FileManager.default
            // System URL is authoritative for the disposable test host only.
            // Resolve system alias once (iOS /var vs /private/var); thereafter
            // all generated descendants use a retained directory descriptor.
            let support=try fm.url(for:.applicationSupportDirectory,in:.userDomainMask,
                                   appropriateFor:nil,create:false).resolvingSymlinksInPath().standardizedFileURL
            let home=URL(fileURLWithPath:NSHomeDirectory(),isDirectory:true).resolvingSymlinksInPath().standardizedFileURL
            guard support.path.hasPrefix(home.path+"/") else { throw Fault.identity }
            let parent=Darwin.open(support.path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)
            guard parent>=0 else { throw Fault.io }
            defer { _ = Darwin.close(parent) }
            var a=stat(),b=stat()
            guard fstat(parent,&a)==0,lstat(support.path,&b)==0,
                  try folder(a,exactPrivate:false)==folder(b,exactPrivate:false)
            else { throw Fault.identity }
            let child="DuoDarwinProbe."+UUID().uuidString
            attempted=true
            guard mkdirat(parent,child,mode_t(0o700))==0 else { throw Fault.existing }
            let dir=Darwin.openat(parent,child,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)
            guard dir>=0 else { throw Fault.uncertain }
            defer { _ = Darwin.close(dir) }
            var c=stat(),d=stat()
            guard fstat(dir,&c)==0,fstatat(parent,child,&d,AT_SYMLINK_NOFOLLOW)==0,
                  try folder(c,exactPrivate:true)==folder(d,exactPrivate:true),
                  fsync(parent)==0 else { throw Fault.uncertain }
            let url=support.appendingPathComponent(child,isDirectory:true)
            let first=Data("duo.synthetic.baseline".utf8),second=Data("duo.synthetic.revision.2".utf8)
            let immutable=try publish(dir,url:url,member:.immutable,raw:first,mode:.noReplace,attempted:&attempted)
            do {
                _ = try publish(dir,url:url,member:.immutable,raw:second,mode:.noReplace,attempted:&attempted)
                throw Fault.uncertain
            } catch Fault.existing {}
            guard try read(dir,Member.immutable.rawValue)==immutable else { throw Fault.uncertain }
            let current=try publish(dir,url:url,member:.current,raw:first,mode:.noReplace,attempted:&attempted)
            let replacement=try publish(dir,url:url,member:.current,raw:second,mode:.replace(current),attempted:&attempted)
            try available()
            guard try read(dir,Member.immutable.rawValue)==immutable,
                  try read(dir,Member.current.rawValue)==replacement,
                  replacement.raw==second,replacement.tag != current.tag,
                  fstat(dir,&c)==0,fstatat(parent,child,&d,AT_SYMLINK_NOFOLLOW)==0,
                  try folder(c,exactPrivate:true)==folder(d,exactPrivate:true),
                  try fm.contentsOfDirectory(atPath:url.path).sorted()==[Member.current.rawValue,Member.immutable.rawValue].sorted()
            else { throw Fault.uncertain }
            return .acknowledged
        } catch { return attempted ? .heldAfterAttempt : .heldBeforeMutation }
    }
}
#endif
