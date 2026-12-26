"""D10-ARCHIVE-1 private flat state encoding; no native run or receipt emission."""
import base64,json,os,re,sys,tempfile
from pathlib import Path
HOST_SHA='944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699'
ORIGINAL_SHA='3671d6125f601c0ec24692c52eb394c399d7bfe3d9f860626ef273fca291cec6'
MAX_PACK=56<<20
FORMAT='D10-ARCHIVE-STATE-1'

def host(repo):
    import hashlib,types
    repo=Path(repo).resolve();p=repo/'ci/archive-live-host-draft/host.py'
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=HOST_SHA:raise ValueError('reviewed host drift')
    m=types.ModuleType('archive_receipt_host');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__)
    m.contract(repo);return m

def paths(h):
    return {'session.json'}|{h.name_at(i,s)+'/'+n for i,s in enumerate(h.STAGES) for n in ('state.json','ack.json','ack.bin','request.bin','catalog.bin','prefs.bin','donor.bin')}

def validate_names(h,names):
    fixed=paths(h);h.need(len(names)==41 and fixed<=names,'exact state inventory')
    for i,s in enumerate(h.STAGES):
        pre=h.name_at(i,s)+'/'
        extra=[n for n in names-fixed if n.startswith(pre)]
        h.need(len(extra)==1 and re.fullmatch(re.escape(pre)+r'[0-9a-f]{64}\.txt',extra[0]),'exact original state path')

def capture(h,out):
    root=out/'archive-state';h.private_dir(root)
    names={p.name for p in root.iterdir()};h.need(names=={'session.json'}|{h.name_at(i,s) for i,s in enumerate(h.STAGES)},'exact state folders')
    entries={'session.json':root/'session.json'}
    for i,s in enumerate(h.STAGES):
        folder=root/h.name_at(i,s);h.private_dir(folder)
        for p in folder.iterdir():entries[folder.name+'/'+p.name]=p
    validate_names(h,set(entries));total=0;blobs={}
    for n,p in sorted(entries.items()):
        h.need(p.stat().st_mode&0o077==0,'private state file required')
        limit,empty=h.limits(p.name);raw=h.read(root,p,limit,empty);total+=len(raw);h.need(total<=h.MAX_TOTAL,'state total bound')
        blobs[n]={'sha256':h.sha(raw),'size':len(raw),'base64':base64.b64encode(raw).decode('ascii')}
    return blobs

def packed(repo,out,**identity):
    h=host(repo);out=Path(out).resolve();h.private_dir(out)
    before=h.replay(Path(repo).resolve(),out,**identity);entries=capture(h,out)
    after=h.replay(Path(repo).resolve(),out,**identity)
    h.need(before==after and entries==capture(h,out),'state changed while packing')
    raw=h.canonical({'version':FORMAT,'entries':entries});h.need(len(raw)<=MAX_PACK,'packed bound')
    return raw

def unpacked(repo,raw,**identity):
    """Only private temporary files, exact allowlist; no persistent extraction."""
    h=host(repo);h.need(type(raw) is bytes and 0<len(raw)<=MAX_PACK,'packed bound')
    obj=json.loads(raw,object_pairs_hook=h.unique);h.need(h.canonical(obj)==raw,'noncanonical state pack')
    h.need(type(obj) is dict and set(obj)=={'version','entries'} and obj['version']==FORMAT and type(obj['entries']) is dict,'state pack schema')
    entries=obj['entries'];validate_names(h,set(entries));total=0
    with tempfile.TemporaryDirectory(prefix='d10-private-state-') as d:
        out=Path(d).resolve();h.private_dir(out);root=out/'archive-state';root.mkdir(mode=0o700)
        for i,s in enumerate(h.STAGES):(root/h.name_at(i,s)).mkdir(mode=0o700)
        for n,e in entries.items():
            h.need(type(e) is dict and set(e)=={'sha256','size','base64'} and h.digest(e['sha256']) and type(e['size']) is int and type(e['base64']) is str,'state entry schema')
            limit,empty=h.limits(Path(n).name);h.need((0 if empty else 1)<=e['size']<=limit and len(e['base64'])==4*((e['size']+2)//3),'entry size bound')
            blob=base64.b64decode(e['base64'],validate=True);h.need(base64.b64encode(blob).decode('ascii')==e['base64'] and h.info(blob)=={'sha256':e['sha256'],'size':e['size']},'entry digest mismatch')
            total+=len(blob);h.need(total<=h.MAX_TOTAL,'state total bound');h.store(root,root/n,blob,limit,empty)
        result=h.replay(Path(repo).resolve(),out,**identity)
        h.need(capture(h,out)==entries,'lossless reconstruction mismatch')
        return result
