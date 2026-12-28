"""Source-only narrow archive terminal no-follow open and synthetic fixture."""
from hashlib import sha256
ARCHIVE="d01d746258d32dab56a0179ff67d3c8cd718e0ba4fe97a3a4eabea959872f7c6"
FIXTURE="012cb73121e47b3ec7dab0beb1f252c9dd8c8dd4bbe8a6a637abef26820b857b"
OLD='''        let values = try url.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey, .fileSizeKey])
        guard url.isFileURL, values.isRegularFile == true, values.isSymbolicLink != true,
              let size = values.fileSize, size > 0, size <= MarkdownPreview.maxBytes else { throw Failure.invalid }
        let handle = try FileHandle(forReadingFrom: url)
        defer { try? handle.close() }
'''
NEW='''        guard url.isFileURL else { throw Failure.invalid }
        let path = url.path
        guard !path.utf8.contains(0) else { throw Failure.invalid }
        let fd = path.withCString { Darwin.open($0, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC) }
        guard fd >= 0 else { throw Failure.invalid }
        let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: false)
        defer { try? handle.close() }
        var info = stat()
        guard Darwin.fstat(fd, &info) == 0, (info.st_mode & mode_t(S_IFMT)) == mode_t(S_IFREG),
              info.st_size > 0, info.st_size <= off_t(MarkdownPreview.maxBytes) else { throw Failure.invalid }
        let size = Int(info.st_size)
'''
BEFORE='''        try fm.removeItem(at: md)
        try fm.createSymbolicLink(at: md, withDestinationURL: incoming)
        rejected { try restore() }
'''
AFTER='''        // Warm the identical URL, then replace its terminal component by a real link.
        try restore()
        try fm.removeItem(at: md)
        try fm.createSymbolicLink(at: md, withDestinationURL: incoming)
        var linkInfo = stat()
        let linkStatus = md.path.withCString { Darwin.lstat($0, &linkInfo) }
        precondition(linkStatus == 0 && (linkInfo.st_mode & mode_t(S_IFMT)) == mode_t(S_IFLNK))
        let observedTarget = try fm.destinationOfSymbolicLink(atPath: md.path)
        precondition(observedTarget == incoming.path)
        let targetBytes = try Data(contentsOf: incoming)
        precondition(targetBytes == original && digest(targetBytes) == id)
        rejected { try restore() }
        let targetAfterFailure = try Data(contentsOf: incoming)
        precondition(targetAfterFailure == original)
        try fm.removeItem(at: md)
        try original.write(to: md)
        try restore()
'''
def once(s,a,b):
    if s.count(a)!=1: raise ValueError("exact terminal-open source anchor")
    return s.replace(a,b,1)
def archive(raw):
    if sha256(raw).hexdigest()!=ARCHIVE: raise ValueError("exact archive preimage")
    return once(once(raw.decode(),"import CryptoKit\n","import CryptoKit\nimport Darwin\n"),OLD,NEW).encode()
def fixture(raw):
    if sha256(raw).hexdigest()!=FIXTURE: raise ValueError("exact fixture preimage")
    return once(once(raw.decode(),"import CryptoKit\n","import CryptoKit\nimport Darwin\n"),BEFORE,AFTER).encode()
