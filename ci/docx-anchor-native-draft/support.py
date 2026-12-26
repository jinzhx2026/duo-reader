"""Dormant DOCX long native glue: private parser/binary binding, no runner dispatch."""
import hashlib,json,os,re,subprocess as sp,sys,importlib.util,uuid
from pathlib import Path
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT/"ci/docx-nonzero-anchor-draft"))
import host,prepare,collect,fixture
sys.path.insert(0,str(ROOT/"ci/d09"))
import d09
DEC=ROOT/"ci/cancel-decoder-preflight-draft/decoder.py"
DEC_SHA="26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710"
OUT=ROOT/"citation-proof"
def need(ok,msg):d09.require(ok,msg)
def helper():
    need(hashlib.sha256(d09.evidence_file(DEC,1<<20)).hexdigest()==DEC_SHA,"decoder helper drift")
    spec=importlib.util.spec_from_file_location("anchor_decoder",DEC)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    need(mod.SOURCE_SHA=="8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5","decoder source drift")
    return mod
def parser_binding(report,log=None):
    raw=d09.evidence_file(report,256<<10)
    collect.parser_report(report,collect.proof_bytes())
    h=hashlib.sha256(raw).hexdigest()
    # Native host report is canonical single compact JSON line; bind exact
    # bytes rather than reserializing or asserting an expected snapshot.
    text=raw.decode("utf-8")
    need("\n" not in text and "\r" not in text,"parser report line shape")
    marker="D09 DOCX_ANCHOR_PARSER "+h+" "+text
    if log is not None:
        matches=[x for x in log.splitlines() if x.startswith("D09 DOCX_ANCHOR_PARSER ")]
        need(matches==[marker],"actual parser report changed or duplicated")
    return marker
def log_text():
    return d09.evidence_file(OUT/"run.log",8<<20).decode("utf-8",errors="strict")
def app_container():
    udid=str(uuid.UUID(os.environ["PHONE_UDID"])).casefold()
    p=sp.check_output(["xcrun","simctl","get_app_container",os.environ["PHONE_UDID"],"com.jin.duoreader","data"],timeout=40,text=True).strip()
    need(Path(p).is_absolute() and "/devices/"+udid+"/data/" in p.casefold(),"native container identity")
    return Path(p)
def collect_checks(report):
    parser_binding(report,log_text())
    flags=collect.verify(app_container(),OUT,report)
    with (OUT/"checks.json").open("x") as f:json.dump(flags,f,sort_keys=True)
def verify(report):
    log=log_text()
    parser=parser_binding(report,log)
    d=helper()
    bound=d.decoder_binding(ROOT,d.folder_from_env())[1]
    begin=[m.start() for m in re.finditer(r"^D09 DECODER_PREFLIGHT_BEGIN$",log,re.M)]
    compiled=list(re.finditer(r"^D09 DECODER_PREFLIGHT_OK (\{[^\n]+\})$",log,re.M))
    decoded=list(re.finditer(r"^D09 PREFLIGHT_DECODER_EXECUTED (\{[^\n]+\})$",log,re.M))
    first=list(re.finditer(r"^D09 enter [0-9.]+$",log,re.M))
    last=list(re.finditer(r"^D09 docx-anchor-reopened-(1[0-9]|2[0-5]) [0-9.]+$",log,re.M))
    need(all(len(x)==1 for x in (begin,compiled,decoded,first,last)),"unique parser/decoder/native stages")
    need(log.index(parser)<begin[0]<compiled[0].start()<first[0].start()<last[0].start()<decoded[0].start(),"host compile/UI/decode order")
    need(json.loads(compiled[0][1])==bound==json.loads(decoded[0][1]),"exact decoder binding")
    need(d09.read_json(OUT/"checks.json")==collect.verify(app_container(),OUT,report),"collector checks drift")
    print("D09 DOCX ANCHOR PARSER_DECODER_BINDING_OK",flush=True)
if __name__=="__main__":
    mode=sys.argv[1];arg=sys.argv[2:]
    if mode=="host":
        need(len(arg)==1,"host report path")
        report=Path(arg[0]);host.host(ROOT,report);print(parser_binding(report),flush=True)
    elif mode=="prepare":
        need(not arg,"prepare args");prepare.prepare(ROOT)
    elif mode=="compile":
        d=helper();d.compile_decoder(ROOT,d.folder_from_env())
    elif mode=="record":
        need(len(arg)==1,"record case input");d09.CASE=collect.CASE;d09.record(arg[0])
    elif mode=="collect":
        need(len(arg)==1,"collect report path");collect_checks(Path(arg[0]))
    elif mode=="decode":
        d=helper();d.decode_originals(ROOT,d.folder_from_env())
    elif mode=="verify":
        need(len(arg)==1,"verify report path");verify(Path(arg[0]))
    else:raise RuntimeError("unsupported mode")
