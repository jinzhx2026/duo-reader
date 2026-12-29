"""Selected LibraryView composition audit; source-only."""
import json,sys
from pathlib import Path
from verify import R,blob,need,apply
HERE=Path(__file__).resolve().parent
Q=json.loads((HERE/'selected.json').read_bytes())
LIB=R['path']
def pinned(root,n,h):
    p=root/n
    need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1,'regular pinned source '+n)
    b=p.read_bytes();need(blob(b)==h,'exact blob '+n);return b.decode('utf-8')
def hunks(patch,n):
    rows=[];lines=patch.splitlines();i=0
    while i<len(lines):
        if not lines[i].startswith('@@ '):i+=1;continue
        i+=1;a=[];b=[]
        while i<len(lines) and lines[i][:1] in (' ','+','-'):
            l=lines[i];i+=1
            if l[0]!='+':a.append(l[1:])
            if l[0]!='-':b.append(l[1:])
        rows.append(['\n'.join(a),'\n'.join(b)])
    need(len(rows)==n,'exact hunk count')
    return rows
def main(root):
    m=json.loads(pinned(root,Q['manifestPath'],Q['manifest']))
    e=json.loads(pinned(root,Q['e07Path'],Q['e07']))
    need(e['baselinePostHashes'][LIB]==Q['selected'] and all(LIB not in e[k] for k in ('postHashes','repairPosts','compilerDeltaTargets')),'E07 retains exact LibraryView')
    old=pinned(root,LIB,R['pre']);s=old;stages=[]
    ops=m['plans'][LIB]['ops'];need(len(ops)==len(Q['chain'])==5,'exact selected plan')
    for op,c in zip(ops,Q['chain']):
        need(op['recipe']==c['path'] and m['pins'][c['path']]==c['pin'] and blob(s)==c['before'] and op['sha']==c['after'],'exact selected recipe identity')
        d=json.loads(pinned(root,c['path'],c['pin']))
        for key in op['ptr']:d=d[key]
        rows=[[x['before'],x['after']] for x in d];need(len(rows)==c['count'],'exact edit count')
        post=apply(s,rows);need(blob(post)==c['after'] and apply(post,rows,True)==s,'exact stage inverse')
        stages.append(rows);s=post
    r=R['replacements'];t=apply(s,r);need(blob(s)==Q['selected'] and blob(t)==Q['post'] and apply(t,r,True)==s,'exact selected D03 compact forward/inverse')
    a=apply(old,r);b=t
    for rows in stages:a=apply(a,rows)
    for rows in reversed(stages):b=apply(b,rows,True)
    need(a==t and b==apply(old,r),'both complete selected orders and inverse')
    for x in R['checks']:need(s.count(x)>0 and s.count(x)==t.count(x),'unchanged selected '+x)
    for x in R['positive']:need(x in t,'positive selected '+x)
    alternatives=[]
    for n,record in Q['map'].items():
        rows=hunks(pinned(root,n,record['pin']),record['hunks'])
        a=apply(s,rows);b=apply(a,r)
        need(blob(a)==record['pre'] and blob(b)==record['post'] and apply(t,rows)==b and apply(b,rows,True)==t and apply(b,r,True)==a,'exact optional source algebra '+n)
        alternatives.append(rows)
    a,d,c,motion=alternatives
    ac=apply(s,c)
    need(apply(apply(s,a),d)==ac and apply(apply(s,d),a)==ac and apply(ac,a,True)==apply(s,d) and apply(ac,d,True)==apply(s,a),'exact D01 A05 chain algebra')
    cm=apply(ac,motion);both=apply(cm,r)
    need(blob(cm)==Q['allBefore'] and blob(both)==Q['allAfter'],'exact optional all sources')
    need(apply(apply(s,motion),c)==cm and apply(apply(t,motion),c)==both and apply(both,r,True)==cm and apply(both,motion,True)==apply(ac,r) and apply(both,c,True)==apply(apply(s,motion),r),'both orders and exact inverses; no unrelated path')
    print(json.dumps({'sourceOnly':True,'selected':Q['selected'],'post':Q['post'],'optionalCombinedBefore':Q['allBefore'],'optionalCombinedAfter':Q['allAfter'],'sourcePathsChanged':1}))
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
