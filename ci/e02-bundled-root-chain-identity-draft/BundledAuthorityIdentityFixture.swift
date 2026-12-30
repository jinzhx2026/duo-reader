import Foundation
import Glibc

// Actual isolated same-byte inode substitution at a deterministic call boundary.
// This is not a concurrent attacker, real App storage, or external CAS proof.
@main struct BundledAuthorityIdentityFixture {
    typealias G=BundledFixtureRootProcessGate
    typealias C=BundledFixtureTwoCommandChain
    typealias F=IsolatedNoReplaceFile
    typealias A=BundledLibrarySourceAdmission
    static func fail(_ code:String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_AUTHORITY_IDENTITY_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded identity fixture")
    }
    static func identicalReplacement(_ path:String,member:F.Member,raw:Data) {
        guard member == .envelope || member == .backup,
              !raw.isEmpty,raw.count<=(1<<18),path.hasPrefix("/tmp/duo-record-file."),
              URL(fileURLWithPath:path).standardizedFileURL.path==path,
              URL(fileURLWithPath:path).resolvingSymlinksInPath().path==path else { fail("path") }
        let d=Glibc.open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)
        guard d>=0 else { fail("dir") }
        defer { _=Glibc.close(d) }
        var held=stat(),visible=stat()
        guard fstat(d,&held)==0,lstat(path,&visible)==0,
              (held.st_mode & mode_t(S_IFMT))==mode_t(S_IFDIR),
              (held.st_mode & mode_t(0o7777))==mode_t(0o700),
              held.st_uid==geteuid(),visible.st_dev==held.st_dev,visible.st_ino==held.st_ino
        else { fail("dir") }
        let name=member.rawValue
        var old=stat()
        guard fstatat(d,name,&old,AT_SYMLINK_NOFOLLOW)==0,
              (old.st_mode & mode_t(S_IFMT))==mode_t(S_IFREG),
              (old.st_mode & mode_t(0o7777))==mode_t(0o600),old.st_uid==geteuid(),
              old.st_nlink==1,old.st_size==off_t(raw.count) else { fail("old") }
        let temp="identity.fixture."+UUID().uuidString
        let fd=Glibc.openat(d,temp,O_WRONLY|O_EXCL|O_CREAT|O_NOFOLLOW|O_CLOEXEC,mode_t(0o600))
        guard fd>=0 else { fail("temp") }
        defer { _=Glibc.close(fd) }
        raw.withUnsafeBytes { b in
            var i=0
            while i<b.count {
                let n=Glibc.write(fd,b.baseAddress!.advanced(by:i),b.count-i)
                if n<0 && errno==EINTR { continue }
                guard n>0 else { fail("write") }
                i+=n
            }
        }
        var staged=stat(),tempVisible=stat(),prior=stat()
        guard fsync(fd)==0,fstat(fd,&staged)==0,fstatat(d,temp,&tempVisible,AT_SYMLINK_NOFOLLOW)==0,
              staged.st_size==off_t(raw.count),staged.st_uid==geteuid(),staged.st_nlink==1,
              (staged.st_mode & mode_t(0o7777))==mode_t(0o600),
              (staged.st_mode & mode_t(S_IFMT))==mode_t(S_IFREG),
              staged.st_dev==tempVisible.st_dev,staged.st_ino==tempVisible.st_ino,
              staged.st_dev==old.st_dev,staged.st_ino != old.st_ino,
              fstatat(d,name,&prior,AT_SYMLINK_NOFOLLOW)==0,prior.st_dev==old.st_dev,prior.st_ino==old.st_ino
        else { fail("prepublish") }
        guard renameat(d,temp,d,name)==0,fsync(d)==0 else { fail("replace") }
        var now=stat(),gone=stat()
        guard fstatat(d,name,&now,AT_SYMLINK_NOFOLLOW)==0,
              now.st_dev==staged.st_dev,now.st_ino==staged.st_ino,now.st_nlink==1,
              fstatat(d,temp,&gone,AT_SYMLINK_NOFOLLOW) != 0,errno==ENOENT
        else { fail("postpublish") }
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==4,Set(CommandLine.arguments.dropFirst()).count==3 else { fail("args") }
        let key="reader.sample.mist",text=LibraryText.harbor,pages=text.pages
        guard pages.count>2 else { fail("source") }
        let edition=A.Edition(key:key,editionID:UUID(),title:"雾港来信",author:"林晚舟",text:text,isOwned:false,isPreparedImport:false)
        var initial=ReadingRecord(page:1);initial.toggleBookmark()
        initial.visit(ReadingWindow(count:pages.count,spread:true,anchor:1))
        initial.annotate(1,ReadingAnnotation(text:"identity fixture note",important:true,quote:pages[1],subject:nil))
        let raw=try JSONEncoder().encode(initial)
        for (i,member) in [F.Member.envelope,.backup].enumerated() {
            let path=CommandLine.arguments[i+1],chain=try C(path:path,key:key);try chain.seed(raw)
            let gate=G(),state=chain.inspect(),f=try F(path:path,member:member),before=try f.readCurrent()
            guard case .opened(let ticket,let p)=gate.openForBookCeremony(key:key,window:UUID(),scene:UUID(),route:.fixedReader,edition:edition,store:chain),
                  gate.openingProjection(ticket)==p else { fail("open") }
            #if !DUO_STOCK_AUTHORITY_WITNESS
            guard let proof=chain.authoritySnapshot() else { fail("proof") }
            #endif
            identicalReplacement(path,member:member,raw:before.raw)
            let after=try f.readCurrent()
            guard after.raw==before.raw,after != before,chain.inspect()==state else { fail("witness") }
            #if DUO_STOCK_AUTHORITY_WITNESS
            guard gate.openingProjection(ticket)==p,case .opened(let owner,let next)=gate.completeBookCeremony(ticket),next==p,
                  case .closed(let closed)=gate.close(owner),closed==p else { fail("stock") }
            #else
            guard chain.authoritySnapshot() != proof,
                  gate.openingProjection(ticket)==nil,case .hold=gate.completeBookCeremony(ticket),
                  case .hold=gate.openForBookCeremony(key:key,window:UUID(),scene:UUID(),route:.fixedReader,edition:edition,store:chain),
                  chain.commitBound(.fixedPage(expected:1,target:2),expected:proof).outcome == .hold
            else { fail("repair") }
            #endif
            let p1=try F(path:path,member:.pending1),a1=try F(path:path,member:.ack1)
            guard case .absent=try p1.presence(),case .absent=try a1.presence(),
                  chain.inspect()==state,try f.readCurrent()==after else { fail("no-write") }
        }
        // Positive unchanged identity and real ACK: repair may not simply HOLD all.
        let clean=try C(path:CommandLine.arguments[3],key:key);try clean.seed(raw)
        let gate=G()
        guard case .opened(let ticket,_)=gate.openForBookCeremony(key:key,window:UUID(),scene:UUID(),route:.fixedReader,edition:edition,store:clean),
              case .opened(let owner,_)=gate.completeBookCeremony(ticket),
              let render=gate.designateRenderer(owner,interactive:true),
              let action=gate.issue(owner,renderer:render,intent:.fixedPage(expected:1,target:2)),
              case .acknowledged(let ack)=gate.submit(action),ack.revision==2,ack.record.page==2,
              ack.record.notes==initial.notes,ack.record.seen==initial.seen,ack.record.bookmarks==initial.bookmarks,
              case .closed(let closed)=gate.close(owner),closed==ack else { fail("positive") }
        #if DUO_STOCK_AUTHORITY_WITNESS
        print("E02_STOCK_SAME_BYTES_CHANGED_INODE_AUTHORITY_WITNESS_OK")
        #else
        print("E02_RETAINED_CHAIN_IDENTITY_ROOT_HOLD_AND_ACK_OK")
        #endif
    }
}
