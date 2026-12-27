"""Generate an unapplied unified diff against exact formal source. No app or native work."""
import difflib,hashlib,subprocess,sys
from pathlib import Path
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
AUDITED='387531123fb5da14c8eadab801694f400cf99d34'
PREVIEW='e6a23928eae7da1772e00381217f61f98760534fe173d3d3c5e3aeed4ac6fd20'
PATHS=('Config/Inbox.swift','DuoReader/CollectionStore.swift','DuoReader/LibraryView.swift','DuoReader/PersonalShelf.swift','DuoReader/ShelfView.swift')
def git(repo,*args):return subprocess.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=30).decode()
def edit(raw,a,b):
 if raw.count(a)!=1:raise ValueError('nonunique immutable anchor: '+a[:60])
 return raw.replace(a,b,1)
def derive(repo):
 old={f:git(repo,'show',BASE+':'+f) for f in PATHS}
 if any(git(repo,'show','HEAD:'+p)!=v for p,v in old.items()):
  raise ValueError('formal source drift')
 swift=git(repo,'show',AUDITED+':ci/markdown-local-preview-draft/MarkdownPreview.swift')
 if hashlib.sha256(swift.encode()).hexdigest()!=PREVIEW or swift!=git(repo,'show','HEAD:ci/markdown-local-preview-draft/MarkdownPreview.swift'):
  raise ValueError('audited parser drift')
 new=old.copy()
 f=PATHS[0]; x=old[f]
 x=edit(x,'fallback: String? = nil) throws -> URL','fallback: String? = nil, allowLocalMarkdown: Bool = false) throws -> URL')
 x=edit(x,'guard source.isFileURL, ["txt", "epub", "pdf", "docx"].contains(ext) else',
        'guard source.isFileURL, ["txt", "epub", "pdf", "docx"].contains(ext) ||\n              (allowLocalMarkdown && source.pathExtension.lowercased() == "md" && ext == "md") else')
 x=edit(x,'(["epub", "pdf"].contains(ext) ? 128 : 8) << 20','(ext == "md" ? 1 : (["epub", "pdf"].contains(ext) ? 128 : 8)) << 20')
 x=edit(x,'if ext == "docx" {','if ext == "docx" || ext == "md" {')
 new[f]=x
 f=PATHS[1];x=old[f]
 x=edit(x,'    func receive(_ urls: [URL]) {','''    func receive(_ urls: [URL]) { receive(urls, allowLocalMarkdown: false) }

    func receiveFromShelfFiles(_ urls: [URL]) { receive(urls, allowLocalMarkdown: true) }

    private func receive(_ urls: [URL], allowLocalMarkdown: Bool) {''')
 for scoped in ('true','false'):
  x=edit(x,'copyLocal(url, scoped: '+scoped+')','copyLocal(url, scoped: '+scoped+', allowLocalMarkdown: allowLocalMarkdown)')
 x=edit(x,'private func copyLocal(_ url: URL, scoped: Bool) {','private func copyLocal(_ url: URL, scoped: Bool, allowLocalMarkdown: Bool) {')
 x=edit(x,'BookInbox.stage(url, into: folder)','BookInbox.stage(url, into: folder, allowLocalMarkdown: allowLocalMarkdown)')
 x=edit(x,'导入失败。请选择有效的 TXT、DOCX（各 8 MB 内）或 EPUB、PDF（各 128 MB 内）。','导入失败。请选择有效的 TXT、DOCX（各 8 MB 内）或 EPUB、PDF（各 128 MB 内）；书架「文件」支持 MD（1 MB 内）。')
 x=edit(x,'        for folder in [BookInbox.folder, root.appendingPathComponent("Incoming")].compactMap({ $0 }) {',
        '        let localIncoming = root.appendingPathComponent("Incoming")\n        for folder in [BookInbox.folder, localIncoming].compactMap({ $0 }) {')
 x=edit(x,'            for url in files where ["epub","txt","pdf","docx"].contains(url.pathExtension) { enqueue(url) }',
        '            for url in files where ["epub","txt","pdf","docx"].contains(url.pathExtension) ||\n                (folder == localIncoming && url.pathExtension == "md") { enqueue(url) }')
 x=edit(x,'paragraphs: [], language: nil)\n                    } else {',
        '''paragraphs: [], language: nil)
                    } else if url.pathExtension == "md" {
                        bytes = try MarkdownArchive.read(url)
                        _ = try MarkdownPreview.prepare(bytes, mode: .source)
                        book = ImportedBook(name: url.deletingPathExtension().lastPathComponent,
                                            paragraphs: [], language: nil)
                    } else {''')
 x=edit(x,'_ = try await Task.detached { try VolumePDF.read(archived, id: id) }.value\n                    }',
        '_ = try await Task.detached { try VolumePDF.read(archived, id: id) }.value\n                    } else if url.pathExtension == "md" {\n                        _ = try await Task.detached { try MarkdownArchive.read(archived, digest: id) }.value\n                    }')
 x=edit(x,'                    } else if dest.pathExtension == "docx" {',
        '                    } else if dest.pathExtension == "md" {\n                        _ = try MarkdownArchive.read(dest, digest: id)\n                    } else if dest.pathExtension == "docx" {')
 x=edit(x,'                if url.pathExtension == "docx", error is ImportedBook.Failure {',
        '''                if url.pathExtension == "md", error is MarkdownPreview.Failure || error is MarkdownArchive.Failure {
                    try? FileManager.default.removeItem(at: url)
                    message = "无法导入此 Markdown；请核对原件与 UTF-8 编码，文件不得超过 1 MB。"
                    return
                }
                if url.pathExtension == "docx", error is ImportedBook.Failure {''')
 x=edit(x,'[".txt", ".epub", ".pdf", ".docx"].contains(where: { book.file == book.id + $0 })','[".txt", ".epub", ".pdf", ".docx", ".md"].contains(where: { book.file == book.id + $0 })')
 new[f]=x
 f=PATHS[2];x=edit(old[f],'                collection.receive(urls)','                collection.receiveFromShelfFiles(urls)')
 x=edit(x,'let source = flying.owned.map { CollectionPassages.Source(digest: $0.id, file: collection.url($0)) }','''let source = flying.owned.flatMap { item in
                    item.file.hasSuffix(".md") ? nil : CollectionPassages.Source(digest: item.id, file: collection.url(item))
                }''')
 new[f]=x
 f=PATHS[3];new[f]=edit(old[f],'if let docx = UTType(filenameExtension: "docx") { types.append(docx) }',
  'if let docx = UTType(filenameExtension: "docx") { types.append(docx) }\n        if let markdown = UTType(filenameExtension: "md") { types.append(markdown) }')
 f=PATHS[4];new[f]=edit(old[f],'                        } else if let volume = book.owned {\n                            VolumeText',
  '''                        } else if let volume = book.owned, volume.file.hasSuffix(".md") {
                            MarkdownVolume(volume: volume, insets: insets) {
                                guard closing == nil else { return }
                                closing = book
                            }
                            .allowsHitTesting(closing == nil)
                            .accessibilityHidden(closing != nil)
                        } else if let volume = book.owned {
                            VolumeText''')
 new['DuoReader/MarkdownPreview.swift']=swift
 new['DuoReader/MarkdownVolume.swift']=Path(__file__).with_name('MarkdownVolume.swift.in').read_text()
 return old,new
def patch(repo):
 old,new=derive(repo)
 return ''.join(''.join(difflib.unified_diff(old.get(f,'').splitlines(keepends=True),body.splitlines(keepends=True),
     fromfile='a/'+f if f in old else '/dev/null',tofile='b/'+f)) for f,body in new.items() if old.get(f)!=body)
if __name__=='__main__': print(patch(Path(sys.argv[1]).resolve()),end='')
