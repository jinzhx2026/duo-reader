"""Exact dormant standalone Markdown archive no-follow mapping; no formal merge."""
import hashlib,json,subprocess as sp,types
from pathlib import Path
RECOVERY='f821136ba2e7f30f6ac5dce52825c84aa1ebcd0a';RTREE='6ac0fccd5f60d60cd884d66ce05c05fdb5557db5'
CHECK='ci/markdown-archive-recovery-draft/check.py';CHECK_SHA='e9d34f16593d6eb4cd077702189057aafa92994cf9d73dde7536f5def21095a7'
OWNER='47f697d2e74491ab7f7b890c8fcac4232de3f7c9';ACT='030dbc8a46ecee086b49b832a31fbf0c9107c9ff'
GUARD='ci/markdown-symlink-no-follow-draft/derive.py';GUARD_SHA='3aff5fea43738d2078159fdb72aa1902b2ca12ac47500640369016174cdbadeb'
INTEGRATE='ci/markdown-symlink-no-follow-draft/integrate.py';INTEGRATE_SHA='0ed64c944f700446176481fc3972c743385b120ae08d851795fb280b5612df8d'
VOLUME='DuoReader/MarkdownVolume.swift';STORE='DuoReader/CollectionStore.swift';PARSER='DuoReader/MarkdownPreview.swift'
PRE='912dc6e9d59b9c3c6905e08c9872adb29648d27ed20e5fbec0aec3c5fb649e23'
ARCHIVE_PRE='d01d746258d32dab56a0179ff67d3c8cd718e0ba4fe97a3a4eabea959872f7c6'
ARCHIVE_POST='6837537b89cd5d8e3359ffb3ae68bc6a1a851f99358cb3892d4065c20cfe1c10'
RECOVERY_STORE='ec02d3f23a3a4314a08a4af5296517461f83dfdc8fb8cbc084f3cddd174cdc13'
POST='48d681cae3e88c6ab533fb0d91ca7d27b312412b575143e89e9a3d217854e917'
MAP_PRE='128a292ba9b41a72af35735a8666915c6b0462af63398cb781a53697c641ebff'
MAP_POST='1635dd691027c2f34f9e76d24facf172b9798f3b0c42ee73fb955d2b3e7558b7'
PARSER_SHA='e6a23928eae7da1772e00381217f61f98760534fe173d3d3c5e3aeed4ac6fd20'
HELPER_SHA='6e11cdc0d97144211f7977761feab327e86fe558c114b8e8ba930c9f673b24f3'
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(rows):return sha(json.dumps({p:sha(raw) for p,raw in rows.items()},sort_keys=True,separators=(',',':')).encode())
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,path,h):
    b=git(repo,'show',ref+':'+path);need(sha(b)==h,'exact committed source '+path);return b
def once(b,a,z):
    need(b.count(a)==1,'unique exact source anchor');return b.replace(a,z,1)
def archive_body(v):
    start=v.index(b'enum MarkdownArchive {')
    stop=v.index(b'\nstruct MarkdownVolume:',start)
    return v[start:stop]
def extract(v):
    imports=b'import Foundation\nimport CryptoKit\n'
    if b'import Darwin\n' in v[:v.index(b'enum MarkdownArchive {')]:
        imports+=b'import Darwin\n'
    return imports+b'\n'+archive_body(v)
def standalone(repo):
    repo=Path(repo).resolve()
    need(git(repo,'rev-parse',RECOVERY+'^{tree}').decode().strip()==RTREE,'exact standalone recovery freeze')
    raw=exact(repo,RECOVERY,CHECK,CHECK_SHA)
    need(raw==(repo/CHECK).read_bytes(),'exact tracked recovery source')
    m=types.ModuleType('standalone_recovery');m.__file__=str(repo/CHECK)
    exec(compile(raw,m.__file__,'exec'),m.__dict__)
    rows,store,patch,extracts=m.derive(repo)
    need(sha(patch)=='b364943365927e75e97dab9b85121d6524e92e2a524d13bb0cc9959805543c75' and patch==git(repo,'show',RECOVERY+':ci/markdown-archive-recovery-draft/recovery.patch'),'exact standalone recovery patch')
    current={p:b.encode() for p,b in rows.items()};current[STORE]=store.encode()
    need(len(current)==7 and sha(current[VOLUME])==PRE and sha(current[STORE])==RECOVERY_STORE and sha(current[PARSER])==PARSER_SHA,'exact standalone source bytes')
    need(extracts['MarkdownArchive.swift']==extract(current[VOLUME]) and sha(extracts['MarkdownArchive.swift'])==ARCHIVE_PRE and sha(extracts['MarkdownRecoveryAdmission.swift'])==HELPER_SHA,'exact original host extracts')
    return current,extracts
def map_volume(old,guard,integration):
    need(sha(old)==PRE,'exact standalone volume preimage')
    need(sha(guard)==GUARD_SHA and sha(integration)==INTEGRATE_SHA,'exact tested owner source')
    need(b"ARCHIVE_POST='6837537b89cd5d8e3359ffb3ae68bc6a1a851f99358cb3892d4065c20cfe1c10'" in integration,'exact actual tested archive postimage constant')
    m=types.ModuleType('owner_nofollow');exec(compile(guard,'owner_nofollow.py','exec'),m.__dict__)
    before=extract(old)
    new=m.archive(before);need(sha(before)==ARCHIVE_PRE and sha(new)==ARCHIVE_POST,'exact tested archive reader')
    header=b'import Foundation\nimport CryptoKit\nimport Darwin\n\n';need(new.startswith(header),'exact tested archive imports')
    out=once(once(old,b'import CryptoKit\n',b'import CryptoKit\nimport Darwin\n'),archive_body(old),new[len(header):])
    need(extract(out)==new,'product proposal extraction byte-identical to tested Apple helper')
    undo=once(once(out,new[len(header):],archive_body(old)),b'import CryptoKit\nimport Darwin\n',b'import CryptoKit\n')
    need(undo==old and sha(out)==POST,'exact inverse standalone volume and postimage')
    return out
def transform(rows,extracts,guard,integration):
    need(mapsha(rows)==MAP_PRE,'exact standalone predecessor map')
    old=rows[VOLUME];before=extract(old)
    out=map_volume(old,guard,integration)
    result={**rows,VOLUME:out}
    need(set(result)==set(rows) and {p for p in rows if rows[p]!=result[p]}=={VOLUME},'only standalone volume changed')
    need(sha(rows[STORE])==sha(result[STORE])==RECOVERY_STORE and sha(result[PARSER])==PARSER_SHA,'archived-winner and parser unchanged')
    need(extracts['MarkdownArchive.swift']==before and mapsha(result)==MAP_POST,'exact original fixture source and new standalone map')
    return result
def derive(repo):
    for p,h in ((GUARD,GUARD_SHA),(INTEGRATE,INTEGRATE_SHA)):
        need(exact(repo,OWNER,p,h)==exact(repo,ACT,p,h),'exact tested owner package preserved')
    git(repo,'merge-base','--is-ancestor',OWNER,ACT)
    rows,extracts=standalone(repo)
    return rows,transform(rows,extracts,exact(repo,ACT,GUARD,GUARD_SHA),exact(repo,ACT,INTEGRATE,INTEGRATE_SHA))

DEPS={
'ci/archive-transaction-draft/archive-transaction.patch':'2f630c85f9e405e68a0e163ebaf9c2a61d68271df10541f9c3b1126153e01815',
'ci/archive-transaction-followup-draft/archive-recovery-followup.patch':'b1dad5f98549829092706007fe98397160f2e87d22035313bff5c318e2411b4d',
'ci/d04-first-import-collision-draft/first-import-collision.patch':'c07dd9c71f9b7e869c478128ef96030bc96b6cae23c9b8be98629461e98a8d67',
'ci/d07-hidden-provider-publication-draft/verify.py':'50dc7b14a5372b7c764ca51fbc28f2e4838e8642064487a1d239a780e063c462'}
def dependency_blockers(rows):
    need({p:sha(b) for p,b in rows.items()}==DEPS,'exact reviewed dependency source')
    a,b,c,d=[rows[p] for p in DEPS]
    need(b'case id + ".txt", id + ".docx": return 8 << 20' in a and
         b'case id + ".epub", id + ".pdf": return 128 << 20' in a and
         b'default: throw Failure.invalidIdentity' in a,'existing four-format canonical gate')
    need(b'["txt", "epub", "pdf", "docx"].contains(ext)' in b and
         b'book.file == id + "." + ext' in b,'existing same-format duplicate requirement')
    need(b'catalogGeneration' in b and b'plan.commit(current: index, generation: catalogGeneration' in b,'existing async generation/catalog commit')
    need(b'ArchiveFileCheck.verifyIncoming(url, id: id, file: name)' in c and b'ArchiveFileCheck.refillMissing' in c and
         b'ArchiveRecoveryPlan.validHistory(index)' in c,'existing no-overwrite verified first import')
    need(b'pending.append((staged, source, key))' in d and b'cleanupStage = false' in d and
         b'IncomingAdmissionKey(staged)' in d,'existing hidden provider source handoff')
    return ('MD extension not admitted by ArchiveFileCheck',
            'cross-extension winner conflicts with same-format duplicate policy',
            'standalone recovery must not replace async generation/catalog transaction',
            'verified first-import/no-overwrite must remain',
            'hidden provider BookSource handoff must remain')
def audit_dependencies(repo):
    return dependency_blockers({p:exact(repo,ACT,p,h) for p,h in DEPS.items()})
