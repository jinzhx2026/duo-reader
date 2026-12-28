"""Exact ordered D10+D04 first-import collision source candidate, no repository writes."""
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import runpy
import subprocess as sp
import sys
HERE=Path(__file__).resolve().parent
REVIEW="0550708b9a8344acf97f0f21fa5b4c482861bf61"
PATH="DuoReader/CollectionStore.swift"
HELPER="DuoReader/ArchiveFileCheck.swift"
OLD="9caf56af6ea4dac07f654e0e74419ce34a11d8630ca36562ba8ef17fd71ebaba"
OLD_MAP="31f212e783d6b8a2d2b5ec6ef899ac5c33c159b393d35b18f60757e1cae11787"
D04="ci/d04-purge-leaf-draft/test_source.py"
D04_SHA="3f35ef8aa217048407e28ee1c2625ffe7877a3d232117bbf83eb1875c28ff6ed"
D10="ci/d10-history-boundary-draft/check.py"
D10_SHA="00376dc6d82a17d099f10e5c367cffb9d34a3ef180ab55d8cbc82803e0833f50"
OLD_HELPER="da16708792f6deaa9a0f917ca13d86b0f911ea8850e9bb34274e5c304f75fbbd"
OLD_BODY='''                let dest = root.appendingPathComponent(name)
                try await Task.detached {
                    if !FileManager.default.fileExists(atPath: dest.path) {
                        try FileManager.default.copyItem(at: url, to: dest)
                    }
                    if url.pathExtension == "pdf" {
                        _ = try VolumePDF.read(dest, id: id)
                    } else if dest.pathExtension == "docx" {
                        let bytes = try Data(contentsOf: dest, options: .mappedIfSafe)
                        guard SHA256.hash(data: bytes).map({ String(format: "%02x", $0) }).joined() == id
                        else { throw CocoaError(.fileReadCorruptFile) }
                    }
                    _ = Self.prepareJacket(volume, from: dest)
                }.value
                if change({ $0.volumes.insert(volume, at: 0) }) {
                    try? FileManager.default.removeItem(at: url)
                    arrival = id
                    message = "已入馆 · " + title
                }
'''
NEW_BODY='''                let dest = root.appendingPathComponent(name)
                let generation = catalogGeneration
                let proofs: (ArchiveFileCheck.Proof, ArchiveFileCheck.Proof)
                do {
                    proofs = try await Task.detached(priority: .utility) { [root, id, name, url, volume, dest] in
                        let incoming = try ArchiveFileCheck.verifyIncoming(url, id: id, file: name)
                        let original: ArchiveFileCheck.Proof
                        do {
                            original = try ArchiveFileCheck.verify(root: root, id: id, file: name)
                        } catch ArchiveFileCheck.Failure.missing {
                            // A genuinely absent destination uses the same verified,
                            // non-overwriting publication as a missing archive original.
                            try ArchiveFileCheck.refillMissing(root: root, id: id, file: name, incoming: url)
                            original = try ArchiveFileCheck.verify(root: root, id: id, file: name)
                        }
                        if url.pathExtension == "pdf" {
                            _ = try VolumePDF.read(dest, id: id)
                        } else if dest.pathExtension == "docx" {
                            let bytes = try Data(contentsOf: dest, options: .mappedIfSafe)
                            guard SHA256.hash(data: bytes).map({ String(format: "%02x", $0) }).joined() == id
                            else { throw CocoaError(.fileReadCorruptFile) }
                        }
                        _ = Self.prepareJacket(volume, from: dest)
                        return (original, incoming)
                    }.value
                    try Task.checkCancellation()
                } catch {
                    message = "待入馆原件无法核对，保留本机文件及待导入副本。"
                    return
                }
                let (original, staged) = proofs
                guard catalogGeneration == generation,
                      ArchiveRecoveryPlan.validHistory(index),
                      !index.volumes.contains(where: { $0.id == id }),
                      !index.bin.contains(where: { $0.id == id }),
                      ArchiveFileCheck.stillMatches(root: root, proof: original),
                      ArchiveFileCheck.stillMatchesIncoming(url, proof: staged) else {
                    message = "书目或待入馆原件发生变化，保留待导入副本。"
                    return
                }
                if change({ $0.volumes.insert(volume, at: 0) }) {
                    arrival = id
                    guard ArchiveFileCheck.stillMatchesIncoming(url, proof: staged) else {
                        message = "已入馆 · " + title + "，待导入副本已变化，予以保留。"
                        return
                    }
                    do {
                        try FileManager.default.removeItem(at: url)
                        message = "已入馆 · " + title
                    } catch {
                        message = "已入馆 · " + title + "，待导入副本暂未移除。"
                    }
                }
'''
OLD_COMMENT='''    // Only for an exact duplicate import with a genuinely absent archived
    // original. Copy to a private stage, hash that stage, link without overwrite,
'''
NEW_COMMENT='''    // For an exact incoming copy with a genuinely absent destination, either
    // archived or first import. Copy to private stage, hash, link without overwrite,
'''
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*args):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=120,stderr=sp.DEVNULL)
def once(raw,a,b):
    need(raw.count(a)==1,"exact source anchor");return raw.replace(a,b,1)
def exact(repo,p,h):
    raw=(repo/p).read_bytes();need(sha(raw)==h and raw==git(repo,"show",REVIEW+":"+p)==git(repo,"show","HEAD:"+p),"exact reviewed predecessor")
    return raw
def reconstruct(repo):
    repo=Path(repo).resolve();ref=git(repo,"rev-parse","HEAD").decode().strip()
    exact(repo,D04,D04_SHA);exact(repo,D10,D10_SHA)
    oldargv=sys.argv[:]
    try:
        sys.argv=[str(repo/D04),str(repo)];d04=runpy.run_path(sys.argv[0],run_name="first_import_exact_d04")
        _,_,_,combined,_,hashes=d04["reconstruct"]()
    finally:sys.argv=oldargv
    need(sha(combined)==OLD and hashes["d10Combined36Map"]==OLD_MAP,"exact ordered D04/D10 candidate")
    spec=importlib.util.spec_from_file_location("first_import_d10",repo/D10);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    rows,_,_=m.source(repo,ref);rows[PATH]=combined
    need(len(rows)==36 and mapsha({n:sha(v) for n,v in rows.items()})==OLD_MAP and sha(rows[HELPER])==OLD_HELPER,"exact all previous postimages")
    return rows
def candidate(rows):
    out=dict(rows)
    out[PATH]=once(rows[PATH],OLD_BODY.encode(),NEW_BODY.encode())
    out[HELPER]=once(rows[HELPER],OLD_COMMENT.encode(),NEW_COMMENT.encode())
    need(once(out[PATH],NEW_BODY.encode(),OLD_BODY.encode())==rows[PATH] and once(out[HELPER],NEW_COMMENT.encode(),OLD_COMMENT.encode())==rows[HELPER],"exact reverse")
    need({n for n in rows if rows[n]!=out[n]}=={PATH,HELPER},"exact narrow paths")
    return out
def patch(rows,out):
    return "".join("diff --git a/"+n+" b/"+n+"\n"+"".join(difflib.unified_diff(rows[n].decode().splitlines(True),out[n].decode().splitlines(True),"a/"+n,"b/"+n,n=3)) for n in sorted((PATH,HELPER))).encode()
