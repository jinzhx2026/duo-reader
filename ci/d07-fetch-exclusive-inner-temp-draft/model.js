function execute(kind){
  const owned={type:"file",dev:1,ino:100,bytes:""};
  const sentinel={type:"file",dev:1,ino:9,bytes:"immutable"};
  let path=null,dest=null,create=false,moved=false,unlinked=false,ownerOpen=false,registered=false;
  if(["collision-file","collision-directory","collision-link"].includes(kind))path={type:kind.slice(10),dev:1,ino:42,bytes:"retained",child:sentinel};
  const previous=path;
  if(path!==null||kind==="create-failed")return {path,dest,previous,create,moved,unlinked,ownerOpen,registered,sentinel};
  create=true;ownerOpen=true;path=owned;
  if(kind==="fstat-failed"){ownerOpen=false;return {path,dest,previous,create,moved,unlinked,ownerOpen,registered,sentinel}}
  registered=true;
  let removeTemp=true;
  const stillOwns=()=>ownerOpen&&path?.type==="file"&&path.dev===owned.dev&&path.ino===owned.ino;
  if(!["dup-failed","stream-failed"].includes(kind)){
    owned.bytes="complete-epub";
    if(kind==="replace-file")path={type:"file",dev:1,ino:101,bytes:"other"};
    if(kind==="replace-directory")path={type:"directory",dev:1,ino:101,child:sentinel};
    if(kind==="replace-link")path={type:"link",dev:1,ino:101,child:sentinel};
    if(kind==="move-failed")dest={type:"file",dev:1,ino:102,bytes:"destination"};
    if(stillOwns()&&dest===null){
      dest=path;path=null;removeTemp=false;moved=true;
      if(kind==="success-recreated")path={type:"file",dev:1,ino:103,bytes:"new"};
    }
  }
  if(removeTemp&&stillOwns()){path=null;unlinked=true}
  ownerOpen=false;
  return {path,dest,previous,create,moved,unlinked,ownerOpen,registered,sentinel};
}
function need(v,m){if(!v)throw Error(m)}
for(const kind of ["collision-file","collision-directory","collision-link"]){const x=execute(kind);need(x.path===x.previous&&!x.create&&!x.unlinked&&!x.registered&&x.sentinel.bytes==="immutable",kind)}
let x=execute("create-failed");need(!x.create&&!x.registered&&!x.unlinked,"creation failure");
x=execute("fstat-failed");need(x.create&&!x.registered&&!x.unlinked&&x.path!==null&&!x.ownerOpen,"uncertain creation");
for(const kind of ["dup-failed","stream-failed"]){x=execute(kind);need(x.create&&x.registered&&x.unlinked&&x.path===null&&!x.moved,kind)}
for(const kind of ["replace-file","replace-directory","replace-link"]){x=execute(kind);need(x.path.ino===101&&!x.unlinked&&!x.moved&&x.sentinel.bytes==="immutable",kind)}
x=execute("move-failed");need(!x.moved&&x.unlinked&&x.dest.bytes==="destination","nonoverwriting destination");
x=execute("success");need(x.moved&&!x.unlinked&&x.path===null&&x.dest.bytes==="complete-epub","success");
x=execute("success-recreated");need(x.moved&&!x.unlinked&&x.path.bytes==="new"&&x.dest.bytes==="complete-epub","success recreation");
