"""Exact installed spawn help and actual arm64 simulator helper ABI gate."""
import base64,re,struct
from pathlib import Path
HELP_VERSION='DUO-SIM-SPAWN-HELP-1'
TARGET='arm64-apple-ios27.3-simulator';MINSDK=(27<<16)|(3<<8)
HOST_PROCESS_SHA='f50b83189be331c93f74b72848ea38685987dced5d355e4ba443c6cbce0e638f'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def help_review(row,core):
 core.valid_row(row);need(row['label']=='probe-spawn-help' and row['argv']==['xcrun','simctl','help','spawn'] and row['timeoutSeconds']==20,'exact installed spawn help command')
 p=core.outcome(row);need(p.returncode==0,'actual spawn help not returned')
 streams=[x for x in (p.stdout,p.stderr) if x.strip()]
 need(len(streams)==1 and len(streams[0].encode())<=64<<10,'exact bounded help stream')
 # Recognize only installed help explicitly stating a device, executable
 # path and variadic arguments. No assumption from a command name/alias.
 lines=[x.strip() for x in streams[0].splitlines() if re.match(r'(?i)^\s*usage:',x)]
 need(len(lines)==1,'unique actual spawn usage')
 grammar=r'(?i)Usage:\s+simctl\s+spawn\s+<device>\s+(?:(?:\[--standalone\]|\[--wait-for-debugger\]|\[--arch\s+<arch>\])\s+)*<path to executable>\s+\[<args>\.\.\.\]'
 need(re.fullmatch(grammar,lines[0]),'unrecognized actual spawn usage: no execution')
 return dict(version=HELP_VERSION,explicitDeviceExecutablePathAndArguments=True)
def mach_header(raw):
 need(type(raw) is bytes and 32<=len(raw)<=64<<10,'bounded Mach-O header')
 magic,cpu,sub,filetype,ncmds,size,flags,reserved=struct.unpack_from('<IiiIIIII',raw,0)
 need(magic==0xfeedfacf and cpu==0x0100000c and filetype==2 and 1<=ncmds<=256 and size%8==0 and size+32==len(raw),'exact arm64 executable load command header')
 pos=32;found=[]
 for _ in range(ncmds):
  need(pos+8<=len(raw),'bounded load command');cmd,n=struct.unpack_from('<II',raw,pos)
  need(n>=8 and n%8==0 and pos+n<=len(raw),'bounded load command size')
  if cmd==0x32:
   need(n>=24,'exact LC_BUILD_VERSION');platform,minos,sdk,tools=struct.unpack_from('<IIII',raw,pos+8)
   need(n==24+8*tools,'bounded build tools');found.append((platform,minos,sdk))
  elif cmd in (0x24,0x25,0x2f,0x30):raise ValueError('legacy platform command not admitted')
  pos+=n
 need(pos==len(raw) and found==[(7,MINSDK,MINSDK)],'exact iOS simulator arm64 platform/minOS/SDK, no host binary')
 return dict(platform='iOS-simulator',cpu='arm64',minimumOS='27.3',sdk='27.3')
def artifact_metadata(work,old,process):
 p=process.artifact_path(work,old);raw=old.safe_read(p,4<<20);need(len(raw)>=32,'actual helper Mach-O')
 size=struct.unpack_from('<I',raw,20)[0];need(32+size<=min(len(raw),64<<10),'bounded actual Mach-O load commands')
 header=raw[:32+size];abi=mach_header(header)
 return dict(path=str(p),sha256=old.sha(raw),bytes=len(raw),header=dict(base64=base64.b64encode(header).decode(),bytes=len(header),sha256=old.sha(header)),abi=abi)
def artifact_review(row,work,old,process):
 need(type(row) is dict and set(row)=={'path','sha256','bytes','header','abi'} and row['path']==str(process.artifact_path(work,old)) and type(row['sha256']) is str and re.fullmatch('[a-f0-9]{64}',row['sha256']) and type(row['bytes']) is int and 32<=row['bytes']<=4<<20,'exact simulator helper artifact metadata')
 h=row['header'];need(type(h) is dict and set(h)=={'base64','bytes','sha256'} and type(h['base64']) is str and len(h['base64'])<=90000 and type(h['bytes']) is int and 32<=h['bytes']<=64<<10 and h['bytes']<=row['bytes'],'bounded actual header bytes')
 raw=base64.b64decode(h['base64'],validate=True);need(base64.b64encode(raw).decode()==h['base64'] and len(raw)==h['bytes'] and old.sha(raw)==h['sha256'] and row['abi']==mach_header(raw),'actual simulator ABI exact header')
 return row
def derive_process(text,sha,once):
 need(sha(text.encode())==HOST_PROCESS_SHA,'exact V3 host query source')
 s=once(text,"HOST='duo-host-process-probe'","HOST='duo-simulator-process-probe'")
 s=once(s,"['xcrun','--sdk','macosx','clang','-std=c11'","['xcrun','--sdk','iphonesimulator','clang','-target','arm64-apple-ios27.3-simulator','-std=c11'")
 a=s.index('def helper_metadata(');b=s.index('def new_window(',a)
 s=s[:a]+"""def helper_metadata(work,old):return namespace.artifact_metadata(work,old,SELF)
def validate_artifact(row,work,old):return namespace.artifact_review(row,work,old,SELF)
"""+s[b:]
 s=once(s,'def sample_argv(work,app,pid,old):','def sample_argv(work,app,pid,uid,old):')
 s=once(s," return [str(artifact_path(work,old)),str(pid),str(app/old.NAME)]"," need(old.owned_container(str(app),uid,'app')==app,'exact owned app executable route')\n return ['xcrun','simctl','spawn',uid,str(artifact_path(work,old)),str(pid),str(app/old.NAME)]")
 s=s.replace('work,app,pid,old','work,app,pid,uid,old')
 s=once(s,"classification='owned-pid-os-observation-only'","classification='owned-simulator-spawn-pid-os-observation-only',queryContext='explicit-owned-uuid-simulator-spawn',namespaceCause='not-established'")
 return s
