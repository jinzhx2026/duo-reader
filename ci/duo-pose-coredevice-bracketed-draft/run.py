"""Distinct native hinge + attributed CoreDevice display observation, not port mapping."""
import argparse,hashlib,os,subprocess as sp,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD='ci/duo-pose-open-stage-v7-draft/run.py';OLD_SHA='99a344e45429d1fa259f6b5a9ebc96b0a0ebd2ba3bf9c5d28e096f0f0a133ad6'
V7_SHA='d4915bd7d8c618edd8842965646c8709917af013863f7a167e16bdc55594981f'
OLD_FREEZE='9116a3d7e87f7b3091f9f38dbcc520900e69de1b';OLD_TREE='a11ff29abb4fb9aba2e0a24b85bdf7aeba96b2d9'
OLD_ACT='af550d65319a8bf982e41e8f8b558531ec9a44d0';OLD_ACT_TREE='530610a4405c0cb71aa986d7b1675bbd90bb2534'
CORE='ci/duo-coredevice-display-active-field-v4-draft/diagnostic.py';CORE_SHA='852013ae5119197e57a7f538575d91fcb8626ec983ba52fad9d878603ba0f09c'
CORE_FREEZE='1f4436fab17424394fa4425f066b6cb14ce44a77';CORE_TREE='170a7165f187bc458198ec3bb3cffe74758fc5cd'
CORE_ACT='ae961225d3460f21fc542bacc1faf40c810c6ac1';CORE_ACT_TREE='82533157c1b4dfc7f75fa99e8e9091ad950386f2'
BRACKET_SHA='4348c365d78bf35a37897279ce746b65086b4f16d1a6ae6aa5b53f19ecdcce48'
OLD_KIND='duo-native-pose-mapping-open-stage-v7';KIND='duo-native-hinge-coredevice-bracketed-v1'
OLD_NAME='DuoNativePoseMapping';NAME='DuoNativePoseBracketedDisplay'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V7 native transform anchor');return s.replace(a,b,1)
def module(raw,path,name):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
def exact(repo,ref,n,h,freeze):
 p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show',ref+':'+n)==git(repo,'show',freeze+':'+n),'exact dependency '+n);return raw
def previous(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for c,t in ((OLD_FREEZE,OLD_TREE),(OLD_ACT,OLD_ACT_TREE),(CORE_FREEZE,CORE_TREE),(CORE_ACT,CORE_ACT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact observed V7/V4 source/actual tree');git(repo,'merge-base','--is-ancestor',c,ref)
 for n,c in ((OLD,OLD_FREEZE),(CORE,CORE_FREEZE)):
  folder=n.rsplit('/',1)[0];need(git(repo,'ls-tree','-r',ref,'--',folder)==git(repo,'ls-tree','-r',c,'--',folder),'exact immutable dependency package')
 old=module(exact(repo,ref,OLD,OLD_SHA,OLD_FREEZE),repo/OLD,'exact_v7_pose')
 core=module(exact(repo,ref,CORE,CORE_SHA,CORE_FREEZE),repo/CORE,'exact_v4_coredevice')
 _,text=old.previous(repo);v7=old.derive(text);need(sha(v7.encode())==V7_SHA,'exact reviewed derived V7 native')
 h=HERE/'bracket.py';raw=h.read_bytes();need(h.resolve()==h and h.is_file() and h.stat().st_nlink==1 and sha(raw)==BRACKET_SHA,'exact bracket helper')
 bracket=module(raw,h,'exact_bracket_observation');core_native=bracket.register(core.load(repo,ref),repo,ref)
 return old,v7,bracket,core_native
def derive(text):
 need(sha(text.encode())==V7_SHA,'exact immutable derived V7 native')
 s=once(text,"'kind':'"+OLD_KIND+"'","'kind':'"+KIND+"'")
 s=once(s,"NAME='"+OLD_NAME+"'","NAME='"+NAME+"'")
 s=once(s,"'nativeHingeVerified':False,'mappingObserved':False","'nativeHingeVerified':False,'nativeHingeAndBracketedDisplayObservations':False,'mappingObserved':False")
 a="            (out/'toolchain.txt').write_text('\\n'.join(lines)+'\\n');need(lines==SDK,'exact SDK/build required')"
 s=once(s,a,a+"""
            for leaf in ('details','displays'):
                help_raw=cmd('coredevice-'+leaf+'-help',core.DEV+[leaf,'--help'],20)
                core.help_ok(help_raw,leaf)""")
 a="            emit({'exactInvocation':command});since=time.time();test=sp.Popen(command,stdout=log,stderr=log);deadline=time.monotonic()+300"
 b=a+"\n            report.update(testSince=since,caseDeadlineMonotonic=deadline)"
 s=once(s,a,b)
 a="""                r=parse(regular(start,8192),v2);times=request(r,phase,last);q0=time.time();need(times[-1]<=q0,'query before settled pose')
                need(test.poll() is None,'native test exited before pose query')
                raw=pose_query(v2,strict_inventory_run,emit,'pose-'+phase,SIM+['io',fresh,'enumerate'],r['requestEpoch'],q0,deadline);q1=time.time();m=maps(raw,phase,rec)
                acktime=time.time();need(q0<=q1<=acktime,'query clock order')"""
 b="""                raw_start=regular(start,8192);r=parse(raw_start,v2);times=request(r,phase,last);q0=time.time();m0=time.monotonic();need(times[-1]<=q0,'query before settled pose')
                need(test.poll() is None,'native test exited before bracket query')
                session=directory.name
                start_record=bracket.start_record(phase,fresh,session,r,raw_start,q0,m0,deadline)
                emit({'coredeviceBracketStart':start_record})
                observation,q1,m1=bracket.collect(core,start_record,out,test,emit,out/'run.log')
                acktime=time.time();ackmono=time.monotonic();need(q0<=q1<=acktime and m0<=m1<=ackmono<=deadline,'query clock order')"""
 s=once(s,a,b)
 a="                need(not os.path.lexists(ack),'stale ACK');ack_fresh(test,r['requestEpoch'],acktime,deadline);os.rename(temp,ack);ack_fresh(test,r['requestEpoch'],acktime,deadline)"
 s=once(s,a,a+"\n                published=time.time();publishedmono=time.monotonic();need(acktime<=published<=r['requestEpoch']+55 and ackmono<=publishedmono<=deadline,'actual fresh ACK publication clocks')")
 a="""                end=wait_marker(test,directory,phase+'.end.json',since,deadline,out/'run.log');e=parse(regular(end,8192),v2);last=ended(e,phase,acktime)[-1]
                item={'phase':phase,'request':r,'queryStart':q0,'queryEnd':q1,'raw':raw,'ports':m,'ackEpoch':acktime,'end':e}"""
 b="""                end=wait_marker(test,directory,phase+'.end.json',since,deadline,out/'run.log');raw_end=regular(end,8192);e=parse(raw_end,v2);last=ended(e,phase,acktime)[-1]
                item={'phase':phase,'session':session,'request':r,'requestRaw':bracket.blob(raw_start),'queryStart':q0,'queryStartMonotonic':m0,'queryEnd':q1,'queryEndMonotonic':m1,'bracket':observation,'ackEpoch':acktime,'ackMonotonic':ackmono,'ackPublishedEpoch':published,'ackPublishedMonotonic':publishedmono,'end':e,'endRaw':bracket.blob(raw_end)}"""
 s=once(s,a,b)
 a="            need(test.wait(timeout=max(1,min(30,deadline-time.monotonic())))==0,'native XCTest failed')"
 b="""            remaining=deadline-time.monotonic();need(remaining>0,'original native case deadline exhausted')
            need(test.wait(timeout=min(30,remaining))==0,'native XCTest failed')
            report['testExitMonotonic']=time.monotonic();need(report['testExitMonotonic']<=deadline,'actual native case completion exceeded original deadline')"""
 s=once(s,a,b)
 a="""            ids=[row['ports'] for row in report['rows']]
            report.update(nativeHingeVerified=True,mappingObserved=True,closedBothBefore=set(ids[0])=={'LCD','LCD-1'},closedBothAfter=set(ids[2])=={'LCD','LCD-1'},portsConsistent=all(len({m[n] for m in ids if n in m})==1 for n in ('LCD','LCD-1')))"""
 b="""            report.update(nativeHingeVerified=True,nativeHingeAndBracketedDisplayObservations=True)
            # No simulator-port mapping, recorder, product or physical claim."""
 s=once(s,a,b)
 a="            elif creation:report['cleanupConfirmed']=False\n            emit({'diagnostic':report})"
 b="""            elif creation:report['cleanupConfirmed']=False
            if report['cleanupConfirmed'] is not True or report.get('cleanupReport')!=core.STRICT:
                report.update(nativeHingeVerified=False,nativeHingeAndBracketedDisplayObservations=False)
            emit({'diagnostic':report})"""
 return once(s,a,b)
def load(repo):
 old,text,bracket,core=previous(repo);derive(text);original=old.derive;old.derive=lambda prior:derive(original(prior))
 m=old.load(Path(repo).resolve());m.__dict__.update(bracket=bracket,core=core);return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run'));a=p.parse_args();m=load(Path.cwd())
 if a.mode=='check':m.check()
 else:os.umask(0o077);raise SystemExit(m.run())
