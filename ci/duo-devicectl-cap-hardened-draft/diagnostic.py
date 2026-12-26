"""Private post-authentication stage0 record gate; never promotes D09 fail to pass."""
import argparse,hashlib,json,re,stat
from pathlib import Path
ALLOWED={'checks.json','run.log','toolchain.txt'}
D09={'01-export.mp4','02-import.mp4','run.log','toolchain.txt','phone.json','displays.txt','clips.jsonl','checks.json','summary.json','pts.txt'}
SCOPE='fresh-disposable-simulator-only';RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3';TYPE='com.apple.CoreSimulator.SimDeviceType.iPhone-Duo';NAME='DuoDevicectlCapability'
STRICT={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pairs(rows):
    d={}
    for k,v in rows:need(k not in d,'duplicate JSON key');d[k]=v
    return d
def parse(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
def same(a,b):return json.dumps(a,sort_keys=True,allow_nan=False,separators=(',',':'))==json.dumps(b,sort_keys=True,allow_nan=False,separators=(',',':'))
def read(root,name,limit):
    p=root/name;st=p.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=limit,'unsafe diagnostic record');raw=p.read_bytes();need(len(raw)==st.st_size and p.lstat().st_mtime_ns==st.st_mtime_ns,'diagnostic member changed');return raw
def command(row,uid):
    need(type(row) is dict and set(row)=={'label','argv','returncode','stdout','stderr'} and type(row['returncode']) is int and type(row['stdout']) is type(row['stderr']) is str and len(row['stdout'].encode())+len(row['stderr'].encode())<=2<<20,'actual command row schema')
    sim=['xcrun','simctl'];dev=['xcrun','devicectl','device'];a=row['argv'];label=row['label']
    expected={'xcode':['xcodebuild','-version'],'sdk':['xcrun','--sdk','iphonesimulator','--show-sdk-version'],'recorder-help':dev+['capture','screen-record','--help'],'displays-help':dev+['info','displays','--help'],'details-help':dev+['info','details','--help'],'preboot-runtime':sim+['list','runtimes','-j'],'preboot-device-type':sim+['list','devicetypes','-j'],'preboot-devices':sim+['list','devices','-j'],'create':sim+['create',NAME,TYPE,RUNTIME],'native-devices':sim+['list','devices','-j'],'native-runtimes':sim+['list','runtimes','-j']}
    if label in expected:need(a==expected[label],'not exact read-only/disposable command');return
    need(uid is not None,'per-device query with no owned UUID')
    if label in ('native-model','native-runtime','native-ports'):
        wanted={'native-model':sim+['getenv',uid,'SIMULATOR_MODEL_IDENTIFIER'],'native-runtime':sim+['getenv',uid,'SIMULATOR_RUNTIME_VERSION'],'native-ports':sim+['io',uid,'enumerate']};need(a==wanted[label],'wrong exact simulator query');return
    need(label in ('coredevice-details','coredevice-displays') and type(a) is list and len(a)==9 and a[:-1]==dev+['info',label.split('-',1)[1],'--device',uid,'--json-output'] and type(a[-1]) is str and a[-1].startswith('/') and a[-1].endswith('/output.json'),'wrong exact read-only CoreDevice query')
def classify(root,run,commit):
    need(re.fullmatch(r'[0-9]{1,20}',run) and re.fullmatch(r'[0-9a-f]{40}',commit),'exact authenticated receipt identity')
    root=Path(root);need(root.is_dir() and not root.is_symlink(),'private authenticated diagnostic root');m=parse(read(root,'manifest.json',64<<10))
    need(type(m) is dict and set(m)=={'version','result','run','commit','files','missing'} and (m['version'],m['result'],m['run'],m['commit'])==('D09-1','fail',run,commit),'only exact D09 failed diagnostic accepted')
    files=m['files'];need(type(files) is dict and {'checks.json','run.log'}<=set(files)<=ALLOWED and set(m['missing'])==D09-set(files) and len(m['missing'])==len(set(m['missing'])),'exact diagnostic allowlist');need({p.name for p in root.iterdir()}==set(files)|{'manifest.json'},'unexpected authenticated diagnostic member')
    contents={}
    for name,item in files.items():
        raw=read(root,name,32<<20);need(same(item,{'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}),'authenticated member digest mismatch');contents[name]=raw
    report=parse(contents['checks.json']);need(type(report) is dict and report.get('kind')=='duo-devicectl-capability-readonly' and report.get('deviceScope')==SCOPE and report.get('physicalDeviceEvidence') is False and report.get('recordingAttempted') is False and report.get('fullEvidencePass') is False and report.get('nativeHingeVerified') is False and report.get('sameCaseEvidence') is False,'diagnostic-only scope')
    if report.get('stage')=='host-interrupted':
        need(report.get('cleanupConfirmed') is None and type(report.get('orchestratorExit')) is int,'interrupted host cannot claim cleanup');return 'host-incomplete-no-capability-proof'
    need(type(report.get('deviceCreated')) is bool and type(report.get('bootAttempted')) is bool and (report.get('cleanupConfirmed') is None or type(report['cleanupConfirmed']) is bool),'actual host state types')
    uid=report.get('udid');need((report['deviceCreated'] is False and uid is None and report['bootAttempted'] is False) or (report['deviceCreated'] is True and report['bootAttempted'] is True and type(uid) is str and re.fullmatch(r'[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}',uid)),'actual fresh simulator identity')
    if report.get('cleanupConfirmed') is True:need(report['deviceCreated'] is True and same(report.get('cleanupReport'),STRICT),'only exact first strict cleanup confirmed')
    rows=[parse(x) for x in contents['run.log'].decode('utf8','strict').splitlines()];hosts=[x['stage0Host'] for x in rows if type(x) is dict and 'stage0Host' in x];need(len(hosts)==1 and same(hosts[0],report),'actual host report/log mismatch')
    json_rows=[];cmds=[]
    for row in rows:
        if set(row)=={'stage0Host'}:continue
        if set(row)=={'label','raw'}:
            need(row['label'] in ('coredevice-details-json-file','coredevice-displays-json-file') and type(row['raw']) is str and 0<len(row['raw'].encode())<=2<<20,'unexpected actual JSON record');need(type(parse(row['raw'])) is dict,'actual JSON object required');json_rows.append(row['label']);continue
        command(row,uid);cmds.append(row)
    if report.get('stage')=='schema-review-required':
        observed=report.get('discovery');need(type(observed) is dict and observed.get('stage')=='schema-review-required' and observed.get('fullEvidencePass') is False and observed.get('recordingAttempted') is False and uid is not None,'actual read-only discovery scope')
        need(sorted(json_rows)==['coredevice-details-json-file','coredevice-displays-json-file'] and all(sum(x['label']==label and x['returncode']==0 for x in cmds)==1 for label in ('coredevice-details','coredevice-displays')),'actual same-device JSON evidence missing')
        return 'schema-review-required-cleanup-confirmed' if report.get('cleanupConfirmed') is True else 'schema-review-required-cleanup-unconfirmed'
    return 'blocked-no-capability-proof'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);a=p.parse_args();print('PRIVATE DUO STAGE0',classify(a.authenticated_proof,a.run,a.commit))
