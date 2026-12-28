"""Exact dormant Markdown recovery admission on reviewed inert integration only."""
import argparse,difflib,hashlib,subprocess as sp,sys,tempfile,types
from pathlib import Path
sys.dont_write_bytecode=True
ANCHOR='bfe7d7cf56e55063f93ffa8c29438683ed9c0a45';ATREE='4d8a9f52ef01c8436c00b26bcec00216e22bb5a6'
BASE='a1eaa8394be1974d2fd556ca9719326d4b69b5a8';TREE='b6b135a4873b9b24c0bbccd89356bf0dd2e58aa4'
OLD='ci/markdown-app-integration-draft';DERIVE='e8ecbd3e764c51cb382d3e2ec7975568dae395faecd2697d91e401b14dc9e781';DIFF='4693f0b89412b8f87a58ef2c634f57f8864711a0531c0f23a914852b34458848'
STORE='DuoReader/CollectionStore.swift';PARSER='DuoReader/MarkdownPreview.swift';VOLUME='DuoReader/MarkdownVolume.swift'
HERE=Path(__file__).resolve().parent
HELPER='''// A Markdown tombstone can be restored via manual selection or a
// different incoming extension with the same digest. Admit the winning
// archive's original bytes, never the incoming type alone.
enum MarkdownRecoveryAdmission {
    static func check(file: String, digest: String, read: (String) throws -> Data) throws {
        guard file.lowercased().hasSuffix(".md") else { return }
        let digits = digest.utf8
        guard digits.count == 64,
              digits.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
              file == digest + ".md" else { throw MarkdownArchive.Failure.invalid }
        let bytes = try read(digest)
        _ = try MarkdownPreview.prepare(bytes, mode: .source)
    }
}

'''
INSERT='''        // Re-admit only Markdown's winning archived original, before
        // changing any row (including multi-selection or TXT re-import).
        do {
            for entry in entries {
                let book = entry.book
                try MarkdownRecoveryAdmission.check(file: book.file, digest: book.id) { digest in
                    try MarkdownArchive.read(url(book), digest: digest)
                }
            }
        } catch {
            message = "Markdown 原件已损坏或无法验证，未恢复图书。"
            return false
        }
'''
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120,umask=0o022)
def exact(repo,ref,path,h):
 p=repo/path;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show',BASE+':'+path)==git(repo,'show',ref+':'+path),'exact frozen input '+path);return raw
def project(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for r,t in ((ANCHOR,ATREE),(BASE,TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact frozen tree');git(repo,'merge-base','--is-ancestor',r,ref)
 need(git(repo,'ls-tree','-r',BASE,'--',OLD)==git(repo,'ls-tree','-r',ref,'--',OLD),'exact previous inert package')
 raw=exact(repo,ref,OLD+'/derive.py',DERIVE);m=types.ModuleType('previous_markdown_proposal');m.__file__=str(repo/OLD/'derive.py');exec(compile(raw,m.__file__,'exec'),m.__dict__)
 formal,new=m.derive(repo);need(m.patch(repo).encode()==exact(repo,ref,OLD+'/PROPOSED.diff',DIFF),'exact originally reviewed patch')
 need(sha(new[VOLUME].encode())=='912dc6e9d59b9c3c6905e08c9872adb29648d27ed20e5fbec0aec3c5fb649e23' and sha(new[PARSER].encode())==m.PREVIEW,'exact original archive and actual Linux-tested parser')
 return new
def derive(repo):
 old=project(repo);text=old[STORE]
 anchor='@MainActor\nfinal class CollectionStore: ObservableObject {'
 call='''        guard change({ $0.recover(ids) }) else { return false }
        message = nil
        return true
'''
 need(text.count(anchor)==text.count(call)==1,'exact unique dormant recovery anchors')
 out=text.replace(anchor,HELPER+anchor,1).replace(call,INSERT+call,1)
 need(out.replace(HELPER,'',1).replace(INSERT,'',1)==text,'only exact two additive hunks')
 patch='diff --git a/'+STORE+' b/'+STORE+'\n'+''.join(difflib.unified_diff(text.splitlines(True),out.splitlines(True),'a/'+STORE,'b/'+STORE))
 # Helper extraction is exact actual candidate declaration, no alternate implementation.
 start=out.index('// A Markdown tombstone');end=out.index(anchor,start);helper=out[start:end].encode()
 archive=old[VOLUME].split('enum MarkdownArchive {',1)[1].split('\nstruct MarkdownVolume:',1)[0]
 source={'MarkdownRecoveryAdmission.swift':b'import Foundation\n\n'+helper,'MarkdownArchive.swift':('import Foundation\nimport CryptoKit\n\nenum MarkdownArchive {'+archive).encode(),'MarkdownPreview.swift':old[PARSER].encode()}
 return old,out,patch.encode(),source
def audit(repo):
 old,new,patch,source=derive(repo);need(patch==(HERE/'recovery.patch').read_bytes(),'exact tracked candidate patch')
 with tempfile.TemporaryDirectory(prefix='markdown-recovery-source-') as d:
  root=Path(d);f=root/STORE;f.parent.mkdir();f.write_bytes(old[STORE].encode());f.chmod(0o644);pf=root/'patch';pf.write_bytes(patch)
  paths=git(root,'apply','--numstat','-z',str(pf)).rstrip(b'\0').split(b'\0');need(len(paths)==1 and paths[0].split(b'\t',2)[2].decode()==STORE,'exact one path delta')
  git(root,'apply','--check','--whitespace=error',str(pf));git(root,'apply','--whitespace=error',str(pf));need(f.read_bytes()==new.encode() and f.stat().st_mode&0o777==0o644,'exact real patch apply')
  git(root,'apply','--reverse','--check','--whitespace=error',str(pf));git(root,'apply','--reverse','--whitespace=error',str(pf));need(f.read_bytes()==old[STORE].encode(),'exact real inverse')
 return dict(path=STORE,before=sha(old[STORE].encode()),after=sha(new.encode()),patch=sha(patch),extracts={p:sha(b) for p,b in source.items()}),source
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();m,source=audit(a.repo)
 if a.out:
  root=a.repo.resolve();out=a.out.resolve();need(not out.exists() and not out.is_relative_to(root) and not root.is_relative_to(out),'fresh disjoint extract');out.mkdir(mode=0o700)
  for n,b in source.items():
   with (out/n).open('xb') as f:f.write(b)
 import json
 print(json.dumps(m,sort_keys=True))
