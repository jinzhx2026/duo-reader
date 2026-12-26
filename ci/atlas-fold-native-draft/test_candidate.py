"""Bounded offline tests only: real clone/source scope, synthetic endpoint/media rejection."""
import copy,json,math,os,struct,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import prepare as prep
import pair_gate as g
SOURCE=Path(sys.argv.pop(1)).resolve()
D=Path(__file__).resolve().parent
class Source(unittest.TestCase):
 def test_prepare_exact_scope(self):
    with tempfile.TemporaryDirectory() as folder:
        repo=Path(folder).resolve()/"repo"
        sp.run(["git","clone","-q","--shared",str(SOURCE),str(repo)],check=True)
        head=prep.REQUESTED if sp.run(["git","-C",str(repo),"cat-file","-e",prep.REQUESTED+"^{commit}"],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==0 else prep.BASE
        sp.run(["git","-C",str(repo),"checkout","-q","--detach",head],check=True)
        env=dict(os.environ,ATLAS_FOLD_DISPOSABLE_ROOT=str(repo))
        sp.run([sys.executable,"-I","-B",str(D/"prepare.py")],cwd=repo,env=env,check=True)
        self.assertEqual((repo/"DuoReaderUITests/AtlasFoldTests.swift").read_bytes(),(D/"AtlasFoldTests.swift").read_bytes())
        self.assertEqual(sp.check_output(["git","-C",str(repo),"status","--porcelain"],text=True).strip(),"?? DuoReaderUITests/AtlasFoldTests.swift")
        sp.run(["git","-C",str(repo),"diff","--check"],check=True)
 def test_source_contract_and_no_bypass(self):
    s=(D/"AtlasFoldTests.swift").read_text()
    self.assertIn('app.launchArguments = ["-hingeFeedback"]',s)
    for prohibited in ('"-nosplash"','"-reader"','"-folioLab"','"-foldDuringExit"','"-switchLab"','next-pose','UserDefaults','CollectionStore'):
        self.assertNotIn(prohibited,s)
    self.assertNotIn('.coordinate(withNormalizedOffset: CGVector(dx: 0.5',s)
    self.assertEqual(s.count(".coordinate(withNormalizedOffset:"),2) # paper drag endpoints only
    chain=['try settled("outer-before", .cover)','try request("unfold", from: .cover, to: .pi)',
          'try settled("inner-before", .spread)','try settled("atlas-before-fold", .atlas)',
          'try request("fold", from: .atlas, to: 0)','try settled("outer-after-fold", .cover)',
          'try request("reexpand", from: .cover, to: .pi)','try settled("inner-after-reexpand", .spread)',
          'try settled("atlas-reopened", .atlas)','try tap("atlas-close")','try settled("inner-final", .spread)']
    offsets=[s.index(x) for x in chain];self.assertEqual(offsets,sorted(offsets))
    self.assertEqual(s.count('try tap("atlas-close")'),1)
    for field in ('fields["source"] == "api"','fields["anchor"] == "2"','leftBody.count != 0','controls.isHittable','guard let source = snapshot(from)','toolsHidden'):
        self.assertIn(field,s)
 def test_no_active_workflow_or_receipt_reuse(self):
    self.assertNotEqual(g.CASE,"DuoReaderUITests/FilesRootTests/testDuoTXTTransition")
    self.assertNotIn("03-transition-inner.mp4",g.PROPOSED_MEMBERS)
def box(kind,payload):return struct.pack(">I4s",len(payload)+8,kind)+payload
def full(kind,payload):return box(kind,b"\0\0\0\0"+payload)
def movie(path,pts,pixels,codec):
    ticks=[round(v*600) for v in pts];n=len(ticks);step=60
    visual=bytearray(78);struct.pack_into(">HH",visual,24,*pixels)
    stsd=full(b"stsd",struct.pack(">I",1)+box(codec,visual))
    stsz=full(b"stsz",struct.pack(">II",1,n));stts=full(b"stts",struct.pack(">III",1,n,step))
    ctts=full(b"ctts",struct.pack(">I",n)+b"".join(struct.pack(">Ii",1,v-i*step) for i,v in enumerate(ticks)))
    mdhd=full(b"mdhd",struct.pack(">IIII",0,0,600,n*step)+b"\0"*4)
    hdlr=full(b"hdlr",struct.pack(">I4s",0,b"vide")+b"\0"*12)
    stbl=box(b"stbl",stsd+stsz+stts+ctts)
    path.write_bytes(box(b"mdat",b"x"*n)+box(b"moov",box(b"trak",box(b"mdia",mdhd+hdlr+box(b"minf",stbl)))))
def endpoint(mode,t):
    open_=mode!="cover";spread=mode=="spread";atlas=mode=="atlas"
    width,height=(951,669) if open_ else (466,678)
    right=[500,50,30,40] if open_ else [20,50,30,40]
    rp=[600,600,15,15] if open_ else [300,600,15,15]
    row=dict(epoch=t,nativeRadians=math.pi if open_ else 0,
        viewport=f"source=api status={'open' if open_ else 'closed'} deg={180 if open_ else 0} size={width}x{height} axis={'vertical' if open_ else 'none'} seam={475.5 if open_ else 0} inset=0 bar=none mode={'atlas' if atlas else 'book'} anchor=2 pages={'1,2' if spread else '2'} tools=horizontal",
        appFrame=[0,0,width,height],pages=["page-2"],pageFrames=[dict(id="page-2",frame=rp)],
        ink=[dict(id="ink-1-0",text=g.TEXT2,frame=right)],toolsHidden=True,panel=None)
    if spread:
        row["pages"].insert(0,"page-1")
        row["pageFrames"].insert(0,dict(id="page-1",frame=[30,600,15,15]))
        row["ink"].insert(0,dict(id="ink-0-0",text=g.TEXT1,frame=[20,50,30,40]))
    if atlas:row["panel"]=dict(title="知识星图",titleFrame=[20,20,100,40],closeFrame=[400,20,44,44])
    return row
class Gate(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.out=Path(self.tmp.name)
    self.times=dict(zip(g.PHASES,(3.,5.2,8.,10.,13.,16.,18.,20.,22.2)))
    self.stages={}
    for p,m in zip(g.PHASES,g.MODES):
        self.stages[p]=[endpoint(m,self.times[p]),endpoint(m,self.times[p]+.2)]
        self.write_stage(p)
    self.requests={"unfold":dict(epoch=7,fromRadians=0,toRadians=math.pi,source=endpoint("cover",6.99)),
                   "fold":dict(epoch=12,fromRadians=math.pi,toRadians=0,source=endpoint("atlas",11.99)),
                   "reexpand":dict(epoch=15,fromRadians=0,toRadians=math.pi,source=endpoint("cover",14.99))}
    for p,row in self.requests.items():self.obj("atlas-fold-"+p+"-request.json",row)
    self.marks=[("page-turn",2),("outer-ready",3.2),("capture-start",5),("outer-before",5.4),
       ("unfold-request",7),("unfold-returned",7.1),("inner-before",8.2),("tap-compare-atlas",9.5),
       ("atlas-before-fold",10.2),("fold-request",12),("fold-returned",12.1),("outer-after-fold",13.2),
       ("reexpand-request",15),("reexpand-returned",15.1),("inner-after-reexpand",16.2),
       ("tap-compare-atlas",17.5),("atlas-reopened",18.2),("tap-atlas-close",19.5),("inner-final",20.2),
       ("capture-end",22),("inner-post-record",22.4)]
    self.pts={g.CLIPS[0]:[i/10 for i in range(181)],g.CLIPS[1]:[i/10 for i in range(221)]}
    self.media={k:dict(width=g.SIZES[k][0],height=g.SIZES[k][1],trackStart=0,
        trackDuration=len(v)/10,assetDuration=len(v)/10) for k,v in self.pts.items()}
    self.obj("media.json",self.media)
    for name,pts in self.pts.items():self.movie(name,pts)
    self.write_pts()
    self.windows=dict(inner_request=4,inner_ready=4.2,inner_release=5,inner_result=21.8,inner_stop=21.9,
                      cover_start=1,test_started=.5,test_finished=23)
 def tearDown(self):self.tmp.cleanup()
 def obj(self,n,x):self.out.joinpath(n).write_text(json.dumps(x))
 def write_stage(self,p):self.obj("atlas-fold-"+p+".json",self.stages[p])
 def log(self):return "".join(f"ATLAS_FOLD {name} {stamp}\n" for name,stamp in sorted(self.marks,key=lambda m:m[1]))
 def movie(self,name,pts,codec=None,pixels=None):
    movie(self.out/(name+".mp4"),pts,pixels or g.SIZES[name],codec or (b"hvc1" if name==g.CLIPS[0] else b"avc1"))
 def write_pts(self):
    text=""
    for name,pts in self.pts.items():
        text+="".join(f"{name} {i} {p}\n" for i,p in enumerate(pts))
        text+=f"DECODED {name} {len(pts)} maxGap {max(b-a for a,b in zip(pts,pts[1:]))}\n"
    (self.out/"pts.txt").write_text(text)
 def verify(self):
    ep=g.verify_endpoints(self.out,self.log());spans=g.verify_originals(self.out)
    return g.verify_windows(ep,spans,**self.windows)
 def test_positive_synthetic_schema_only(self):self.assertIn("still required",self.verify())
 def test_same_sentence_drift(self):
    self.stages["outer-after-fold"][0]["ink"][0]["text"]="different"
    self.write_stage("outer-after-fold")
    with self.assertRaisesRegex(RuntimeError,"same-sentence"):self.verify()
 def test_fold_must_start_with_atlas_visible(self):
    self.stages["atlas-before-fold"][1]["panel"]=None;self.write_stage("atlas-before-fold")
    with self.assertRaisesRegex(RuntimeError,"Atlas not visibly open"):self.verify()
 def test_closed_panel_refusal(self):
    self.stages["outer-after-fold"][1]["panel"]=dict(title="知识星图");self.write_stage("outer-after-fold")
    with self.assertRaisesRegex(RuntimeError,"Atlas unexpectedly visible"):self.verify()
 def test_wrong_native_anchor(self):
    self.stages["inner-final"][0]["viewport"]=self.stages["inner-final"][0]["viewport"].replace("anchor=2","anchor=1")
    self.write_stage("inner-final")
    with self.assertRaisesRegex(RuntimeError,"wrong actual endpoint"):self.verify()
 def test_early_manual_close(self):
    self.marks.append(("tap-atlas-close",11))
    with self.assertRaisesRegex(RuntimeError,"duplicate mark"):self.verify()
 def test_fold_before_visible_sample(self):
    self.requests["fold"]["epoch"]=9.9;self.obj("atlas-fold-fold-request.json",self.requests["fold"])
    with self.assertRaisesRegex(RuntimeError,"stale immediate source"):self.verify()
 def test_immediate_fold_source_must_still_be_atlas(self):
    self.requests["fold"]["source"]=endpoint("spread",11.99)
    self.obj("atlas-fold-fold-request.json",self.requests["fold"])
    with self.assertRaisesRegex(RuntimeError,"wrong actual endpoint"):self.verify()
 def test_duplicate_encoded_frame_not_suppressed(self):
    name=g.CLIPS[0];pts=self.pts[name][:];pts.insert(40,pts[40]);self.movie(name,pts)
    with self.assertRaisesRegex(RuntimeError,"duplicate original encoded"):self.verify()
 def test_unique_encoded_frame_missing(self):
    name=g.CLIPS[1];pts=self.pts[name][:];pts.insert(40,pts[40]-.05);self.movie(name,pts)
    with self.assertRaisesRegex(RuntimeError,"omitted original encoded"):self.verify()
 def test_wrong_inner_codec_or_dimension(self):
    name=g.CLIPS[0];self.movie(name,self.pts[name],codec=b"avc1")
    with self.assertRaisesRegex(RuntimeError,"unexpected original video codec"):self.verify()
    self.movie(name,self.pts[name],pixels=[1398,2034])
    with self.assertRaisesRegex(RuntimeError,"encoded LCD dimensions"):self.verify()
 def test_no_cover_video(self):
    self.out.joinpath(g.CLIPS[1]+".mp4").unlink()
    with self.assertRaisesRegex(RuntimeError,"unexpected or missing original"):self.verify()
 def test_no_active_inner_samples(self):
    name=g.CLIPS[0];self.pts[name]=[0,1,4,8,12,18]
    self.movie(name,self.pts[name]);self.write_pts()
    self.media[name].update(trackDuration=18,assetDuration=18);self.obj("media.json",self.media)
    # Unit test the actual window gate independently; this sparse metadata
    # may be rejected even earlier by raw composition limits.
    endpoints=g.verify_endpoints(self.out,self.log())
    with self.assertRaisesRegex(RuntimeError,"missing frames"):
        g.verify_windows(endpoints,self.pts,**self.windows)
 def test_attachment_start_after_actual_page_turn(self):
    self.windows["cover_start"]=2.1
    with self.assertRaisesRegex(RuntimeError,"capture timing"):self.verify()
 def test_duplicate_json(self):
    name=self.out/"atlas-fold-fold-request.json"
    name.write_text('{"epoch":12,"epoch":11,"fromRadians":3.141592653589793,"toRadians":0}')
    with self.assertRaisesRegex(RuntimeError,"duplicate JSON"):self.verify()
if __name__=="__main__":unittest.main()
