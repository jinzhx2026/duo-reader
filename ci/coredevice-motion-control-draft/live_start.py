"""Pure source model of CoreDevice live stdout observation. No recorder executed.

Adapter must timestamp each actual os.read immediately, feed all available
stdout/stderr before considering ACK, poll owned process/group, then perform
exclusive ACK separately. A stdout start is never a framebuffer/sample ACK.
"""
import base64,math,re
UUID=re.compile(r'[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}')
MAX_BYTES=1<<20
MAX_LINE=4096
START=b'Recording started.'
# Exact observed 15.0s grammar, candidate substitution 65.0; if installed
# command differs, fail closed instead of recognizing approximations.
DURATION=65
COMMAND_TIMEOUT=85
HOST_TIMEOUT=95
HEADER=b'Recording for 65.0 seconds. Press Ctrl+C to stop early and save the video.'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def clock(e,m):
 need(type(e) in (int,float) and math.isfinite(e) and e>0 and type(m) is int and m>=0,'actual wall/monotonic clock')
 return (e,m)
class StartObservation:
 def __init__(self,display,spawn_epoch,spawn_ns):
  need(type(display) is str and UUID.fullmatch(display) and display==display.upper(),'exact bracketed primary UUID')
  self.display=display;self.spawn=clock(spawn_epoch,spawn_ns);self.last=self.spawn
  self.pending={'stdout':b'','stderr':b''};self.total={'stdout':0,'stderr':0};self.rows=[];self.lines=[];self.ready=None;self.acked=None;self.blocked=False;self.eof=False
 def feed(self,stream,data,epoch,ns):
  now=clock(epoch,ns);need(now[0]>=self.last[0] and now[1]>=self.last[1] and abs((now[0]-self.last[0])-(now[1]-self.last[1])/1e9)<.5,'ordered actual read clocks');self.last=now
  need(stream in self.pending and type(data) is bytes and data and not self.eof,'actual nonempty pipe read')
  self.total[stream]+=len(data);need(self.total[stream]<=MAX_BYTES,'bounded actual pipe')
  self.rows.append(dict(stream=stream,bytesB64=base64.b64encode(data).decode(),epoch=epoch,monotonicNs=ns))
  self.pending[stream]+=data
  while b'\n' in self.pending[stream]:
   line,self.pending[stream]=self.pending[stream].split(b'\n',1);need(len(line)<=MAX_LINE,'bounded actual line')
   if stream=='stderr':
    # Actual observed stderr empty; unexpected status is not ready evidence.
    if line:self.blocked=True
    continue
   self.lines.append((line,now))
   expected=(START,b'Display: '+self.display.encode(),HEADER)
   i=len(self.lines)-1
   if i<3:
    if line!=expected[i]:self.blocked=True
    elif i==2 and not self.blocked:self.ready=now
   elif self.acked is None:self.blocked=True # stop, duplicate, batch/end-collected or unexpected progress before ACK
  need(len(self.pending[stream])<=MAX_LINE,'bounded partial actual line')
  if stream=='stderr' and data:self.blocked=True
 def candidate(self,epoch,ns,*,child_alive,owned_group,drained):
  now=clock(epoch,ns)
  need(now[0]>=self.last[0] and now[1]>=self.last[1] and abs((now[0]-self.last[0])-(now[1]-self.last[1])/1e9)<.5,'ordered observation clock')
  return (self.ready is not None and not self.blocked and not self.eof and self.acked is None and
          child_alive is True and owned_group is True and drained is True and not any(self.pending.values()) and
          0<=(now[1]-self.spawn[1])/1e9<=20 and 0<=(now[1]-self.ready[1])/1e9<=1)
 def acknowledge(self,epoch,ns,*,child_alive,owned_group,drained):
  # Called immediately BEFORE exclusive marker write. Actual adapter must
  # independently record the write and release bounds (not this timestamp).
  need(self.candidate(epoch,ns,child_alive=child_alive,owned_group=owned_group,drained=drained),'no live recorder status boundary')
  self.acked=clock(epoch,ns);return self.acked
 def close(self):
  self.eof=True

def replay(rows,display,spawn,attempt):
 obs=StartObservation(display,*spawn)
 need(type(rows) is list,'exact raw read history')
 for row in rows:
  need(type(row) is dict and set(row)=={'stream','bytesB64','epoch','monotonicNs'},'exact raw pipe row')
  data=base64.b64decode(row['bytesB64'],validate=True);need(base64.b64encode(data).decode()==row['bytesB64'],'canonical raw bytes')
  obs.feed(row['stream'],data,row['epoch'],row['monotonicNs'])
 if attempt is None:return obs,None
 need(type(attempt) is dict and set(attempt)=={'epoch','monotonicNs','childAlive','ownedGroup','drained'},'exact observed pre-ACK report')
 a=obs.acknowledge(attempt['epoch'],attempt['monotonicNs'],child_alive=attempt['childAlive'],owned_group=attempt['ownedGroup'],drained=attempt['drained'])
 return obs,a
