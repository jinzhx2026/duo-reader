import importlib.util,json,os,sys,tempfile,subprocess
from pathlib import Path
def need(x):
 if not x:raise ValueError("WITNESS_HOLD")
os.umask(0o077)
p=Path(__file__).with_name("receipt_v1.py")
q=importlib.util.spec_from_file_location("receipt_v1",p);m=importlib.util.module_from_spec(q);q.loader.exec_module(m)
with tempfile.TemporaryDirectory(prefix="duo-d04-receipt-",dir="/tmp") as root:
 w=subprocess.run([sys.executable,"-I","-B",str(p),"writer",root,"normal"],capture_output=True,timeout=15)
 need(w.returncode==0 and not w.stderr);wp=m.parse(w.stdout.rstrip(b"\n"))
 r=m.Root(root)
 try:
  d=r.ds["AdmissionReceipts"];n=m.phase_name(1);old,b=m.read(d,n)
  new=m.write_new(d,"fault.pending",b);os.rename("fault.pending",n,src_dir_fd=d,dst_dir_fd=d);os.fsync(d)
  found,raw=m.read(d,n);need(raw==b and old["stamp"][:2]!=found["stamp"][:2] and new["stamp"][:2]==found["stamp"][:2])
  r.legacy()
 finally:r.close()
 f=subprocess.run([sys.executable,"-I","-B",str(p),"observe",root],capture_output=True,timeout=15)
 need(f.returncode==0 and not f.stderr);rf=m.parse(f.stdout.rstrip(b"\n"))
 need(rf["pid"]!=wp["pid"] and rf["status"]=="RELEASED_OBSERVED")
 print("D04_V1_PREVIOUS_RECEIPT_SAME_BYTES_NEW_INODE_WITNESS V1_RELEASED_OBSERVED DISTINCT_PID=YES UNANCHORED=YES")
