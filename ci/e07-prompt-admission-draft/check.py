"""Exact E07 source-only prompt eligibility and empty insight guard; no native."""
import argparse,hashlib,importlib.util,json,os,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
DIR='ci/e07-prompt-admission-draft';OLD='ci/e07-citation-character-boundary-draft/check.py'
MANIFEST_SHA='533bd75b7b900f29b62927a7018ac6dea0dc7c48987ca2dad4526f474fc094dd'
OLD_SHA='95f036f774b6627fa52fca4e7437eb23c44b62506b13a44fcf2f5f06996e086e'
PRODUCT='DuoReader/LocalInsightRequest.swift';CARD='DuoReader/AtlasCard.swift'
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(root,*args):return sp.check_output(['git','--no-replace-objects','-C',str(root),*args],timeout=120,umask=0o022)
def exact(root,ref,p,h):
    q=root/p;row=git(root,'ls-tree','-z',ref,'--',p)
    need(re.fullmatch(rb'100644 blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\0',row) is not None and q.resolve()==q and q.is_file() and stat.S_ISREG(q.lstat().st_mode) and q.stat().st_nlink==1,'unsafe exact source '+p)
    raw=q.read_bytes();need(sha(raw)==sha(git(root,'show',ref+':'+p))==h,'exact source drift '+p);return raw
def load(root,ref):
    root=Path(root).resolve();need(re.fullmatch('[0-9a-f]{40}',ref) is not None and git(root,'rev-parse',ref).decode().strip()==ref,'exact ref')
    m=json.loads(exact(root,ref,DIR+'/manifest.json',MANIFEST_SHA));need(m['version']=='E07-PROMPT-ADMISSION-1','exact source case')
    freeze=m['sourceFreeze'];need(git(root,'rev-parse',freeze+'^{tree}').decode().strip()==m['sourceTree'],'exact freeze tree');git(root,'merge-base','--is-ancestor',freeze,ref)
    exact(root,ref,OLD,OLD_SHA);need(sha(git(root,'show',freeze+':'+OLD))==OLD_SHA,'exact frozen prior checker')
    spec=importlib.util.spec_from_file_location('e07_frozen_character_boundary',root/OLD);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    old,initial,before,_=prior.load(root,ref)
    need(len(initial)==len(before)==36 and old['newMap']==m['oldMap'] and {n:sha(b) for n,b in before.items()}==m['oldMap'] and mapsha(m['oldMap'])==m['oldMapSHA'],'exact prior character-boundary candidate')
    paths={PRODUCT,CARD};need(set(m['pre'])==set(m['post'])==paths and all(sha(before[n])==m['pre'][n] for n in paths),'exact two preimages')
    raw=exact(root,ref,DIR+'/prompt-admission.patch',m['patchSHA'])
    final=dict(before)
    with tempfile.TemporaryDirectory(prefix='e07-prompt-admission-') as td:
        tree=Path(td)/'tree';tree.mkdir()
        for n in paths:
            p=tree/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(before[n]);p.chmod(0o644)
        patch=Path(td)/'patch';patch.write_bytes(raw)
        rows=git(tree,'apply','--numstat','-z',str(patch)).split(b'\0')
        need({x.split(b'\t',2)[2].decode() for x in rows if x}==paths,'exact two source paths')
        git(tree,'apply','--check','--whitespace=error',str(patch));git(tree,'apply','--whitespace=error',str(patch))
        for n in paths:
            p=tree/n;need(p.stat().st_mode&0o777==0o644 and sha(p.read_bytes())==m['post'][n],'exact product postimage');final[n]=p.read_bytes()
        need({str(p.relative_to(tree)) for p in tree.rglob('*') if p.is_file() or p.is_symlink()}==paths,'exact source scope')
        git(tree,'apply','--reverse','--check',str(patch));git(tree,'apply','--reverse',str(patch))
        need(all((tree/n).read_bytes()==before[n] for n in paths),'exact reversible two-path delta')
    b=before[PRODUCT].decode();a=final[PRODUCT].decode()
    for marker in ('    static func containsExact','struct LocalInsightRequestState'):
        need(b.count(marker)==a.count(marker)==1,'exact unchanged helper/state anchors')
    need(b.split('    static func containsExact')[1].split('    // A citation')[0]==a.split('    static func containsExact')[1].split('    // A citation')[0] and b.split('struct LocalInsightRequestState')[1]==a.split('struct LocalInsightRequestState')[1],'exact prior citation and consent/request state unchanged')
    expected=b.replace('!first.quote.isEmpty && !second.quote.isEmpty','Self.hasCitationRoom(firstPrompt) && Self.hasCitationRoom(secondPrompt)\n    }\n    // Never start a model request if either actual supplied prefix cannot\n    // contain even the minimum non-padding citation accepted by formatted().\n    private static func hasCitationRoom(_ prompt: String) -> Bool {\n        prompt.trimmingCharacters(in: .whitespacesAndNewlines).count >= 3').replace('(1...160).contains(insight.count) else { return nil }','(1...160).contains(insight.count),\n              !insight.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return nil }')
    need(a==expected,'only actual prompt admission and nonblank generated insight guards')
    expected=before[CARD].decode().replace('                    } else {\n                        Text("只在本机比较上面两段原文，不读私人笔记。生成内容可能有误，请对照出处。")','                    } else if !pair.eligible {\n                        Text("两段原文不足以核对引文，请继续查阅原文。")\n                            .accessibilityIdentifier("atlas-local-insufficient")\n                    } else {\n                        Text("只在本机比较上面两段原文，不读私人笔记。生成内容可能有误，请对照出处。")')
    need(final[CARD].decode()==expected,'only original-only UI fallback branch')
    need({n:sha(v) for n,v in final.items()}==m['newMap']=={**m['oldMap'],**m['post']} and mapsha(m['newMap'])==m['newMapSHA'],'exact same36 map')
    fixture=exact(root,ref,DIR+'/PromptAdmissionTests.swift',m['fixtureSHA'])
    return m,initial,final,fixture
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--ref',required=True);a=p.parse_args();m,_,_,f=load(a.repo,a.ref)
    print('E07_PROMPT_ADMISSION_SOURCE_ONLY_OK',m['newMapSHA'],sha(f))
