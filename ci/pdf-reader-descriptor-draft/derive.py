"""Exact dormant PDF same-descriptor read candidate; no formal edit or native."""
import base64,hashlib,subprocess as sp
REF='1cb3f3a3adabc40d4673681fe33a99b92338d3b9'
PATH='DuoReader/PDFVolume.swift'
PRE='8c84c07f334dce8a4dc1eeb6c7649c3cce553dd68cb2c8f315308b96bef85fa3'
POST='22f5d86d7769d8d17894d4a96c88a6d19bb82d1bc09139b0792ed8e5688e0e92'
HOST_SHA='107a3e44f86db513b7b1c3b5575b4e31d4ab33a045f7e10675b95f437c8d0938'
OLD='''    static func read(_ url: URL, id: String) throws -> Data {
        let info = try url.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey, .fileSizeKey])
        guard info.isRegularFile == true, info.isSymbolicLink != true, let size = info.fileSize,
              size > 0, size <= 128 << 20 else { throw Failure.malformed }
        let data = try Data(contentsOf: url)
        guard data.count == size,
              SHA256.hash(data: data).map({ String(format: "%02x", $0) }).joined() == id
        else { throw Failure.changed }
        return data
    }
'''
NEW='''    static func read(_ url: URL, id: String) throws -> Data {
        guard url.isFileURL else { throw Failure.malformed }
        let fd = url.withUnsafeFileSystemRepresentation { path -> Int32 in
            guard let path else { return -1 }
            return Darwin.open(path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)
        }
        guard fd >= 0 else { throw Failure.malformed }
        defer { _ = Darwin.close(fd) }
        var before = stat()
        guard Darwin.fstat(fd, &before) == 0,
              (before.st_mode & mode_t(S_IFMT)) == mode_t(S_IFREG),
              before.st_size > 0, before.st_size <= off_t(128 << 20)
        else { throw Failure.malformed }
        let size = Int(before.st_size)
        var data = Data(), buffer = [UInt8](repeating: 0, count: 256 * 1024)
        data.reserveCapacity(size)
        // Read the same verified descriptor, never reopen the path.
        while true {
            let n = buffer.withUnsafeMutableBytes { raw in
                Darwin.read(fd, raw.baseAddress, raw.count)
            }
            if n < 0 && errno == EINTR { continue }
            guard n >= 0 else { throw Failure.malformed }
            if n == 0 { break }
            guard n <= size - data.count else { throw Failure.changed }
            data.append(contentsOf: buffer.prefix(n))
        }
        func same(_ a: stat, _ b: stat) -> Bool {
            (b.st_mode & mode_t(S_IFMT)) == mode_t(S_IFREG) &&
            a.st_dev == b.st_dev && a.st_ino == b.st_ino && a.st_size == b.st_size &&
            a.st_mtimespec.tv_sec == b.st_mtimespec.tv_sec &&
            a.st_mtimespec.tv_nsec == b.st_mtimespec.tv_nsec &&
            a.st_ctimespec.tv_sec == b.st_ctimespec.tv_sec &&
            a.st_ctimespec.tv_nsec == b.st_ctimespec.tv_nsec
        }
        var after = stat(), atPath = stat()
        let rc = url.withUnsafeFileSystemRepresentation { path -> Int32 in
            guard let path else { return -1 }
            return Darwin.lstat(path, &atPath)
        }
        guard data.count == size, Darwin.fstat(fd, &after) == 0, rc == 0,
              same(before, after), same(before, atPath),
              SHA256.hash(data: data).map({ String(format: "%02x", $0) }).joined() == id
        else { throw Failure.changed }
        return data
    }
'''
PDF_B64='JVBERi0xLjQKJeLjz9MKMSAwIG9iago8PCAvVHlwZSAvQ2F0YWxvZyAvUGFnZXMgMiAwIFIgPj4KZW5kb2JqCjIgMCBvYmoKPDwgL1R5cGUgL1BhZ2VzIC9LaWRzIFszIDAgUl0gL0NvdW50IDEgPj4KZW5kb2JqCjMgMCBvYmoKPDwgL1R5cGUgL1BhZ2UgL1BhcmVudCAyIDAgUiAvTWVkaWFCb3ggWzAgMCA3MiA3Ml0gL1Jlc291cmNlcyA8PCAvWE9iamVjdCA8PCAvSW0wIDQgMCBSID4+ID4+IC9Db250ZW50cyA1IDAgUiA+PgplbmRvYmoKNCAwIG9iago8PCAvVHlwZSAvWE9iamVjdCAvU3VidHlwZSAvSW1hZ2UgL1dpZHRoIDEgL0hlaWdodCAxIC9Db2xvclNwYWNlIC9EZXZpY2VHcmF5IC9CaXRzUGVyQ29tcG9uZW50IDggL0xlbmd0aCAxID4+CnN0cmVhbQqACmVuZHN0cmVhbQplbmRvYmoKNSAwIG9iago8PCAvTGVuZ3RoIDI5ID4+CnN0cmVhbQpxCjcyIDAgMCA3MiAwIDAgY20KL0ltMCBEbwpRCmVuZHN0cmVhbQplbmRvYmoKeHJlZgowIDYKMDAwMDAwMDAwMCA2NTUzNSBmIAowMDAwMDAwMDE1IDAwMDAwIG4gCjAwMDAwMDAwNjQgMDAwMDAgbiAKMDAwMDAwMDEyMSAwMDAwMCBuIAowMDAwMDAwMjQ5IDAwMDAwIG4gCjAwMDAwMDAzOTMgMDAwMDAgbiAKdHJhaWxlcgo8PCAvU2l6ZSA2IC9Sb290IDEgMCBSID4+CnN0YXJ0eHJlZgo0NzEKJSVFT0YK'
PDF_SHA='02a11f2617dca7a46631efa10e3ab64f30f3b0cc2dcb325bb12dc9862dd95877'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def original(repo):
    b=git(repo,'show',REF+':'+PATH);need(sha(b)==PRE,'exact formal PDF reader')
    return b
def once(t,a,b):
    need(t.count(a)==1,'unique exact reader anchor');return t.replace(a,b,1)
def transform(raw):
    need(sha(raw)==PRE,'exact formal PDF preimage')
    old=raw.decode()
    new=once(once(old,'import CryptoKit\n','import CryptoKit\nimport Darwin\n'),OLD,NEW)
    need(once(once(new,NEW,OLD),'import CryptoKit\nimport Darwin\n','import CryptoKit\n')==old,'exact reverse')
    # The PDFKit permission/text-layer/OCR gate, display modes and reader
    # position are independent, byte-identical outside this read function.
    out=new.encode();need(sha(out)==POST,'exact preview postimage');return out
def donor():
    b=base64.b64decode(PDF_B64,validate=True);need(sha(b)==PDF_SHA,'exact synthetic image-only PDF bytes')
    return b
def host_extract(raw):
    need(sha(raw)==PRE,'exact original PDF source')
    t=raw.decode()
    need(t.count('enum Failure: Error { case protectedDocument, malformed, changed }')==1 and t.count(OLD)==1,'exact original read and failure types')
    post=transform(raw).decode();need(post.count(NEW)==1,'exact candidate read')
    # Test-only variants insert exactly one rendezvous at the pre-read cut.
    # They preserve all other original/candidate statements. This isolates
    # a deterministic interleaving, not a claim of spontaneous UI race.
    old=once(OLD,'        let data = try Data(contentsOf: url)\n','        try hook?()\n        let data = try Data(contentsOf: url)\n')
    new=once(NEW,'        let size = Int(before.st_size)\n','        let size = Int(before.st_size)\n        try hook?()\n')
    common='    enum Failure: Error { case protectedDocument, malformed, changed }\n    static var hook: (() throws -> Void)?\n'
    out=('import Foundation\nimport CryptoKit\nimport Darwin\n\n'
            'enum LegacyPDFRead {\n'+common+old+'}\n\n'
            'enum CandidatePDFRead {\n'+common+new+'}\n').encode()
    need(sha(out)==HOST_SHA,'exact test-only extracted source');return out
