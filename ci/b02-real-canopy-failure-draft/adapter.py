"""Read actual app/runner only; write exact test runner ACK after screenshot and audit."""
import importlib.util,os,subprocess as sp,time
from pathlib import Path
from evidence import need,marker,audit,gate,final,poster,prefix,sha
from prepare import BAD,BAD_SHA,REST,REST_SHA,BOOK,BOOK_SHA
HELPER="ci/b08-native-runner-draft/observation.py"
HELPER_SHA="bd771d49014bfe19475aa4f5b6d087fc027da3d91efa3929e7a90b3c8c60b070"
class Host:
    """Caller must prove fresh owned booted iPhone17, exact build/fixture and LCD.
    No simulator creation/launch or real app data writes here.
    """
    def __init__(self,repo,udid,device_root,display,since,out):
        repo=Path(repo).resolve();src=repo/HELPER;raw=src.read_bytes();need(sha(raw)==HELPER_SHA,"exact safe read helper")
        spec=importlib.util.spec_from_file_location("b02_observation",src);self.safe=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.safe)
        self.uid=self.safe.uid(udid);self.root=Path(device_root)
        need(self.root.is_absolute() and self.root.resolve(strict=True)==self.root and self.root.name=="data" and self.safe.uid(self.root.parent.name)==self.uid,"exact owned fresh data root")
        need(type(display) is str and display.isdigit() and 0<int(display)<2**31,"verified native LCD ID required")
        self.display=display;self.since=self.safe.num(since);self.out=Path(out)
        need(self.out.is_absolute() and self.out.resolve(strict=True)==self.out and self.out.is_dir() and not any(self.out.iterdir()),"fresh private evidence directory")
        self.rest=self.safe.regular(repo/REST,16<<20);self.book=self.safe.regular(repo/BOOK,16<<20)
        need(sha(self.rest)==REST_SHA and sha(self.book)==BOOK_SHA,"exact poster references")
        self.ids=None
    def container(self,bundle):
        path=Path(sp.check_output(["xcrun","simctl","get_app_container",self.uid,bundle,"data"],text=True,timeout=8).strip())
        need(path.is_absolute() and path.resolve(strict=True)==path and path.is_dir() and path.parent==self.root/"Containers/Data/Application","same owned app/runner data root")
        return path,self.safe.uid(path.name)
    def resource(self):
        app=Path(sp.check_output(["xcrun","simctl","get_app_container",self.uid,"com.jin.duoreader","app"],text=True,timeout=8).strip())
        need(app.is_absolute() and app.resolve(strict=True)==app and app.is_dir() and app.name=="DuoReader.app" and app.parent.parent==self.root/"Containers/Bundle/Application","exact installed app bundle path")
        self.safe.uid(app.parent.name);raw=self.safe.regular(app/"Genesis.mp4",64)
        need(raw==BAD and sha(raw)==BAD_SHA,"installed nonempty malformed Genesis resource is required")
        return self.safe.uid(app.parent.name)
    def accept(self,request,test):
        app,appcid=self.container("com.jin.duoreader");runner,runnercid=self.container("com.jin.duoreader.uitests.xctrunner")
        need(appcid!=runnercid and self.ids is None,"one actual gate only")
        request=Path(request);folder=request.parent
        need(request.is_absolute() and request.resolve(strict=True)==request and folder.parent==runner/"Documents" and folder.name.startswith("b02-canopy-") and request.name=="gate.json","exact actual runner request")
        self.safe.uid(folder.name.removeprefix("b02-canopy-"))
        launch_raw=self.safe.regular(folder/"launch.json",4096);launch=marker(launch_raw,("epoch",))["epoch"]
        request_raw=self.safe.regular(request,4096);row=marker(request_raw,("epoch","width","height"));epoch=row["epoch"]
        need(self.since<=launch<=epoch<=time.time() and row["height"]>row["width"]>0,"actual normal portrait launch")
        bundlecid=self.resource();need(self.safe.absent(folder/"gate.ack.json") and self.safe.absent(folder/"gate.ack.tmp"),"no prior ACK")
        deadline=epoch+55
        while time.time()<deadline-20:
            need(test.poll() is None,"actual XCTest stopped before poster evidence")
            source=app/"tmp/shelf-events.tsv"
            if not self.safe.absent(source):
                before=self.safe.regular(source,2<<20);tags=[r[3] for r in audit(before)]
                if "canopy-decoder-failed" in tags and "canopy-complete" in tags:break
            time.sleep(.15)
        else:raise RuntimeError("actual decoder failure/poster callback not observed before tap")
        a=time.time();gate(before,launch,epoch,a,a)
        picture=self.out/"canopy-rest.png";need(self.safe.absent(picture),"fresh screenshot destination")
        need(deadline>a,"no remaining screenshot window")
        sp.run(["xcrun","simctl","io",self.uid,"screenshot","--display="+self.display,str(picture)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=min(20,deadline-a))
        b=time.time();need(test.poll() is None,"actual XCTest stopped before screenshot ACK")
        png=self.safe.regular(picture,24<<20);after=self.safe.regular(source,2<<20)
        need(prefix(before,after),"same append-only audit before/after original screenshot")
        actual=gate(after,launch,epoch,a,b);visual=poster(png,self.rest,self.book)
        need(self.container("com.jin.duoreader")== (app,appcid) and self.container("com.jin.duoreader.uitests.xctrunner")== (runner,runnercid) and self.resource()==bundlecid,"actual app/runner/bundle identity changed")
        receipt={"requestEpoch":epoch,"captureEnd":b,"snapshotSHA256":sha(png),"auditSHA256":sha(after)}
        for name,data in (("launch.json",launch_raw),("gate.json",request_raw),("audit-before.tsv",before),("audit-gate.tsv",after)):
            with (self.out/name).open("xb") as f:f.write(data)
        import json
        tmp=folder/"gate.ack.tmp";ack=folder/"gate.ack.json"
        with tmp.open("x") as f:json.dump(receipt,f,sort_keys=True)
        ack_start=time.time();need(b<=ack_start<deadline and test.poll() is None,"stale ACK")
        try:os.link(tmp,ack)
        finally:tmp.unlink()
        ack_end=time.time();need(ack_start<=ack_end<deadline,"stale ACK publication")
        self.ids=(app,appcid,runner,runnercid,bundlecid);self.folder=folder;self.launch=launch;self.after=after;self.ack=ack_end
        return {**actual,**visual,"udid":self.uid,"appContainer":appcid,"runnerContainer":runnercid,"bundleContainer":bundlecid,"resourceSHA256":BAD_SHA,"captureStart":a,"captureEnd":b,"ackStart":ack_start,"ackEnd":ack_end}
    def finish(self):
        need(self.ids is not None,"poster gate not accepted")
        app,appcid,runner,runnercid,bundlecid=self.ids
        need(self.container("com.jin.duoreader")== (app,appcid) and self.container("com.jin.duoreader.uitests.xctrunner")== (runner,runnercid) and self.resource()==bundlecid,"final app/runner/bundle identity changed")
        tap_raw=self.safe.regular(self.folder/"tap.json",4096);end_raw=self.safe.regular(self.folder/"end.json",4096)
        tap=marker(tap_raw,("epoch",))["epoch"];end=marker(end_raw,("epoch",))["epoch"]
        raw=self.safe.regular(app/"tmp/shelf-events.tsv",2<<20);result=final(self.after,raw,self.launch,self.ack,tap,end)
        for name,data in (("tap.json",tap_raw),("end.json",end_raw),("audit-final.tsv",raw)):
            with (self.out/name).open("xb") as f:f.write(data)
        return result
