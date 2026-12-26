"""Disposable phone-only A03 native decoder preflight; old runner and receipt unchanged."""
import argparse, hashlib, importlib.util, json, os, subprocess as sp, tempfile
from pathlib import Path
DIR=Path("ci/a03-decoder-preflight-draft")
HELPER=Path("ci/cancel-decoder-preflight-draft/decoder.py")
HELPER_SHA="26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710"
RUNNER=Path("ci/a03-geometry-host-draft/run.sh")
RUNNER_PRE="481fb558f94b2717bc040c675fb26fe08d82ccd458e98a443b7a8ad8ac9ac84f"
RUNNER_POST="85f8f2e73dd78068867534dce2f67c9be85181150a60cbe8cf8e622f8728ae39"
CAPTURE=Path("ci/a03-geometry-host-draft/capture.py")
CAPTURE_SHA="88d5f850d8dca809e115d6fc2c7e1ebc94d79128a3df7848f9d8abce2d54277e"
SOURCE_SHA="7c030886702066f168751fadd59f714910968f0dc3e885fbd219d439d43c525f"
CASE="DuoReaderUITests/A03GeometryTests/testAsymmetricPhoneLTRAndRTL"
EXPERIMENT="actual-a03-rtl-geometry-v1 7348890820a1c117a8c2a39a6497f941e0c4b4a2b0d2482b1129c452c082ddde"
OLD="""python3 -I -B - <<'DECODE'
import pathlib,subprocess,tempfile
with tempfile.TemporaryDirectory(prefix='a03-decoder-') as folder:
    decoder=pathlib.Path(folder)/'decode'
    subprocess.run(['xcrun','swiftc','-O','ci/phone_decode.swift','-o',str(decoder)],check=True,timeout=120)
    with open('citation-proof/pts.txt','xb') as out:subprocess.run([str(decoder)],stdout=out,check=True,timeout=420)
DECODE
"""
def need(ok,why):
    if not ok:raise RuntimeError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def replace(s,a,b):
    need(s.count(a)==1,"exact reviewed A03 runner anchor drift");return s.replace(a,b)
def helper(root):
    path=root/HELPER
    need(path.is_file() and not path.is_symlink() and sha(path.read_bytes())==HELPER_SHA,"reviewed decoder helper drift")
    spec=importlib.util.spec_from_file_location("a03_reviewed_decoder",path)
    d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
    need(d.SOURCE==Path("ci/phone_decode.swift") and d.COMPILE_TIMEOUT==300 and d.DECODE_TIMEOUT==420,"reviewed compiler contract drift")
    d.SOURCE_SHA=SOURCE_SHA
    return d
def transform(raw):
    need(sha(raw)==RUNNER_PRE,"existing A03 runner drift")
    s=raw.decode()
    s=replace(s,'PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)\n',
              f'python3 -I -B {DIR}/preflight.py compile\nPHONE_UDID=$(python3 -B ci/record_phone_layout.py create)\n')
    s=replace(s,OLD,f'python3 -I -B {DIR}/preflight.py decode\n')
    s=replace(s,'python3 -I -B "$adapter" gate "$mode"\n',
              f'python3 -I -B {DIR}/preflight.py verify-log\npython3 -I -B "$adapter" gate "$mode"\n')
    result=s.encode()
    need(sha(result)==RUNNER_POST,"disposable A03 runner postimage drift")
    return result
def verify_log(root,d,folder):
    lines=d.regular(root/"citation-proof/run.log",8<<20).decode("utf8","strict").splitlines()
    expected=d.decoder_binding(root,folder)[1]
    payload=json.dumps(expected,sort_keys=True)
    def exact(prefix,content=None):
        rows=[(i,line) for i,line in enumerate(lines) if line.startswith(prefix)]
        need(len(rows)==1,"missing or repeated A03 preflight marker "+prefix)
        if content is not None:need(rows[0][1]==content,"A03 marker identity mismatch "+prefix)
        return rows[0][0]
    positions=[exact("A03_CAPTURE_EXPERIMENT ","A03_CAPTURE_EXPERIMENT "+EXPERIMENT),
               exact("D09 DECODER_PREFLIGHT_BEGIN","D09 DECODER_PREFLIGHT_BEGIN"),
               exact("D09 DECODER_PREFLIGHT_OK ","D09 DECODER_PREFLIGHT_OK "+payload),
               exact("A03_CREATED "),exact("A03_BOOT "),
               exact("A03_CAPTURE_CASE ","A03_CAPTURE_CASE "+CASE)]
    arms=[(i,line.split()) for i,line in enumerate(lines) if line.startswith("A03_CAPTURE_ARM ")]
    need(all(len(fields)==4 for _,fields in arms) and [fields[1:3] for _,fields in arms]==[[clip,phase] for clip in ("01-ltr","02-rtl") for phase in ("start","end")],"wrong actual A03 arm order")
    positions.extend(i for i,_ in arms)
    positions.extend([exact("D09 PREFLIGHT_DECODER_EXECUTED ","D09 PREFLIGHT_DECODER_EXECUTED "+payload),exact("A03_CLEANUP ")])
    need(positions==sorted(set(positions)),"A03 preflight not before simulator or decode not after arms")
    need(not any(line.startswith("A03 ORIGINAL SAMPLE GATE ") for line in lines),"original gate already attempted")
    print("A03 DECODER_PREFLIGHT_ORDER_AND_BINDING_OK",flush=True)
def run_disposable(root,d):
    evidence=root/"citation-proof"
    need(not evidence.exists() and not evidence.is_symlink(),"existing evidence prohibited")
    need(not sp.check_output(["git","status","--short","--untracked-files=all"],cwd=root),"need clean disposable checkout")
    need(sha(d.regular(root/CAPTURE))==CAPTURE_SHA,"A03 exact capture adapter drift")
    raw=transform(d.regular(root/RUNNER))
    with tempfile.TemporaryDirectory(prefix="a03-preflight-run-") as tmp:
        parent=Path(tmp).resolve()
        bound=parent/"bound";bound.mkdir(mode=0o700)
        runner=parent/"run.sh";runner.write_bytes(raw)
        need(sha(d.regular(runner))==RUNNER_POST,"disposable runner write drift")
        env=dict(os.environ,**{d.ENV:str(bound)})
        sp.run(["bash",str(runner),"phone"],cwd=root,env=env,check=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("run-disposable","compile","decode","verify-log"));a=p.parse_args()
    root=Path.cwd();d=helper(root)
    if a.mode=="run-disposable":run_disposable(root,d)
    elif a.mode=="compile":d.compile_decoder(root,d.folder_from_env())
    elif a.mode=="decode":d.decode_originals(root,d.folder_from_env())
    else:verify_log(root,d,d.folder_from_env())
