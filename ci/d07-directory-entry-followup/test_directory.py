"""Actual source pins plus independent local POSIX/selection model (not Swift)."""
import hashlib,importlib.util,json,os,stat,subprocess as sp,sys,tempfile,unittest,unicodedata
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
REF="95ec3533440d8fd68b6b02a990a85b24d90d3f36"
SHA=lambda b:hashlib.sha256(b).hexdigest()
def equivalent(a,b):
    try:return unicodedata.normalize("NFD",a.decode())==unicodedata.normalize("NFD",b.decode())
    except UnicodeDecodeError:return False
def choose(requested,selected,entries,cap=4096):
    """Separate deterministic model; entries are raw (name,nofollow identity)."""
    match=None;uncertain=False
    for i,(name,ident) in enumerate(entries):
        if i>=cap:return None
        if name==requested:return name if ident==selected else None
        if equivalent(name,requested):
            if ident is None:uncertain=True
            elif ident==selected:
                if match is not None:uncertain=True
                else:match=name
    return match if not uncertain and len(entries)<cap else None
def ident(path):
    s=os.lstat(path);return (s.st_dev,s.st_ino,stat.S_IFMT(s.st_mode))
class Tests(unittest.TestCase):
    def test_exact_layered_patch_and_extraction(self):
        p=REPO/"ci/d07-capability-followup/run.py"
        spec=importlib.util.spec_from_file_location("capability_prior_test",p);prior=importlib.util.module_from_spec(spec)
        cwd=Path.cwd()
        try:
            os.chdir(REPO);spec.loader.exec_module(prior)
            _,follow,_,_,_=prior.load(REPO,REF);_,final=follow.reconstruct(REPO,REF)
        finally:os.chdir(cwd)
        pins=json.loads((HERE/"pins.json").read_text())
        self.assertEqual(SHA((HERE/"directory-entry.patch").read_bytes()),pins["patch_sha"])
        self.assertEqual(SHA((HERE/"DownloadDirectoryEntryChecks.swift").read_bytes()),pins["fixture_sha"])
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for n,h in pins["pre"].items():
                self.assertEqual(SHA(final[n]),h);p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(final[n])
            for cmd in (["git","apply","--check","--whitespace=error"],["git","apply","--whitespace=error"]):sp.run([*cmd,str(HERE/"directory-entry.patch")],cwd=root,check=True)
            for n,h in pins["post"].items():self.assertEqual(SHA((root/n).read_bytes()),h)
            rules=(root/"DuoReader/SourcePolicy.swift").read_text()
            self.assertIn("import Darwin",rules)
            lines=rules.splitlines(keepends=True);self.assertEqual(sum(x.startswith("@MainActor") for x in lines),1)
            end=next(i for i,x in enumerate(lines) if x.startswith("@MainActor"))
            raw=("import Foundation\nimport Darwin\n"+"".join(x for x in lines[:end] if not x.startswith("import "))).encode()
            self.assertEqual(SHA(raw),pins["rules_sha"])
            for token in ("maximumEntries = 4096","Darwin.opendir","Darwin.readdir","Darwin.fstatat","AT_SYMLINK_NOFOLLOW","raw == input.leaf","candidate == requested","observed == selected","!uncertain","Self.identity(fd, input.leaf) == selected","generatedDownload"):
                self.assertIn(token,rules)
            c=(root/"DuoReader/CollectionStore.swift").read_text()
            self.assertIn('message = "无法确认待入馆文件，请重新选择。"',c)
            self.assertIn("defer { active.remove(key); busy = false; drain() }",c)
            self.assertIn("pending.append((url, source, key))",c)
            i=c.index("guard let key = IncomingAdmissionKey.generatedDownload(target), !active.contains(key)")
            j=c.index("try FileManager.default.moveItem(at: staged, to: target)",i)
            k=c.index("enqueue(target, source: source, admittedKey: key)",j)
            self.assertNotIn("await",c[i:k]);self.assertLess(i,j);self.assertLess(j,k)
    def test_real_posix_exact_leaf_hardlink_symlink_and_alias_directory(self):
        with tempfile.TemporaryDirectory() as t:
            parent=os.fsencode(t);name="café.epub".encode();other="café.epub".encode()
            first=os.path.join(parent,name);second=os.path.join(parent,other)
            with open(first,"xb") as f:f.write(b"one")
            try:os.link(first,second)
            except FileExistsError:pass
            else:
                entries=[(x,ident(os.path.join(parent,x))) for x in os.listdir(parent)]
                self.assertEqual(choose(name,ident(first),entries),name)
                self.assertEqual(choose(other,ident(second),entries),other)
                self.assertEqual(ident(first),ident(second))
            leaf=b"symlink.epub";os.symlink(first,os.path.join(parent,leaf))
            entries=[(x,ident(os.path.join(parent,x))) for x in os.listdir(parent)]
            self.assertNotEqual(ident(first),ident(os.path.join(parent,leaf)))
            self.assertEqual(choose(leaf,ident(os.path.join(parent,leaf)),entries),leaf)
            with tempfile.TemporaryDirectory() as alias_parent:
                alias=Path(alias_parent)/"alias";alias.symlink_to(t,target_is_directory=True)
                self.assertEqual(alias.resolve(),Path(t).resolve())
    def test_simulated_foundation_alias_selection_exact_first_and_ambiguity(self):
        a="café.epub".encode();b="café.epub".encode()
        selected=(1,42,stat.S_IFREG)
        self.assertEqual(choose(a,selected,[(b,selected)]),b)
        self.assertEqual(choose(b,selected,[(a,selected)]),a)
        self.assertEqual(choose(a,selected,[(b,selected),(a,selected)]),a)
        self.assertIsNone(choose(a,selected,[(b,(1,43,stat.S_IFREG))]))
        self.assertIsNone(choose(a,selected,[(b,None)]))
        self.assertIsNone(choose(a,selected,[(b,selected),(b,selected)]))
        self.assertIsNone(choose(a,selected,[(b,selected)],cap=1))
        self.assertEqual(choose(a,selected,[(a,selected)],cap=1),a)
        self.assertIsNone(choose(a,selected,[(a,(1,43,stat.S_IFREG))]))
    def test_fixture_preserves_actual_checks_and_new_destination(self):
        f=(HERE/"DownloadDirectoryEntryChecks.swift").read_text()
        for x in ("after.count == 1","adev == bdev && aino == bino","listedBytes == bytes","D07_STAGE_IDENTITY_REPRESENTATION_MISMATCH","D07_FS_CANONICAL_ALIAS_COALESCED","D07_FS_CANONICAL_DISTINCT_REPRESENTABLE","canonical alias not coalesced","generated destination reservation missing","generated reservation differs from actual stored entry","D07_SOURCE_DOWNLOAD_PERMIT_DIRECTORY_ENTRY_CHECKS_OK"):
            self.assertIn(x,f)
if __name__=="__main__":unittest.main()
