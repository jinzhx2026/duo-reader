import subprocess as sp,hashlib,re
P='DuoReader/CollectionStore.swift'
A='58ea9b8f2f5b8d9340d68fe45a81f6f86f12c0e6'
TREE='0ffba2b03510722d0b2aa783673969c9aca0f920'
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def blob(repo,p):return git(repo,'show',A+':'+p).decode()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def once(t,a,b):
    need(t.count(a)==1,'unique exact source anchor');return t.replace(a,b,1)
def patch(t,r):
    prefix='--- a/'+P+'\n+++ b/'+P+'\n';need(r.count(prefix)==1,'single CollectionStore patch')
    a=r.split(prefix)[1]
    a=re.split(r'\n(?:diff --git |--- a/)',a)[0]
    hs=re.split(r'^@@ [^\n]+\n',a,flags=re.M)[1:];need(hs,'exact hunks')
    for h in hs:
        x=''.join(l[1:] for l in h.splitlines(True) if l[:1] in (' ','-'))
        y=''.join(l[1:] for l in h.splitlines(True) if l[:1] in (' ','+'))
        t=once(t,x,y)
    return t
STEPS=[
('ci/archive-transaction-draft/archive-transaction.patch','8177de7816bb885d7c3c836f1af654ab8c2ef264e2d3158f6ab11a1ea4def69c'),
('ci/archive-transaction-followup-draft/archive-recovery-followup.patch','da289e27d296b49c819cf2e617f30593a5001e723c9e00aa56db036751548ad4'),
('ci/store-download-draft/download-lifecycle.patch','4178727b8231cda6ecb5b6ef6b8afe245fb670fec279357b01e385311641b87c'),
('ci/d07-url-followup/admission-key.patch','ff6d78f72136a7354d05577388690abdf5b504c0bc4397a3d32b774aeeb4f4c3'),
('ci/d07-directory-entry-followup/directory-entry.patch','ba17de731aa3e4dd593497e9d0106c501fd7ced0d38da5d7240ed929b15fb839'),
('ci/d04-removal-focus-draft/d04-removal-focus-after-third.patch','cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41'),
('ci/d10-history-boundary-draft/history-boundary.patch','d8fa78418d6ef9b7175dc5a8e7ee22f609fbfd42e0a76ee50d331a5265ab43a6'),
('ci/d04-purge-leaf-draft/purge-leaf.patch','9caf56af6ea4dac07f654e0e74419ce34a11d8630ca36562ba8ef17fd71ebaba'),
('ci/d04-first-import-collision-draft/first-import-collision.patch','308644dfd2a51f4f663d4a21eb8b7ed108bb885f3a046dca4ffce58e67db85da')]
def base(repo):
    need(git(repo,'rev-parse',A+'^{tree}').decode().strip()==TREE,'exact audit tree')
    t=blob(repo,P)
    for p,want in STEPS:
        t=patch(t,blob(repo,p));need(sha(t)==want,'exact ordered postimage '+p)
    return t
OLD1='''        let target = incoming.appendingPathComponent(name)
        // The normal Incoming scan skips hidden items. A completed remote
        // transfer must not become visible to it before synchronous admission.
        let staged = incoming.appendingPathComponent("." + name)
        Task {
            defer {
                try? FileManager.default.removeItem(at: staged)
                busy = false
                drain()
            }
'''
NEW1='''        // Keep the provider-owned stage hidden through the actual catalog
        // publication. A failed save must not become an ordinary local import.
        let staged = incoming.appendingPathComponent("." + name)
        Task {
            var cleanupStage = false
            defer {
                // Only a successful fetch created this stage. After queue
                // ownership transfers, the existing drain owns its lifecycle.
                if cleanupStage { try? FileManager.default.removeItem(at: staged) }
                busy = false
                drain()
            }
'''
OLD2='''                // A locked archive cannot drain the queue. Never publish a
                // provider file that a later launch could scan without provenance.
                guard !locked else { message = "书目暂时不可写"; return }
                // No suspension between eligibility, visibility and queue
                // ownership. Subsequent local archive transaction is unchanged.
                if let notice = eligibility().notice { message = notice; return }
                // Reserve the exact generated destination while still hidden.
                // No actor suspension between this guard, move and ownership.
                guard let key = IncomingAdmissionKey.generatedDownload(target), !active.contains(key) else {
                    message = "无法确认待入馆文件，请重新选择。"
                    return
                }
                try FileManager.default.moveItem(at: staged, to: target)
                enqueue(target, source: source, admittedKey: key)
'''
NEW2='''                // Reaching here proves the non-overwriting fetch move returned.
                cleanupStage = true
                guard !locked else { message = "书目暂时不可写"; return }
                if let notice = eligibility().notice { message = notice; return }
                // Resolve the actual existing hidden entry, not a prospective
                // visible name. No suspension between permit, key and ownership.
                guard let key = IncomingAdmissionKey(staged), active.insert(key).inserted else {
                    // An uncertain or already-owned entry stays hidden.
                    cleanupStage = false
                    message = "无法确认待入馆文件，请重新选择。"
                    return
                }
                pending.append((staged, source, key))
                cleanupStage = false
                // The defer releases busy and starts the unchanged drain.
'''
def transform(t):
    need(sha(t)=='308644dfd2a51f4f663d4a21eb8b7ed108bb885f3a046dca4ffce58e67db85da','exact D04 healthy-orphan prerequisite')
    out=once(once(t,OLD1,NEW1),OLD2,NEW2)
    need(once(once(out,NEW2,OLD2),NEW1,OLD1)==t,'exact reverse')
    i=t.index('    func download(_ source:')
    j=t.index('    nonisolated private static func fetch',i)
    k=out.index('    nonisolated private static func fetch',i)
    need(out[:i]==t[:i] and out[k:]==t[j:],'download-only source scope')
    return out
