"""One real Files Share/Open route and exact fixture per throwaway native run."""
from dataclasses import dataclass
from pathlib import Path
import hashlib, json, re, shutil, stat, sys
CI=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(CI/x) for x in ("share-route-draft","d09","epub-d09","pdf-d09","docx-d09")]+[str(CI)]
import share_native as smoke
import d09, check_route
OUT=Path("citation-proof")
TYPE_MARK="d09-matrix-share-type"
OPEN_MARK=smoke.OPEN_MARKER

@dataclass(frozen=True)
class Spec:
    filename:str
    title:str
    author:str
    digest:str
    identifiers:tuple
    read_marks:tuple

DEFAULT_AUTHOR="作者未标注"
SPECS={
 "txt":Spec("OrbitHarbor.txt","OrbitHarbor",DEFAULT_AUTHOR,d09.DIGEST,
    ("public.plain-text","public.utf8-plain-text","public.utf16-plain-text","public.utf16-external-plain-text"),("original-text","listen-enabled")),
 "epub":Spec("PocketOrbit.epub","潮汐回声","合成校验","c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a",
    ("org.idpf.epub-container",),("epub-ink-0","epub-ink-7","epub-ink-8","epub-ink-15","epub-spine-order","listen-enabled")),
 "pdf":Spec("HarborMixed.pdf","HarborMixed",DEFAULT_AUTHOR,"a6b1ee916155dfbda20ab44d0231ee914ce64377f6dc7ff68bd93aabece73cf5",
    ("com.adobe.pdf",),("pdf-original-page1","pdf-reflow-original-text","pdf-scan-page2")),
 "docx":Spec("Harbor.docx","Harbor",DEFAULT_AUTHOR,"8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2",
    ("org.openxmlformats.wordprocessingml.document",),tuple(f"docx-ink-{i}" for i in range(11))+("docx-all-11","listen-enabled")),
}
PINS={
 "share-route-draft/check_route.py":"b1929cb7eaa80236af0470387fb0afc9fb8f5d9b7067eeb1add592aa0fa2539c",
 "share-route-draft/route.patch":"03b95d493238d00ba55bb4283a0d84c32925eae6c9f555efa5a7ad2e35114762",
 "share-route-draft/main.swift":"6471f921401ffb5a549e3a3ad7ad1c34e92c91afc1c3276ecfb8f8265d871b44",
 "share-route-draft/run_host.sh":"9ddc76c861fca216d5e33aafb0e7fc6208d4e9aeec10b60c3d9ac0a0990110d8",
 "d09/d09.py":"af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22",
 "d09/seal.py":"906db615efd5539be3cdadcc06d4ed0aaf20ba6c472e7eba0fba4d5b719d3b4f",
 "d09/Donor/Courier.swift":"e19ed3bee49633996e1e7336b91c725b6a6360ea4f271096a087dee42ff2d2d0",
 "d09/Donor/project.yml":"eb5cb70cff8641a3cf0a106f1acd940ea0128990ed36f932211deaf00360d157",
 "record_phone_layout.py":"66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9",
 "record_shelf76.py":"ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c",
 "phone_decode.swift":"b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5",
 "share-route-draft/NativeShareTests.swift":"c0e12e289b228089e76bcd813366099c5297e0bc22ddfadf11e8cbbbb1242f19",
 "share-route-draft/run_native.sh":"3121a989ef4fd2815b8d07cbc9b44e891cdc2f81ec9bcaf591df79aa9e2fbd77",
 "share-route-draft/share_native.py":"c7fcc106ae3c246a2151bb1fb9fc2fde79222cfcfcd0732063f45580d7b6357d",
 "epub-d09/Courier.swift":"1057514e8ae62fd94c7deec1794ccd7d3ca63cab8dd3c81ee49fe6394e50910a",
 "epub-d09/project.yml":"6c6503910d3f3c932f6febb590b46b244448af18b63b659c88737d3d5113d13a",
 "pdf-d09/Courier.swift":"c02c9cdb50312eaf4c9c2d368bc941a03d0dbe8a9dfc23941eccb3dac9f3edcb",
 "pdf-d09/project.yml":"b0882f75e13f1fd926299508a7a931a8f12948ae1fcd4a6ed504f52f017d914c",
 "docx-d09/Courier.swift":"da424a065745043921df528354d2a5308dc5a66d4177c802491fe54937c6f035",
 "docx-d09/project.yml":"d01e561cf9f1375f44f77480dd39fc522701aa7a12ea5216452a4938e635bbe1",
 "epub-d09/epub_d09.py":"ca12651d0c0934c5a1f2e2f677968c140d72cfc31134e41212ea06212e7de62a",
 "epub-d09/build_fixture.py":"dcdae80bf1058bdafcefed1f9888f700b6af956276eea5d04ec2cf30d9c39567",
 "pdf-d09/pdf_d09.py":"e98b9c79422218fe800c845b32fa6f7285d5dab2eef6a089bd52ce8348e4ab78",
 "pdf-d09/HarborMixed.pdf":"a6b1ee916155dfbda20ab44d0231ee914ce64377f6dc7ff68bd93aabece73cf5",
 "docx-d09/docx_d09.py":"8e6e3d016112c2f14603bc4ddd58407954a0534a9797aa8305438282907da545",
 "docx-sdk273/Harbor.b64":"e97fbf04918b4420a8cdf3ccd932e82f0eea7097b977dbdb9d47ae4809efb6fc",
}
def need(ok,msg): d09.require(ok,msg)
def replace(s,old,new,count=1):
    need(s.count(old)==count,"matrix template drift")
    return s.replace(old,new)
def verify_inputs():
    for name,digest in PINS.items():
        p=CI/name
        need(p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==digest,"matrix input drift "+name)
def fixture(fmt):
    if fmt=="txt": data=d09.EXPECTED
    elif fmt=="epub":
        import epub_d09
        data=epub_d09.fixture()
    elif fmt=="pdf":
        import pdf_d09
        data=pdf_d09.fixture(CI/"pdf-d09/HarborMixed.pdf")
    elif fmt=="docx":
        import docx_d09
        data=docx_d09.fixture(CI/"docx-sdk273/Harbor.b64")
    else: raise ValueError("unsupported format")
    need(hashlib.sha256(data).hexdigest()==SPECS[fmt].digest,"fixture digest")
    return data
def case(route,fmt):
    return smoke.CASES[route].replace("TXT",fmt.upper())
def marks(route,fmt):
    return smoke.MARKS[route][:-2]+SPECS[fmt].read_marks
def rewrite_test(source,fmt):
    need(hashlib.sha256(source.encode()).hexdigest()==PINS["share-route-draft/NativeShareTests.swift"],"test source drift")
    spec=SPECS[fmt]
    if fmt=="txt": return source
    stem=Path(spec.filename).stem
    source=replace(source,r"OrbitHarbor(\.txt)?",stem+r"(\."+fmt+")?",2)
    source=replace(source,"owned-OrbitHarbor","owned-"+spec.title,4)
    source=replace(source,"TXTAndRead",fmt.upper()+"AndRead",2)
    # Replace only the reading assertions after a route has collected the book.
    start='        for (i, text) in ["落潮时分，白鹭停在石桥尽头。", "木船绕过浅滩，驶向灯塔。"].enumerated() {'
    end='        mark("listen-enabled")\n'
    need(source.count(start)==source.count(end)==2,"reading block drift")
    chunks=source.split(start)
    output=chunks[0]
    body=(Path(__file__).with_name(fmt+".swift.txt")).read_text()
    for chunk in chunks[1:]:
        _,tail=chunk.split(end,1)
        output+=body+tail
    return output

def prepare(route,fmt):
    verify_inputs()
    spec=SPECS[fmt]
    original=fixture(fmt)
    smoke.prepare(route)
    test=Path("DuoReaderUITests/NativeShareTests.swift")
    test.write_text(rewrite_test(test.read_text(),fmt))
    # Only donor's independent app resource changes. No reader fixture seed.
    if fmt!="txt":
        donor=CI/"d09/Donor"
        for name in ("Courier.swift","project.yml"):
            shutil.copyfile(CI/(fmt+"-d09")/name,donor/name)
        with (donor/spec.filename).open("xb") as stream: stream.write(original)
    if route=="share":
        ext=Path("Share/ShareViewController.swift")
        old='            DispatchQueue.main.async { self?.show(staged != nil) }'
        new='''            // Test-only passive receipt of actual provider identifier after the real stage.
            if staged != nil {
                let marker = folder.deletingLastPathComponent().appendingPathComponent("d09-matrix-share-type")
                let first = !FileManager.default.fileExists(atPath: marker.path)
                try? Data((first ? type.identifier : "duplicate").utf8).write(to: marker, options: .atomic)
            }
'''+old
        ext.write_text(replace(ext.read_text(),old,new))
    else:
        app=Path("DuoReader/DuoReaderApp.swift")
        text=replace(app.read_text(),"import SwiftUI","import SwiftUI\nimport UniformTypeIdentifiers")
        old='                let exact = url.isFileURL && url.lastPathComponent == "OrbitHarbor.txt"'
        new='''                // Observe real URL metadata, never send/invoke a callback ourselves.
                let exact = url.isFileURL && url.lastPathComponent == "'''+spec.filename+'''"
                let scope = url.startAccessingSecurityScopedResource()
                defer { if scope { url.stopAccessingSecurityScopedResource() } }
                let identifier = (try? url.resourceValues(forKeys: [.contentTypeKey]).contentType)?.identifier ?? "missing"'''
        text=replace(text,old,new)
        text=replace(text,'                try? Data([exact && first ? 1 : 255]).write(to: marker, options: .atomic)',
            '                try? Data((exact && first ? identifier : "invalid").utf8).write(to: marker, options: .atomic)')
        app.write_text(text)

def observed_type(marker,spec):
    try:
        value=d09.evidence_file(marker,128).decode("ascii")
        return value if value in spec.identifiers else None
    except (OSError,RuntimeError,UnicodeError): return None
def typed(marker,spec): return observed_type(marker,spec) is not None

def precheck(route,fmt,group):
    spec=SPECS[fmt]
    files=smoke.inbox_entries(group)
    marker=group/TYPE_MARK
    if route=="open":
        need(not files and d09.absent(marker),"unexpected earlier Share")
        return {"initial_group_empty":True}
    need(len(files)==1 and files[0].suffix=="."+fmt and stat.S_ISREG(files[0].lstat().st_mode),"stage format/count")
    need(d09.evidence_file(files[0],len(fixture(fmt)))==fixture(fmt),"stage bytes")
    need(typed(marker,spec),"actual selected provider UTI missing or wrong")
    return {"one_staged":True,"bytes_match":True,"typed_provider":True,"identifier":observed_type(marker,spec)}

def record(route,fmt,bundle):
    import record_phone_layout as phone
    d09.CASE=case(route,fmt)
    original=phone.clip
    def observed(name,*args):
        if name=="02-import":
            pre=precheck(route,fmt,smoke.container(smoke.GROUP))
            (OUT/"matrix-pre.json").write_text(json.dumps(pre,sort_keys=True))
            print("MATRIX_PRE",route,fmt,json.dumps(pre,sort_keys=True),flush=True)
        return original(name,*args)
    phone.clip=observed
    try: d09.record(bundle)
    finally: phone.clip=original

def flags(route,fmt,data,group,pre):
    spec=SPECS[fmt]; raw=fixture(fmt)
    root=data/"Library/Application Support/Collection"
    path=root/(spec.digest+"."+fmt)
    result=dict(prelaunch=False,archive_bytes=False,archive_single=False,catalog=False,no_pending=False,group_drained=False,native_type=False)
    result["prelaunch"]=(pre=={"initial_group_empty":True} if route=="open" else isinstance(pre,dict) and pre.get("identifier") in spec.identifiers and pre=={"one_staged":True,"bytes_match":True,"typed_provider":True,"identifier":pre["identifier"]})
    try:
        result["archive_bytes"]=d09.evidence_file(path,len(raw))==raw
        result["archive_single"]=[p.name for p in root.iterdir() if p.suffix.lower().lstrip(".") in SPECS or re.fullmatch(r"[0-9a-f]{64}\..+",p.name)]==[path.name]
        index=d09.read_json(root/"index.json"); rows=index["volumes"]
        result["catalog"]=isinstance(rows,list) and len(rows)==1 and isinstance(rows[0],dict) and index.get("removed") in (None,[]) and rows[0].get("manual") is False and all(rows[0].get(k)==v for k,v in dict(id=spec.digest,title=spec.title,author=spec.author,file=path.name,source=None).items())
    except (OSError,RuntimeError,ValueError,TypeError,KeyError): pass
    try:
        incoming=root/"Incoming"
        result["no_pending"]=stat.S_ISDIR(root.lstat().st_mode) and (d09.absent(incoming) or stat.S_ISDIR(incoming.lstat().st_mode) and not any(incoming.iterdir()))
        result["group_drained"]=not smoke.inbox_entries(group)
        group_type=group/TYPE_MARK; open_type=data/"tmp"/OPEN_MARK
        result["native_type"]=(typed(group_type,spec) and isinstance(pre,dict) and observed_type(group_type,spec)==pre.get("identifier") and d09.absent(open_type) if route=="share" else d09.absent(group_type) and typed(open_type,spec))
    except (OSError,RuntimeError): pass
    return result
def contract(value):
    keys={"prelaunch","archive_bytes","archive_single","catalog","no_pending","group_drained","native_type"}
    need(isinstance(value,dict) and set(value)==keys and all(v is True for v in value.values()),"matrix storage acceptance")
def collect(route,fmt):
    p=OUT/"matrix-pre.json"; pre=d09.read_json(p) if p.is_file() else {}
    data,group=smoke.container("data"),smoke.container(smoke.GROUP)
    result=flags(route,fmt,data,group,pre)
    target=group/TYPE_MARK if route=="share" else data/"tmp"/OPEN_MARK
    actual=observed_type(target,SPECS[fmt])
    if actual is not None: print("MATRIX_TYPE",route,fmt,actual,flush=True)
    (OUT/"checks.json").write_text(json.dumps(result,sort_keys=True))
    contract(result)
def validate(route,fmt):
    d09.CASE=case(route,fmt)
    old=d09.successful_checks; d09.successful_checks=contract
    try: d09.validate(hevc=True)
    finally: d09.successful_checks=old
    logs=d09.evidence_file(OUT/"run.log",8<<20).decode(errors="replace")
    cursor=0
    for mark in marks(route,fmt):
        pos=logs.find("D09 "+mark+" ",cursor)
        need(pos>=cursor,"missing format mark "+mark)
        cursor=pos+len(mark)
    received=re.findall(r"(?m)^MATRIX_TYPE "+route+" "+fmt+r" ([A-Za-z0-9.-]+)$",logs)
    need(len(received)==1 and received[0] in SPECS[fmt].identifiers,"exact native type log evidence")
    if route=="share":
        before=re.findall(r"(?m)^MATRIX_PRE "+route+" "+fmt+r" (.+)$",logs)
        need(len(before)==1 and json.loads(before[0]).get("identifier")==received[0],"pre and final type disagree")
    for mark in ("SHARE_ROUTE_HOST_MATRIX_OK","SHARE_ROUTE_GENERATED_BUNDLES_OK","MATRIX_PRE "+route+" "+fmt+" "):
        need(mark in logs,"missing matrix gate")
def emit_run(fmt):
    need(fmt in SPECS,"unknown format")
    verify_inputs()
    original=(CI/"share-route-draft/run_native.sh").read_text()
    for mode in ("prepare","record","collect","validate"):
        old=f'ci/share-route-draft/share_native.py {mode} "$route"'
        new=f'ci/share-format-matrix/matrix.py {mode} "$route" {fmt}'
        original=replace(original,old,new)
    return original
if __name__=="__main__":
    mode,*args=sys.argv[1:]
    if mode=="emit-run":
        need(len(args)==1,"one format")
        sys.stdout.write(emit_run(args[0]))
    else:
        route,fmt,*rest=args
        need(route in smoke.CASES and fmt in SPECS,"known route/format")
        if mode=="record":
            need(len(rest)==1,"bundle")
            record(route,fmt,rest[0])
        else:
            need(not rest,"extra arguments")
            {"prepare":prepare,"collect":collect,"validate":validate}[mode](route,fmt)
