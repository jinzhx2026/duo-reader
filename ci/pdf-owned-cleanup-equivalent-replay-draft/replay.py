"""Offline synthetic-only. No arbitrary commands, simulator or product."""
import os,select,signal,socket,subprocess,sys,time,threading
from pathlib import Path
SELF=str(Path(__file__).resolve())
MODES={'cancel','leader-exit','term-ignore','cleanup'}
def read(sock,end):
 b=b''
 while len(b)<128 and select.select([sock],[],[],max(0,end-time.monotonic()))[0]:
  x=sock.recv(1)
  if not x:return None
  b+=x
  if x==b'\n':return b
 return None
def supported():
 return sys.platform in ('linux','darwin') and all(hasattr(os,n) for n in ('waitid','P_PID','WEXITED','WNOHANG','WNOWAIT','getpgid','getsid','killpg'))
def live(pid):
 try:return os.waitid(os.P_PID,pid,os.WEXITED|os.WNOHANG|os.WNOWAIT) is None
 except (OSError,NotImplementedError):return False
def owned(w,pid,child):
 try:
  return (supported() and pid>1 and child>1 and child!=pid and w.pid==pid and live(pid)
    and os.getpgid(pid)==pid and os.getsid(pid)==pid
    and os.getpgid(child)==pid and os.getsid(child)==pid)
 except (OSError,NotImplementedError):return False
def run(mode,cancelled=False,phase='active'):
 if mode not in MODES or phase not in ('active','cleanup') or (phase=='cleanup')!=(mode=='cleanup'):
  raise ValueError('only exact fixtures and phases')
 if cancelled and phase=='active':return ('cancelled',None,(),True,None)
 if not supported():return ('unsupported',None,(),False,None)
 start=time.monotonic()
 allowance={'cancel':3.,'leader-exit':.35,'term-ignore':.25,'cleanup':1.}[mode]
 when=start+allowance
 flag=threading.Event()
 timer=None
 if mode=='cancel':
  timer=threading.Timer(.15,flag.set);timer.start()
  when=start+.15
 end=when+1. if mode!='cleanup' else when
 emit=[]; rc=childrc=None; state='unknown'; closed=False
 p,c=socket.socketpair(); rr,ww=os.pipe(); nonce=os.urandom(12).hex().encode()
 w=None
 try:
  w=subprocess.Popen([sys.executable,'-I',SELF,'watch',mode,str(c.fileno()),str(ww)],pass_fds=(c.fileno(),ww),start_new_session=True)
  c.close();os.close(ww);ww=None
  p.sendall(nonce+b'\n'); ready=read(p,when)
  if ready is None:raise ValueError('missing ready')
  a,token,child=ready.split();child=int(child)
  if a!=b'READY' or token!=nonce:raise ValueError('bad ready')
  if mode=='cleanup':
   done=read(p,end)
   if done!=b'EXIT '+nonce+b' 0\n':raise ValueError('missing exact exit')
   rc=w.wait(timeout=max(0,end-time.monotonic()));childrc=0
   if rc==0:state='completed'
  else:
   if mode=='cancel':
    if not flag.wait(max(0,when+.05-time.monotonic())):raise ValueError('no active cancellation')
   else:time.sleep(max(0,when-time.monotonic()))
   target='cancelled' if mode=='cancel' else 'deadline'
   for sig,tag,cut in [(signal.SIGTERM,'TERM',end-.65),(signal.SIGKILL,'KILL',end-.5)]:
    p.sendall(b'CHECK '+nonce+b' '+tag.encode()+b'\n'); reply=read(p,cut)
    need_exit=tag=='KILL' and mode=='leader-exit'
    expected=b'TERM15' if need_exit else b'LIVE'
    if reply!=b'OK '+nonce+b' '+tag.encode()+b' '+expected+b'\n':raise ValueError('membership/status check failed')
    if need_exit:childrc=-signal.SIGTERM
    if time.monotonic()>=cut or not owned(w,w.pid,child):raise ValueError('ownership lost')
    os.killpg(w.pid,sig);emit.append(tag)
    if tag=='TERM':time.sleep(.1)
   rc=w.wait(timeout=max(0,end-time.monotonic()))
   if rc==-signal.SIGKILL:state=target
 except (OSError,ValueError,NotImplementedError,subprocess.TimeoutExpired):
  state='unknown'
 finally:
  if timer is not None:timer.cancel();timer.join()
  p.close();c.close()
  if ww is not None:os.close(ww)
  if w is not None and rc is None:
   try:rc=w.wait(timeout=max(0,end-time.monotonic()))
   except subprocess.TimeoutExpired:pass
  closed=bool(select.select([rr],[],[],max(0,end-time.monotonic()))[0]) and os.read(rr,1)==b''
  os.close(rr)
 return (state if closed and rc is not None else 'unknown',rc,tuple(emit),closed,childrc)
def watch(mode,fd,proof):
 end=time.monotonic()+2.5; sock=socket.socket(fileno=fd); nonce=read(sock,end)
 if nonce is None:return 41
 nonce=nonce.strip()
 signal.signal(signal.SIGTERM,lambda *_:None)
 p,c=socket.socketpair()
 child=subprocess.Popen([sys.executable,'-I',SELF,'child',mode,str(c.fileno()),str(proof)],pass_fds=(c.fileno(),proof))
 c.close()
 if read(p,end)!=b'CHILD\n':return 42
 sock.sendall(b'READY '+nonce+b' '+str(child.pid).encode()+b'\n')
 if mode=='cleanup':
  rc=child.wait(timeout=1)
  sock.sendall(b'EXIT '+nonce+b' '+str(rc).encode()+b'\n');return rc
 for tag in (b'TERM',b'KILL'):
  if read(sock,end)!=b'CHECK '+nonce+b' '+tag+b'\n':break
  try:
   ended=os.waitid(os.P_PID,child.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT)
   own=os.getpgid(child.pid)==os.getpid()==os.getsid(child.pid)
  except (OSError,NotImplementedError):break
  if not own:break
  state=b'LIVE' if ended is None else b'TERM15' if ended.si_code==os.CLD_KILLED and ended.si_status==signal.SIGTERM else b'OTHER'
  sock.sendall(b'OK '+nonce+b' '+tag+b' '+state+b'\n')
 # Independent bounded fixture control closes, never falls back to signal.
 read(sock,end);p.close()
 try:child.wait(timeout=max(0,end-time.monotonic()))
 except subprocess.TimeoutExpired:return 44
 return 43
def child(mode,fd,proof):
 s=socket.socket(fileno=fd)
 if mode=='leader-exit':
  signal.signal(signal.SIGTERM,signal.SIG_DFL)
 else:signal.signal(signal.SIGTERM,signal.SIG_IGN)
 p=None
 if mode=='leader-exit':
  a,b=socket.socketpair()
  p=subprocess.Popen([sys.executable,'-I',SELF,'leaf',str(b.fileno()),str(proof)],pass_fds=(b.fileno(),proof))
  b.close()
  if read(a,time.monotonic()+.7)!=b'LEAF\n':return 49
 s.sendall(b'CHILD\n')
 if mode=='cleanup':return 0
 read(s,time.monotonic()+2.5)
 return 47
def leaf(fd):
 s=socket.socket(fileno=fd);signal.signal(signal.SIGTERM,signal.SIG_IGN);s.sendall(b'LEAF\n')
 # Keep independent owned sentinel through leader exit/TERM grace.
 time.sleep(2.4)
 return 0
if __name__=='__main__':
 if sys.argv[1] in ('watch','child') and sys.argv[2] in MODES:
  sys.exit(globals()[sys.argv[1]](sys.argv[2],int(sys.argv[3]),int(sys.argv[4])))
 if sys.argv[1]=='leaf':sys.exit(leaf(int(sys.argv[2])))
 sys.exit(64)
