"""Independent actual simulator persisted record/xcresult identity gate, pre-cleanup only."""
import argparse,base64,hashlib,json,os,plistlib,re,subprocess as sp,types,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import prepare as p
CASE=p.CASE;KEY='reader.sample.mist';DOMAIN='DuoReader.FlowUITest.plist';RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
QUOTE='雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。'
PAGE='迟到的信\n\n'+QUOTE+'\n\n信封上是她自己的字。收信的地址却是一座早已停用的灯塔。'
NOTE='E02 actual continuous source note';OFFSET=12
# At offset12 the 24-Character context lies entirely in the pinned first page.
MARK=dict(edition=KEY,chapter='continuous',revision='1',offset=OFFSET,quote=PAGE[OFFSET:OFFSET+24],before=PAGE[:OFFSET],after=PAGE[OFFSET+24:OFFSET+40])
MARKERS=['E02_ACTUAL_NOTE_SAVED offset=12 original=1 font=20','E02_ACTUAL_NOTE_REFLOW offset=12 original=1 font=22','E02_ACTUAL_COLD_READER offset=12 original=1 font=22','E02_ACTUAL_NOTE_REOPENED offset=12 original=1 font=22']
V5='ci/archive-live-generated-v5-draft/structural.py';V5_SHA='a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def unique(pairs):
    result={}
    for key,value in pairs:need(key not in result,'duplicate JSON key');result[key]=value
    return result
def parse(raw):return json.loads(raw,object_pairs_hook=unique)
def bounded(path,maxsize):
    need(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1 and 0<path.stat().st_size<=maxsize,'unsafe actual record/input')
    with path.open('rb') as f:raw=f.read(maxsize+1)
    need(len(raw)<=maxsize,'oversized actual record/input');return raw
def validate_record(raw):
    obj=plistlib.loads(raw);need(type(obj) is dict and type(obj.get(KEY)) is bytes,'actual defaults missing exact curated record')
    value=parse(obj[KEY]);need(type(value) is dict and value.get('continuous') is True and type(value.get('page')) is int and value['page']==0 and type(value.get('flowPoints')) is int and value['flowPoints']==22,'actual reflow persisted record mismatch')
    need(value.get('paragraphCount') is None,'owned import cannot satisfy curated route')
    flow=parse(base64.b64decode(value['flowPosition'],validate=True));need(flow==MARK and type(flow['offset']) is int,'actual persisted flow anchor/context mismatch')
    notes=value.get('annotations');need(type(notes) is dict and set(notes)=={'0'},'exact original-page single note required')
    note=notes['0'];need(type(note) is dict and note.get('text')==NOTE and note.get('quote')==QUOTE and note.get('important') is False and note.get('capturedRevision') is None,'actual saved original note mismatch')
    return dict(offset=OFFSET,page=0,font=22,recordSHA256=hashlib.sha256(obj[KEY]).hexdigest(),flowSHA256=hashlib.sha256(base64.b64decode(value['flowPosition'],validate=True)).hexdigest(),noteQuoteSHA256=hashlib.sha256(QUOTE.encode()).hexdigest())
def check_log(raw,ref):
    lines=raw.decode('utf8','strict').splitlines()
    expected='E02_SOURCE_BINDING '+json.dumps(p.source_binding(ref),sort_keys=True)
    marks=['E02_SOURCE_BINDING ']+[x.split(' ')[0]+' ' for x in MARKERS]
    wanted=[expected]+MARKERS
    positions=[]
    for prefix,value in zip(marks,wanted):
        rows=[(i,line) for i,line in enumerate(lines) if line.startswith(prefix)]
        need(len(rows)==1 and rows[0][1]==value,'actual source/marker mismatch '+prefix);positions.append(rows[0][0])
    need(positions==sorted(set(positions)),'actual source/marker order')
def actual_case(root,tree,summary,phone):
    raw=bounded(root/V5,2<<20);need(p.sha(raw)==V5_SHA,'existing exact actual XCTest validator drift')
    module=types.ModuleType('e02_actual_case');module.__file__=str(root/V5);exec(compile(raw,str(root/V5),'exec'),module.__dict__);module.CASE=CASE
    return module.actual_tests(tree,summary,phone)
def read_actual(root,ref,phone,created,summary,tree,log):
    p.verify_after(root,ref)
    uid=phone.get('udid');need(type(uid) is str and re.fullmatch(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',uid) is not None,'actual device UUID')
    need(created==dict(uuid=uid.lower(),runtime=RUNTIME,experiment=p.EXPERIMENT),'actual fresh created identity mismatch')
    need(phone.get('runtime')==RUNTIME and phone.get('case')==CASE and phone.get('ios')=='27.3' and phone.get('state')=='Booted','wrong actual device/case')
    check_log(log,ref);actual_case(root,tree,summary,phone)
    # Exact existing fresh device only; no other simulator, defaults write, or app relaunch.
    data=Path(sp.check_output(['xcrun','simctl','get_app_container',uid,'com.jin.duoreader','data'],timeout=30).decode().strip())
    need(data.is_absolute() and data.resolve()==data and data.is_dir(),'unsafe actual app data root')
    target=data/'Library/Preferences'/DOMAIN;need(target.resolve()==target,'unsafe exact suite path')
    result=validate_record(bounded(target,2<<20));return dict(experiment=p.EXPERIMENT,case=CASE,commit=ref,uuid=uid.lower(),runtime=RUNTIME,**result)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--ref',required=True);a.add_argument('--phone',type=Path,required=True);a.add_argument('--created',type=Path,required=True);a.add_argument('--summary',type=Path,required=True);a.add_argument('--tests',type=Path,required=True);a.add_argument('--log',type=Path,required=True);a.add_argument('--out',type=Path,required=True);args=a.parse_args()
    result=read_actual(Path.cwd(),args.ref,parse(bounded(args.phone,4096)),parse(bounded(args.created,4096)),parse(bounded(args.summary,2<<20)),bounded(args.tests,2<<20),bounded(args.log,8<<20));need(not args.out.exists() and not args.out.is_symlink(),'existing result prohibited')
    fd=os.open(args.out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True)
    print('E02_ACTUAL_RECORD_BINDING_OK',flush=True)
