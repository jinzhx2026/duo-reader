"""Dormant read-only real-device observation adapter; writes runner ACK only."""
import hashlib,importlib.util,os,subprocess as sp,time
from pathlib import Path
from bridge import Bridge,ORDER,need,number
HELPER='ci/b08-native-runner-draft/observation.py'
HELPER_SHA='bd771d49014bfe19475aa4f5b6d087fc027da3d91efa3929e7a90b3c8c60b070'
class Host:
    """Caller supplies already verified exact newly-created booted iPhone17 data root."""
    def __init__(self,repo,owned_udid,device_root,since):
        src=Path(repo).resolve()/HELPER
        raw=src.read_bytes();need(hashlib.sha256(raw).hexdigest()==HELPER_SHA,'exact read-only helper drift')
        spec=importlib.util.spec_from_file_location('b10_safe_read',src);self.safe=importlib.util.module_from_spec(spec);exec(compile(raw,str(src),'exec'),self.safe.__dict__)
        self.uid=self.safe.uid(owned_udid);self.root=Path(device_root)
        need(self.root.is_absolute() and self.root.resolve(strict=True)==self.root and self.root.is_dir() and self.root.name=='data' and self.safe.uid(self.root.parent.name)==self.uid,'owned fresh data root required')
        self.bridge=Bridge(since);self.folder=None;self.ids=None;self.snapshots=[]
    def container(self,bundle):
        path=Path(sp.check_output(['xcrun','simctl','get_app_container',self.uid,bundle,'data'],text=True,timeout=8).strip())
        need(path.is_absolute() and path.resolve(strict=True)==path and path.is_dir() and path.parent==self.root/'Containers/Data/Application','exact app/runner data container')
        return path,self.safe.uid(path.name)
    def accept(self,request):
        i=len(self.snapshots);need(i<len(ORDER),'unexpected extra request');arm,stage=ORDER[i]
        before=time.time();app,appcid=self.container('com.jin.duoreader');runner,runnercid=self.container('com.jin.duoreader.uitests.xctrunner')
        ids=(appcid,runnercid);need(appcid!=runnercid and self.ids in (None,ids),'changed app/runner identity')
        request=Path(request);folder=request.parent
        need(folder.is_absolute() and folder.resolve(strict=True)==folder and folder.is_dir() and folder.parent==runner/'Documents' and folder.name.startswith('b10-cover-') and self.safe.uid(folder.name.removeprefix('b10-cover-')) and self.folder in (None,folder),'exact unique runner folder')
        need(request.name==arm+'.'+stage,'unexpected request filename')
        ack=request.with_name(request.name+'.ack');tmp=ack.with_name(ack.name+'.tmp');need(self.safe.absent(ack) and self.safe.absent(tmp),'preexisting ACK')
        payload=self.safe.regular(request,64);epoch=number(float(payload));ledger=self.safe.regular(app/'tmp/shelf-events.tsv',2<<20);plist=self.safe.regular(app/'Library/Preferences/com.jin.duoreader.plist',2<<20);after=time.time()
        self.bridge.accept(arm,stage,epoch,before,after,ledger,plist)
        # The exact request is echoed only after the independent real-state check.
        with tmp.open('xb') as f:f.write(payload)
        ack_start=time.time();need(after<=ack_start<epoch+55,'ACK deadline')
        try:os.link(tmp,ack)
        finally:tmp.unlink()
        ack_end=time.time();need(ack_start<=ack_end<epoch+55,'ACK completion deadline')
        self.ids=ids;self.folder=folder
        self.snapshots.append({'arm':arm,'stage':stage,'udid':self.uid,'appContainer':appcid,'runnerContainer':runnercid,'requestEpoch':epoch,'readStart':before,'readEnd':after,'ackStart':ack_start,'ackEnd':ack_end,'request':payload,'ledger':ledger,'plist':plist})
    def finish(self,log):
        result=self.bridge.finish(log)
        for index in (0,3):
            arm=ORDER[index][0];rows=[x.split() for x in log.splitlines() if x.startswith('B10_TAP_CLOSE '+arm+' ')]
            need(len(rows)==1 and len(rows[0])==3 and number(float(rows[0][2]))>=self.snapshots[index]['ackStart'],'actual tap before host ACK')
        return result
