from pathlib import Path
from hashlib import sha256

def exact(path,h):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=h:raise ValueError("source pin")
    return raw.decode()

def need(ok):
    if not ok: raise ValueError("source/fixture contract")

s=exact("ImportedBook.swift","b5c0eb8dcead9bd572595e24e7f2949d9426da6d5403a87cd9fffdb5b00abd0f")
c=exact("CollectionStore.swift","3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d")
c=c[c.index("    private func drain()"):c.index("    func ",c.index("    private func drain()")+len("    private func drain()"))]
need(c.index("book = try ImportedBook.open(url)") < c.index("let hash = SHA256.hash(data: bytes)")
     < c.index("FileManager.default.copyItem(at: url, to: dest)")
     < c.index("if change({ $0.volumes.insert(volume, at: 0) })")
     < c.index('message = "无法入馆，请核对文件格式、可用空间及是否有加密保护。"'))
p=s.index("    private static func parse(")
a=s.index('        } else {\n            guard size <= 8 << 20 else { throw Failure.tooLarge }\n            let data = try snapshot ?? Data(contentsOf: url)',p)
z=s.index('        var paragraphs = [String]()',a)
decoder=s[s.index("\n",a)+1:s.rindex("        }\n",a,z)]
finish=s[z:s.index("        return ImportedBook(",z)]
limit_line="        guard size <= 128 << 20 else { throw Failure.tooLarge }\n"
need(limit_line in s[p:a])
failure_line="    enum Failure: Error { case invalid, tooLarge, empty }\n"
need(s.count(failure_line)==1 and 'String(decoding:' not in decoder)
out='''import Foundation
// Verbatim stock TXT branch and paragraph gate within a fixture wrapper.
// Not whole ImportedBook, CollectionStore, URI access or app acceptance.
enum StockTXTExcerpt {
'''+failure_line+'''    static func read(_ url: URL, snapshot: Data?) throws -> [String] {
        let size = try snapshot?.count ?? url.resourceValues(forKeys: [.fileSizeKey]).fileSize ?? Int.max
        var blocks = [String]()
'''+limit_line+decoder+finish+'''        return paragraphs
    }
}
'''
Path("StockTXTExcerpt.swift").write_text(out)
bad=bytes.fromhex("41 c3 28 0a")
try: bad.decode("utf-8",errors="strict")
except UnicodeDecodeError:pass
else:raise ValueError("strict arm unexpectedly passed")
need(bad.decode("utf-8",errors="replace")=="A\ufffd(\n")
white="\u00a0\u2003\u3000\u2028\n"
literal="A\ufffd("
need(white.encode().decode()==white and white.strip()=="" and len(white.encode())>0)
need(literal.encode().decode()==literal and literal!=bad)
need(bytes.fromhex("ff fe 41 00").decode("utf-16")=="A")
print("source routing + four-byte strict/lossy contrast + Unicode/literal/UTF16 controls")
