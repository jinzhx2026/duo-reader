"""Append after source_receipt.py in one checked capsule. Shape evidence only."""
import plistlib
import struct

# This is a role constant, not a caller-selected file path or launcher.
MAIN_BUNDLE = ("Build","Products","Debug-iphonesimulator","DuoReader.app")
MAIN_EXE = "DuoReader"
MAIN_ID = "com.jin.duoreader"
MACHO_COMMAND_CAP = 65536
APP_BINARY_CAP = 256<<20
APP_INFO_CAP = 256<<10
class UniqueAppPlist(dict):
    def __setitem__(self,key,value):
        need(key not in self,"app-info-duplicate")
        super().__setitem__(key,value)

def app_header(prefix,total):
    """Validate limited thin executable structure, not signing or Apple provenance."""
    need(type(prefix) is bytes and type(total) is int and 32<=total<=APP_BINARY_CAP
         and 32<=len(prefix)<=min(total,MACHO_COMMAND_CAP+32),"app-header-range")
    magic,cpu,sub,kind,ncmd,cmdbytes,_,_=struct.unpack_from("<8I",prefix)
    need((magic,cpu,sub,kind)==(0xfeedfacf,0x0100000c,0,2),"app-role-thin-generic-arm64-executable")
    need(0<ncmd<=256 and 8*ncmd<=cmdbytes<=MACHO_COMMAND_CAP
         and len(prefix)>=32+cmdbytes,"app-command-budget")
    pos=32;limit=pos+cmdbytes;version=None;signature=None
    for _ in range(ncmd):
        need(limit-pos>=8,"app-command-truncated")
        cmd,size=struct.unpack_from("<II",prefix,pos)
        need(8<=size<=limit-pos and size%8==0,"app-command-shape")
        if cmd in (0x24,0x25,0x2f,0x30):
            raise ReceiptError("app-platform-legacy")
        if cmd==0x32: # LC_BUILD_VERSION
            need(version is None and size>=24,"app-platform-duplicate")
            platform,minimum,sdk,ntools=struct.unpack_from("<4I",prefix,pos+8)
            need(size==24+8*ntools and platform==7,"app-platform-not-ios-simulator")
            version=(minimum,sdk)
        if cmd==0x1d: # LC_CODE_SIGNATURE location only, contents never consumed.
            need(signature is None and size==16,"app-signature-command")
            offset,byte_count=struct.unpack_from("<II",prefix,pos+8)
            need(limit<=offset<total and 0<byte_count<=total-offset,"app-signature-range")
            signature=(offset,byte_count)
        pos+=size
    need(pos==limit and version is not None and signature is not None,"app-required-command-missing")
    return version

def stable_app_bytes(parent,name,cap,end,execute=False):
    # Reuse exact no-follow/same-fd inode and clock logic, without reading an entire
    # executable into memory. Info.plist is bounded separately and read in full.
    need(name in ("Info.plist",MAIN_EXE),"app-role-file-name")
    fd=os.open(name,OPEN,dir_fd=parent)
    try:
        st=os.fstat(fd);mode=stat.S_IMODE(st.st_mode)
        need(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and
             not mode&0o022 and 0<st.st_size<=cap and (not execute or mode&0o100),"app-owned-artifact")
        seen=0;prefix=bytearray();digest=hashlib.sha256()
        prefix_cap=MACHO_COMMAND_CAP+32 if execute else cap
        while seen<=st.st_size:
            tick(end);raw=os.read(fd,min(1<<18,st.st_size-seen+1))
            if not raw:break
            seen+=len(raw);digest.update(raw)
            if len(prefix)<prefix_cap:prefix.extend(raw[:prefix_cap-len(prefix)])
        need(seen==st.st_size and filekey(st)==filekey(os.fstat(fd))==
             filekey(os.stat(name,dir_fd=parent,follow_symlinks=False)),"app-owned-artifact-drift")
    finally:os.close(fd)
    return seen,digest.hexdigest(),bytes(prefix)

def _app_shape_inner(lease,end):
    """Physical private lease + exact role path. No actual generated/producer claim."""
    with rootfd(lease,True) as root:
        with parents(root,("build",)) as work:
            owned_dir(os.fstat(work),True)
            with parents(work,("Derived",)+MAIN_BUNDLE) as app:
                n,info_digest,raw=stable_app_bytes(app,"Info.plist",APP_INFO_CAP,end)
                p=plistlib.loads(raw,dict_type=UniqueAppPlist)
                need(type(p) is UniqueAppPlist and p.get("CFBundleIdentifier")==MAIN_ID
                     and p.get("CFBundleExecutable")==MAIN_EXE and p.get("CFBundlePackageType")=="APPL"
                     and p.get("CFBundleSupportedPlatforms")==["iPhoneSimulator"],"app-info-role")
                size,binary_digest,head=stable_app_bytes(app,MAIN_EXE,APP_BINARY_CAP,end,True)
                version=app_header(head,size)
    return (n,info_digest,size,binary_digest,version)

def app_shape_input(lease,end):
    """Private structural receipt. Can't establish task execution or signature validity."""
    tick(end)
    shape=_app_shape_inner(lease,end)
    return {"scope":"app-structural-input-only","shape":shape,
            "generatedTargetBound":False,"executedProducerBound":False,"signatureVerified":False}

def require_same_app_shape(lease,prior,end):
    need(type(prior) is dict and prior.get("scope")=="app-structural-input-only","app-shape-prior")
    need(app_shape_input(lease,end)==prior,"app-shape-changed")
