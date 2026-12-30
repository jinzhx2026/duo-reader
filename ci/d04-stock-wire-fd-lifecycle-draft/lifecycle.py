"""Real stock Swift output -> private Linux synthetic filesystem lifecycle only."""
import base64,hashlib,json,os,subprocess,sys,tempfile,types
from pathlib import Path
from unittest.mock import patch

PINS={"preflight":"14908803dcd581e4c9195894ac6f21c4dc0ddd12",
      "observer":"d8ab2a94d6b7e49c6679d5905801d2ab3df314b4",
      "genesis":"23d1ae86fcdc2f8e70acb4b19619cc344998b277",
      "replace":"86fd07adf30132ed386eca31cc1aa533cc7e92f2"}
LABELS=("empty_omitted","two_sources","removed_null","null_reencoded_omitted","removed_empty_array",
        "archive","archive_deleted_group","recover","unknown_root_hold","unknown_root_reencoded",
        "unknown_nested_hold","unknown_nested_reencoded","legacy_filename_hold")
def need(ok):
    if not ok:raise ValueError("D04 integrated fixture HOLD")
def pin(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def load_modules(root):
    for name,h in PINS.items():
        b=(root/(name+".py")).read_bytes();need(pin(b)==h)
        m=types.ModuleType(name);sys.modules[name]=m
        exec(compile(b,name+".py","exec"),m.__dict__)
def bytes_in():
    body=sys.stdin.buffer.read(524289);need(len(body)<=524288)
    lines=body.splitlines();need(len(lines)==14 and lines[-1]==b"D04_STOCK_WIRE_SWIFT_ONLY_OK records=13")
    out={}
    for label,line in zip(LABELS,lines[:-1]):
        parts=line.split(b" ");need(len(parts)==2 and parts[0]==label.encode())
        data=base64.b64decode(parts[1],validate=True);need(base64.b64encode(data)==parts[1]);out[label]=data
    return out
def witness(o):
    return [o.epoch,o.generation,list(o.root),list(o.member),base64.b64encode(o.raw).decode("ascii")]
def fresh(root,fd,o):
    # New exec, same inherited admitted root FD; not a root pathname or authority transfer.
    p=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"observe",
        str(root),str(fd)],input=json.dumps(witness(o)).encode(),pass_fds=(fd,),
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
    need(p.returncode==0 and p.stdout==b"D04_FRESH_EXEC_READ_ONLY_OK\n" and not p.stderr)
def child(root,fd):
    load_modules(root)
    from observer import observe
    raw=sys.stdin.buffer.read(524289);need(len(raw)<=524288)
    expected=json.loads(raw)
    got=observe(fd,expected[0],expected[1]);need(witness(got)==expected)
    print("D04_FRESH_EXEC_READ_ONLY_OK")
def run(root):
    load_modules(root)
    from preflight import bare,Refused,OwnerState,GenesisGrant
    from observer import NAME,observe
    from genesis import publish_genesis
    from replace import FixtureAttempt
    records=bytes_in()
    for label,raw in records.items():
        if label.endswith("_hold"):
            try:bare(raw)
            except Refused:pass
            else:need(False)
        else:bare(raw)
    count=0;readers=0
    def hold(fn):
        nonlocal count
        try:fn()
        except (Refused,OSError):count+=1;return
        need(False)
    def check(fd,o):
        nonlocal readers
        need(observe(fd,o.epoch,o.generation)==o and os.listdir(fd)==[NAME])
        fresh(root,fd,o);readers+=1
    state=OwnerState("synthetic",True,True,True,True)
    def start(fd):
        empty=observe(fd,"synthetic",0)
        grant=GenesisGrant(empty.epoch,empty.root,True,True,True,True)
        return empty,grant
    def create_competitor(fd,raw):
        x=os.open(NAME,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
        with os.fdopen(x,"wb") as f:f.write(raw)
    def normal(fd):
        nonlocal count
        empty,g=start(fd)
        hold(lambda:publish_genesis(fd,empty,state,g,records["unknown_root_hold"]))
        need(os.listdir(fd)==[])
        initial=publish_genesis(fd,empty,state,g,records["two_sources"]);check(fd,initial);count+=1
        hold(lambda:publish_genesis(fd,empty,state,g,records["empty_omitted"]))
        for k in ("unknown_root_hold","unknown_nested_hold","legacy_filename_hold"):
            at=FixtureAttempt(initial,state);hold(lambda:at.replace(fd,records[k]))
            need(observe(fd,"synthetic",1)==initial)
        current=initial
        for label in ("archive","archive_deleted_group","recover"):
            at=FixtureAttempt(current,state)
            found=at.replace(fd,records[label]);need(found.raw==records[label] and found.member[:2]!=current.member[:2])
            check(fd,found);count+=1
            hold(lambda:at.replace(fd,records["two_sources"]))
            hold(lambda:FixtureAttempt(current,state).replace(fd,records[label]))
            current=found
        need(current.generation==4)
    def collision(fd):
        nonlocal count
        before,g=start(fd);link=os.link
        def compete(*args,**kwargs):
            create_competitor(fd,records["empty_omitted"])
            return link(*args,**kwargs)
        with patch("os.link",side_effect=compete):
            hold(lambda:publish_genesis(fd,before,state,g,records["two_sources"]))
        observed=observe(fd,"synthetic",0)
        need(observed.raw==records["empty_omitted"]);check(fd,observed);count+=1
        hold(lambda:publish_genesis(fd,before,state,g,records["two_sources"]))
    def uncertain(fd):
        nonlocal count
        empty,g=start(fd)
        before=publish_genesis(fd,empty,state,g,records["two_sources"])
        check(fd,before);count+=1
        at=FixtureAttempt(before,state);sync=os.fsync
        def fail_dir(x):
            if x==fd:raise OSError("synthetic postreplace directory fsync cut")
            return sync(x)
        with patch("os.fsync",side_effect=fail_dir):
            hold(lambda:at.replace(fd,records["archive"]))
        # New visible bytes not interpreted as successful ACK: prior intent spent.
        observed=observe(fd,"synthetic",1)
        need(observed.raw==records["archive"] and observed.member[:2]!=before.member[:2])
        check(fd,observed);count+=1
        hold(lambda:at.replace(fd,records["two_sources"]))
        hold(lambda:FixtureAttempt(before,state).replace(fd,records["recover"]))
    for case in (normal,collision,uncertain):
        with tempfile.TemporaryDirectory(prefix="duo-stock-wire-fd-") as path:
            fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
            try:case(fd)
            finally:os.close(fd)
    need(count==23 and readers==7)
    print("D04_STOCK_WIRE_LIFECYCLE_SYNTHETIC_ONLY_OK controls=23 fresh_exec=7 production=NOT_TESTED")
if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="observe":child(Path(sys.argv[2]).resolve(strict=True),int(sys.argv[3]))
    elif len(sys.argv)==3 and sys.argv[1]=="run":run(Path(sys.argv[2]).resolve(strict=True))
    else:need(False)
