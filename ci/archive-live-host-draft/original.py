"""Dormant one-continuous-original HEVC sample adapter, not a native case/receipt gate."""
import hashlib,json,math,os,platform,stat,subprocess,tempfile,types
from pathlib import Path
import host as h
STEM="01-archive";PIXELS=[1206,2622]
PINS={"ci/docx-provenance-native/Decode.swift":"c8b5af3ebc4ca333004c11a453df09c0cbbd2bab950feb0ad80c646a438cc890",
      "ci/original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5"}
def source(repo,name):
    raw=h.read(repo,repo/name,2<<20);h.need(h.sha(raw)==PINS[name],"reviewed decoder/sample source drift");return raw
def decoder_source(repo):
    raw=source(repo,"ci/docx-provenance-native/Decode.swift").decode()
    old='let directory = URL(fileURLWithPath: "docx-provenance-proof", isDirectory: true)'
    new='guard CommandLine.arguments.count == 2 else { fatalError("Expected exact evidence directory") }\nlet directory = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)'
    h.need(raw.count(old)==1 and raw.count('"01-provenance"')==1,"generic decoder anchor drift")
    return raw.replace(old,new).replace('"01-provenance"','"01-archive"').encode()
def identity(out):
    p=out/(STEM+".mp4");h.exact_path(p,out)
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(f.fileno());h.need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=1024**3,"unsafe original")
        digest=hashlib.sha256();count=0
        for chunk in iter(lambda:f.read(1<<20),b""):digest.update(chunk);count+=len(chunk)
        b=os.fstat(f.fileno())
    h.need(count==a.st_size==b.st_size and (a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_ino,b.st_mtime_ns,b.st_ctime_ns),"original changed")
    return dict(sha256=digest.hexdigest(),size=count)
def rows(raw):
    lines=raw.decode("ascii").splitlines();h.need(len(lines)>=3,"incomplete native samples")
    times=[]
    for i,line in enumerate(lines[:-1]):
        v=line.split();h.need(len(v)==3 and v[:2]==[STEM,str(i)],"native row sequence")
        t=float(v[2]);h.need(math.isfinite(t) and (not times or t>times[-1]),"non-increasing native PTS")
        times.append(t)
    v=lines[-1].split();gap=max(b-a for a,b in zip(times,times[1:]))
    h.need(len(v)==7 and v[:4]==["DECODED",STEM,str(len(times)),"maxGap"] and v[-2:]==["codec","hevc"]
           and math.isclose(float(v[4]),gap,rel_tol=1e-7,abs_tol=1e-6),"native decoder summary mismatch")
    return times
def decode_original(repo,out):
    """Future explicit Mac call only. No runner, recorder or seal."""
    repo=Path(repo).resolve();out=Path(out).resolve();h.private_dir(out)
    h.need(platform.system()=="Darwin" and platform.machine()=="arm64","Apple Silicon decoder required")
    version=h.command(["xcodebuild","-version"]);sdk=h.command(["xcrun","--sdk","iphonesimulator","--show-sdk-version"])
    h.need(version=="Xcode 27.3\nBuild version 27C47" and sdk=="27.3","decoder toolchain mismatch")
    before=identity(out);src=decoder_source(repo)
    h.need(not (out/"pts.txt").exists() and not (out/"decoder.json").exists(),"stale original decoder output")
    with tempfile.TemporaryDirectory(prefix="d10-native-decoder-") as tmp:
        folder=Path(tmp);swift=folder/"Decode.swift";exe=folder/"decode"
        swift.write_bytes(src)
        subprocess.run(["xcrun","swiftc","-O",str(swift),"-o",str(exe)],check=True,timeout=120)
        with (out/"pts.txt").open("xb") as stream:
            subprocess.run([str(exe),str(out)],stdout=stream,check=True,timeout=900)
    ledger=h.read(out,out/"pts.txt",64<<20);rows(ledger);h.need(identity(out)==before,"movie changed during native decode")
    h.store(out,out/"decoder.json",h.canonical(dict(sourceSHA256=h.sha(src),original=before,ledgerSHA256=h.sha(ledger),
            toolchain=[*version.splitlines(),sdk],architecture="arm64")),4096)
def verify_samples(repo,out,*,recorded_identity):
    repo=Path(repo).resolve();out=Path(out).resolve();h.private_dir(out)
    h.need({x.name for x in out.iterdir() if x.suffix.lower() in (".mp4",".mov",".m4v")}=={STEM+".mp4"},"one exact continuous original required")
    before=identity(out);h.need(before==recorded_identity,"wrong actual recorder original identity")
    raw=h.read(out,out/"pts.txt",64<<20)
    meta=json.loads(h.read(out,out/"decoder.json",4096),object_pairs_hook=h.unique)
    h.need(meta==dict(sourceSHA256=h.sha(decoder_source(repo)),original=before,ledgerSHA256=h.sha(raw),
                    toolchain=["Xcode 27.3","Build version 27C47","27.3"],architecture="arm64"),"native decoder provenance mismatch")
    p="ci/original_sample_table.py";mod=types.ModuleType("d10_sample_table");mod.__file__=str(repo/p)
    exec(compile(source(repo,p),mod.__file__,"exec"),mod.__dict__)
    result=mod.verify(out/(STEM+".mp4"),rows(raw),PIXELS,hevc=True)
    h.need(identity(out)==before,"original changed during sample check")
    return dict(scope="original-encoded-sample-metadata-only",samples=result,visual="not-evaluated",receipt="not-created")
