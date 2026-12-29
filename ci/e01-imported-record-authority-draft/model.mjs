// Synthetic control model only; not Swift, UserDefaults, or native app.
let serial=0;
function model() {
  const id=()=>++serial;
  const owner=id(), books=new Map(), raw=new Map();
  function epoch(k){ if(!books.has(k)) books.set(k,{life:id(),version:id()}); return books.get(k); }
  function begin(k){ return {owner,k,life:epoch(k).life}; }
  function invalidate(k){ books.set(k,{life:id(),version:id()}); }
  function read(s,count) {
    const e=books.get(s.k);
    if(s.owner!==owner || !e || e.life!==s.life) throw Error("staleSession");
    if(!(count>0)) throw Error("invalidCount");
    const bytes=raw.get(s.k)??null;
    const r=bytes===null?{page:0,notes:{},seen:[],bookmarks:[],extracts:{}}:JSON.parse(bytes);
    if(r.page<0||r.page>=count||!Array.isArray(r.seen)||Object.keys(r.notes).some(k=>!(+k>=0&&+k<count)))throw Error("invalidRecord");
    return {r,token:{...s,version:e.version,bytes}};
  }
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  function mutate(s,count,expected,delta,{cancelBefore=false,cancelAfter=false,afterSet=null}={}){
    if(cancelBefore) throw Error("cancelled");
    const pre=read(s,count);
    if(expected&&!eq(expected,pre.token)) throw Error("staleTicket");
    delta(pre.r);
    if(cancelAfter) throw Error("cancelled");
    if(!eq(pre.token,read(s,count).token))throw Error("staleTicket");
    epoch(s.k).version=id();
    const issued=epoch(s.k).version, bytes=JSON.stringify(pre.r);
    raw.set(s.k,bytes);
    if(afterSet)afterSet();
    if(issued!==epoch(s.k).version||raw.get(s.k)!==bytes) throw Error("writeUnconfirmed");
    return read(s,count);
  }
  return {begin,invalidate,read,mutate,raw};
}
function run() {
  const results=[];
  const test=(name,fn)=>{try{if(fn()!==true)throw Error("false");results.push([name,true]);}catch(e){results.push([name,false,String(e)])}};
  const throws=(fn,msg)=>{try{fn();return false;}catch(e){return String(e).includes(msg)}};
  const m=model(), a=m.begin("a"), b=m.begin("b"), count=5;
  const update=(s,f,o={})=>m.mutate(s,count,null,f,o);
  const pre=m.read(a,count);
  test("empty only when absent",()=>pre.r.page===0&&pre.token.bytes===null);
  test("save initial",()=>update(a,r=>r.notes[1]="A").r.notes[1]==="A");
  const old=m.read(a,count).token;
  test("A->B",()=>update(a,r=>r.notes[1]="B").r.notes[1]==="B");
  test("B->A exact bytes",()=>update(a,r=>r.notes[1]="A").token.bytes===old.bytes);
  test("ABA stale despite exact bytes",()=>throws(()=>m.mutate(a,count,old,r=>r.notes[1]="bad"),"staleTicket"));
  test("keep after edit preserves new note",()=>{update(a,r=>r.page=2);return m.read(a,count).r.notes[1]==="A"});
  test("dwell after edit preserves new note",()=>{update(a,r=>r.extracts[1]="full");return m.read(a,count).r.notes[1]==="A"});
  test("confirmed delete",()=>{let t=m.read(a,count).token;m.mutate(a,count,t,r=>delete r.notes[1]);return !("1"in m.read(a,count).r.notes)});
  test("queued keep doesn't resurrect",()=>{update(a,r=>r.page=3);return !("1"in m.read(a,count).r.notes)});
  test("queued dwell doesn't resurrect",()=>{update(a,r=>r.extracts[1]="full");return !("1"in m.read(a,count).r.notes)});
  test("cancel before compare preserves bytes",()=>{let bytes=m.raw.get("a");return throws(()=>update(a,r=>r.page=1,{cancelBefore:true}),"cancelled")&&m.raw.get("a")===bytes});
  test("cancel after delta before set preserves bytes",()=>{let bytes=m.raw.get("a");return throws(()=>update(a,r=>r.page=1,{cancelAfter:true}),"cancelled")&&m.raw.get("a")===bytes});
  test("foreign book token refused",()=>throws(()=>m.mutate(b,count,m.read(a,count).token,r=>r.page=1),"staleTicket"));
  test("foreign authority token refused",()=>{const other=model();other.begin("a");return throws(()=>other.read(a,count),"staleSession")});
  test("cross-book mutation does not alter a epoch",()=>{let t=m.read(a,count).token;update(b,r=>r.page=4);return JSON.stringify(t)===JSON.stringify(m.read(a,count).token)});
  test("purge and reimport same key invalidate old session",()=>{m.invalidate("a");m.raw.delete("a");m.begin("a");return throws(()=>update(a,r=>r.page=0),"staleSession")&&m.raw.get("a")===undefined});
  const anew=m.begin("a");
  test("corrupt data retained",()=>{m.raw.set("a","{broken");return throws(()=>update(anew,r=>r.page=1),"SyntaxError")&&m.raw.get("a")==="{broken"});
  test("wrong range retained",()=>{m.raw.set("a",JSON.stringify({page:50,notes:{},seen:[],bookmarks:[],extracts:{}}));return throws(()=>update(anew,r=>r.page=1),"invalidRecord")&&JSON.parse(m.raw.get("a")).page===50});
  test("unconfirmed set not reported as no change",()=>{m.raw.delete("a");return throws(()=>update(anew,r=>r.page=1,{afterSet:()=>m.invalidate("a")}),"writeUnconfirmed")&&JSON.parse(m.raw.get("a")).page===1});
  return results;
}

const results = run();
console.log(results);
if (results.some(([,ok])=>!ok)) process.exitCode = 1;
