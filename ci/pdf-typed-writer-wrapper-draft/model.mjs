// Synthetic in-memory control model only. No Swift, Apple APIs, or disk receipt.
let seq=0; const fresh=()=>++seq, clone=x=>JSON.parse(JSON.stringify(x));
const defaultAnchor=()=>({page:0,reflow:false,points:20});
const defaultRecord=()=>({page:0,seen:[],notes:{},extracts:{}});
const fail=msg=>{throw Error(msg)};
function host(){
  const owner=fresh(),live=new Map(),bin=new Map(),opens=new Map(),raw=new Map();
  let locked=false,transition=false,purging=false,writing=false;
  const key=b=>"owned."+b.id;
  function liveCheck(b){
    if(locked||transition||purging||!/^[a-f0-9]{64}$/.test(b.id)||b.file!==b.id+".pdf"||
       JSON.stringify(live.get(key(b)))!==JSON.stringify(b)||bin.has(key(b)))fail("unavailable");
  }
  function open(l){
    liveCheck(l.book);
    const o=opens.get(key(l.book)); if(l.owner!==owner||!o||o.id!==l.id)fail("lease");
    return o;
  }
  function init(b){live.set(key(b),clone(b));}
  function begin(b){
    if(writing)fail("busy"); liveCheck(b);
    const l={owner,book:clone(b),id:fresh()};
    opens.set(key(b),{id:l.id,count:null,mutation:fresh()}); return l;
  }
  function end(l){const o=opens.get(key(l.book)); if(l.owner===owner&&o?.id===l.id)opens.delete(key(l.book));}
  function invalidate(k){opens.delete(k);}
  function commit(fn, ok=true, inPurge=false, during=null){
    if(transition||writing||purging!==inPurge||locked)fail("busy");
    transition=true;try{
      let nLive=new Map(live),nBin=new Map(bin);fn(nLive,nBin);
      if(!ok)return false;
      for(const k of new Set([...live.keys(),...bin.keys(),...nLive.keys(),...nBin.keys()])){
        if(JSON.stringify(live.get(k))!==JSON.stringify(nLive.get(k))||
           JSON.stringify(bin.get(k))!==JSON.stringify(nBin.get(k)))invalidate(k);
      }
      if(during)during(); // Published transition still blocks begin, write and another manifest commit.
      live.clear();bin.clear();
      for(const [k,v] of nLive)live.set(k,v);
      for(const [k,v] of nBin)bin.set(k,v);
      return true;
    }finally{transition=false}
  }
  function archive(b,ok=true,during=null){return commit((v,r)=>{v.delete(key(b));r.set(key(b),b)},ok,false,during)}
  function recover(b){return commit((v,r)=>{r.delete(key(b));v.set(key(b),b)})}
  function purge(b,ok=true){
    if(writing||transition||purging||!bin.has(key(b))||live.has(key(b)))fail("busy");
    purging=true;try{
      commit((v,r)=>r.delete(key(b)),true,true);
      if(!ok){commit((v,r)=>r.set(key(b),b),true,true);return false;}
      invalidate(key(b));raw.delete(key(b));raw.delete(key(b)+".pdf-v1");raw.delete(key(b)+".paragraph");return true;
    }finally{purging=false}
  }
  function strict(rawText,kind){
    if(typeof rawText!=="string")fail("invalid");
    let x;try{x=JSON.parse(rawText)}catch{fail("corrupt")}
    if(!x||Array.isArray(x)||typeof x!=="object")fail("invalid");
    const allowed=kind==="anchor"?["page","reflow","line","points"]:["page","seen","notes","extracts"];
    if(Object.keys(x).some(k=>!allowed.includes(k)))fail("unknown");
    if(kind==="anchor"){
      if(!Number.isInteger(x.page)||typeof x.reflow!=="boolean"||!Number.isInteger(x.points)||
         ("line"in x&&!Number.isInteger(x.line)))fail("invalid");
    }else if(!Number.isInteger(x.page)||!Array.isArray(x.seen)||!x.notes||!x.extracts)fail("invalid");
    return x;
  }
  function valid(a,count,lines=null){
    if(!Number.isInteger(count)||count<1||!Number.isInteger(a.page)||a.page<0||a.page>=count||
       !Number.isInteger(a.points)||a.points<16||a.points>34||("line"in a&&(!Number.isInteger(a.line)||a.line<0||
       (lines!==null&&a.line>=lines)))||(lines!==null&&lines<0))fail("bounds");
  }
  function pair(l,count){
    const k=key(l.book),p=raw.get(k),a=raw.get(k+".pdf-v1");
    if((p===undefined)!==(a===undefined))fail("inconsistent");
    const record=p===undefined?defaultRecord():strict(p,"record");
    const anchor=a===undefined?defaultAnchor():strict(a,"anchor");
    valid(anchor,count); if(record.page!==anchor.page)fail("inconsistent");
    return {record,anchor,p,a};
  }
  function state(l,o,p){return {anchor:clone(p.anchor),ticket:{owner,key:key(l.book),opening:l.id,mutation:o.mutation,raw:p.a}}}
  function bind(l,count){if(writing)fail("busy");let o=open(l);if(o.count!==null||count<1)fail("lease");const p=pair(l,count);o.count=count;return state(l,o,p)}
  function ticket(l,o,p,t){
    if(t.owner!==owner||t.key!==key(l.book)||t.opening!==l.id||t.mutation!==o.mutation||t.raw!==p.a)fail("ticket");
  }
  function write(l,t,a,lines,select,opts={}){
    if(writing)fail("busy");
    writing=true;try{
      if(opts.cancelBefore)fail("cancelled");
      const o=open(l);if(o.count===null)fail("lease");
      valid(a,o.count,lines);const p=pair(l,o.count);ticket(l,o,p,t);
      const k=key(l.book);
      let primary=p.p;
      if(select){
        const r=clone(p.record);r.page=a.page;if(!r.seen.includes(a.page))r.seen.push(a.page);
        primary=JSON.stringify(r);raw.set(k,primary);
        if(opts.primaryUnconfirmed)return "reconciliationRequired";
        if(opts.afterPrimary)opts.afterPrimary();
      }else{
        if(p.a===undefined||p.anchor.page!==a.page||p.record.page!==a.page)fail("inconsistent");
        if(opts.cancelTail)return "cancelledBeforeWrite";
      }
      try{
        const current=open(l);if(current.count!==o.count||current.mutation!==o.mutation||
          raw.get(k+".pdf-v1")!==p.a||raw.get(k)!==primary)return "reconciliationRequired";
        current.mutation=fresh();raw.set(k+".pdf-v1",JSON.stringify(a));
        if(opts.sidecarUnconfirmed){raw.set(k+".pdf-v1","corrupt");return "reconciliationRequired"}
        if(opts.afterSidecar)opts.afterSidecar();
        const after=open(l),updated=pair(l,o.count);
        if(after.mutation!==current.mutation||raw.get(k)!==primary||raw.get(k+".pdf-v1")!==JSON.stringify(a))return "reconciliationRequired";
        return state(l,after,updated);
      }catch{return "reconciliationRequired"}
    }finally{writing=false}
  }
  return {owner,key,raw,live,bin,init,begin,end,bind,archive,recover,purge,commit,write,
    lock(v){locked=v}};
}
const book=(c,title=c)=>({id:c.repeat(64),file:c.repeat(64)+".pdf",title});
const a=book("a"),b=book("b");
const test=[];const check=(n,f)=>{try{if(f()!==true)fail("assert");test.push([n,true])}catch(e){test.push([n,false,String(e)])}};
const reject=(f,part)=>{try{f();return false}catch(e){return String(e).includes(part)}};
const fixture=()=>{let h=host();h.init(a);h.init(b);let l=h.begin(a),s=h.bind(l,3);return {h,l,s,k:h.key(a)}};
const select=(h,l,t,a,opts={})=>h.write(l,t,a,4,true,opts);
const present=(h,l,t,a,opts={})=>h.write(l,t,a,4,false,opts);
check("canonical lowercase digest and matching file",()=>{const h=host(),v=book("A");h.init(v);return reject(()=>h.begin(v),"unavailable")});
check("non-PDF file refused",()=>{const h=host(),v={...a,file:a.id+".txt"};h.init(v);return reject(()=>h.begin(v),"unavailable")});
check("locked and archived refused",()=>{const h=host();h.init(a);h.lock(true);const x=reject(()=>h.begin(a),"unavailable");h.lock(false);h.archive(a);return x&&reject(()=>h.begin(a),"unavailable")});
check("foreign owner lease refused",()=>{const h=host(),j=host();h.init(a);j.init(a);const l=h.begin(a);j.begin(a);return reject(()=>j.bind(l,3),"lease")});
check("same book newer opening retires old",()=>{const {h,l}=fixture();const newer=h.begin(a);return reject(()=>h.bind(l,3),"lease")&&h.bind(newer,3).anchor.page===0});
check("cross-book open independent",()=>{const {h,l,s}=fixture();let q=h.begin(b);h.bind(q,3);return select(h,l,s.ticket,{...s.anchor,page:1}).anchor.page===1});
check("bind count only once",()=>{const {h,l}=fixture();return reject(()=>h.bind(l,4),"lease")});
check("archive recover before await rejects old",()=>{let h=host();h.init(a);const l=h.begin(a);h.archive(a);h.recover(a);return reject(()=>h.bind(l,3),"lease")});
check("failed manifest write leaves old lease",()=>{const {h,l,s}=fixture();const no=h.archive(a,false);return no===false&&select(h,l,s.ticket,{...s.anchor,page:1}).anchor.page===1});
check("published transition blocks reentrant open or manifest",()=>{const {h}=fixture();let ok=false;h.archive(a,true,()=>{ok=reject(()=>h.begin(a),"unavailable")&&reject(()=>h.recover(a),"busy")});return ok});
check("metadata change invalidates lease",()=>{const {h,l,s,k}=fixture();h.commit(v=>v.set(k,{...a,title:"new"}));return reject(()=>select(h,l,s.ticket,s.anchor),"unavailable")});
check("unrelated book mutation preserves lease",()=>{const {h,l,s}=fixture();h.archive(b);return select(h,l,s.ticket,{...s.anchor,page:1}).anchor.page===1});
check("both absent create fresh only via select",()=>{const {h,l,s,k}=fixture();return s.anchor.page===0&&!h.raw.has(k)&&reject(()=>present(h,l,s.ticket,s.anchor),"inconsistent")&&select(h,l,s.ticket,s.anchor).anchor.page===0});
check("primary-only raw refuses without repair",()=>{const h=host();h.init(a);let k=h.key(a),bytes=JSON.stringify(defaultRecord());h.raw.set(k,bytes);return reject(()=>h.bind(h.begin(a),3),"inconsistent")&&h.raw.get(k)===bytes&&!h.raw.has(k+".pdf-v1")});
check("sidecar-only raw refuses without repair",()=>{const h=host();h.init(a);let k=h.key(a),bytes=JSON.stringify(defaultAnchor());h.raw.set(k+".pdf-v1",bytes);return reject(()=>h.bind(h.begin(a),3),"inconsistent")&&!h.raw.has(k)&&h.raw.get(k+".pdf-v1")===bytes});
check("different pages refuse",()=>{const h=host();h.init(a);let k=h.key(a);h.raw.set(k,JSON.stringify(defaultRecord()));h.raw.set(k+".pdf-v1",JSON.stringify({...defaultAnchor(),page:1}));return reject(()=>h.bind(h.begin(a),3),"inconsistent")});
check("unknown or malformed anchor bytes retained",()=>{const h=host();h.init(a);let k=h.key(a),p=JSON.stringify(defaultRecord());h.raw.set(k,p);for(const x of ["{",JSON.stringify({...defaultAnchor(),future:1})]){h.raw.set(k+".pdf-v1",x);if(!reject(()=>h.bind(h.begin(a),3),"")||h.raw.get(k+".pdf-v1")!==x)return false}return h.raw.get(k)===p});
check("select applies page visit without losing notes and extracts",()=>{const {h,l,s,k}=fixture();let x=select(h,l,s.ticket,s.anchor);let p=JSON.parse(h.raw.get(k));p.notes[1]="new";p.extracts[0]="full";h.raw.set(k,JSON.stringify(p));let y=select(h,l,x.ticket,{...x.anchor,page:2});p=JSON.parse(h.raw.get(k));return y.anchor.page===2&&p.notes[1]==="new"&&p.extracts[0]==="full"&&p.seen.join(",")==="0,2"});
check("presentation changes only sidecar",()=>{const {h,l,s,k}=fixture();let x=select(h,l,s.ticket,s.anchor),p=h.raw.get(k);let y=present(h,l,x.ticket,{...x.anchor,reflow:true,points:24,line:2});return y.anchor.points===24&&h.raw.get(k)===p});
check("presentation cannot change page",()=>{const {h,l,s,k}=fixture();let x=select(h,l,s.ticket,s.anchor),before=[h.raw.get(k),h.raw.get(k+".pdf-v1")];return reject(()=>present(h,l,x.ticket,{...x.anchor,page:1}),"inconsistent")&&JSON.stringify(before)===JSON.stringify([h.raw.get(k),h.raw.get(k+".pdf-v1")])});
check("reject out of range page font line",()=>{const {h,l,s,k}=fixture();return [{...s.anchor,page:3},{...s.anchor,points:35},{...s.anchor,line:-1},{...s.anchor,line:4}].every(x=>reject(()=>select(h,l,s.ticket,x),"bounds"))&&!h.raw.has(k)});
check("sidecar same-byte ABA burns ticket",()=>{const {h,l,s,k}=fixture();let x=select(h,l,s.ticket,s.anchor),before=h.raw.get(k+".pdf-v1"),y=present(h,l,x.ticket,{...x.anchor,points:22}),z=present(h,l,y.ticket,x.anchor);return z.ticket.raw===before&&reject(()=>present(h,l,x.ticket,x.anchor),"ticket")});
check("cross-book ticket refused",()=>{const {h,l,s}=fixture();let q=h.begin(b),t=h.bind(q,3);return reject(()=>select(h,l,t.ticket,s.anchor),"ticket")});
check("changed raw sidecar rejects old ticket before primary",()=>{const {h,l,s,k}=fixture();let x=select(h,l,s.ticket,s.anchor),p=h.raw.get(k);h.raw.set(k+".pdf-v1",JSON.stringify({...x.anchor,points:26}));return reject(()=>select(h,l,x.ticket,{...x.anchor,page:1}),"ticket")&&h.raw.get(k)===p});
check("cancel before selection no write",()=>{const {h,l,s,k}=fixture();return reject(()=>select(h,l,s.ticket,s.anchor,{cancelBefore:true}),"cancelled")&&!h.raw.has(k)});
check("cancel after primary does not become cancellation",()=>{const {h,l,s}=fixture();return select(h,l,s.ticket,s.anchor,{cancelTail:true}).anchor.page===0});
check("presentation cancel immediately before tail no write",()=>{const {h,l,s,k}=fixture();let x=select(h,l,s.ticket,s.anchor),p=h.raw.get(k),q=h.raw.get(k+".pdf-v1");return present(h,l,x.ticket,{...x.anchor,points:22},{cancelTail:true})==="cancelledBeforeWrite"&&h.raw.get(k)===p&&h.raw.get(k+".pdf-v1")===q});
check("primary unconfirmed is uncertain no sidecar fabricated",()=>{const {h,l,s,k}=fixture();return select(h,l,s.ticket,{...s.anchor,page:1},{primaryUnconfirmed:true})==="reconciliationRequired"&&JSON.parse(h.raw.get(k)).page===1&&!h.raw.has(k+".pdf-v1")});
check("sidecar changed after primary uncertain not rollback",()=>{const {h,l,s,k}=fixture();let x=select(h,l,s.ticket,s.anchor);let y=select(h,l,x.ticket,{...x.anchor,page:1},{afterPrimary:()=>h.raw.set(k+".pdf-v1",JSON.stringify({...x.anchor,points:22}))});return y==="reconciliationRequired"&&JSON.parse(h.raw.get(k)).page===1&&JSON.parse(h.raw.get(k+".pdf-v1")).page===0});
check("sidecar set unconfirmed uncertain not rollback",()=>{const {h,l,s,k}=fixture();return select(h,l,s.ticket,{...s.anchor,page:1},{sidecarUnconfirmed:true})==="reconciliationRequired"&&JSON.parse(h.raw.get(k)).page===1&&h.raw.get(k+".pdf-v1")==="corrupt"});
check("end during primary commit cannot create sidecar",()=>{const {h,l,s,k}=fixture();let r=select(h,l,s.ticket,s.anchor,{afterPrimary:()=>h.end(l)});return r==="reconciliationRequired"&&h.raw.has(k)&&!h.raw.has(k+".pdf-v1")&&reject(()=>select(h,l,s.ticket,s.anchor),"lease")});
check("manifest reentry during primary blocked",()=>{const {h,l,s}=fixture();let blocked=false;let x=select(h,l,s.ticket,s.anchor,{afterPrimary:()=>{blocked=reject(()=>h.archive(a),"busy")}});return blocked&&x.anchor.page===0});
check("purge removes three records and reimport cannot revive old lease",()=>{const {h,l,s,k}=fixture();let x=select(h,l,s.ticket,s.anchor);h.raw.set(k+".paragraph","2");h.archive(a);h.purge(a);h.init(a);return ![k,k+".paragraph",k+".pdf-v1"].some(x=>h.raw.has(x))&&reject(()=>select(h,l,x.ticket,x.anchor),"lease")});
check("purge failure preserves existing bytes but invalidates lifetime",()=>{const {h,l,s,k}=fixture();let x=select(h,l,s.ticket,s.anchor),p=h.raw.get(k),q=h.raw.get(k+".pdf-v1");h.archive(a);const failed=h.purge(a,false);h.recover(a);return failed===false&&h.raw.get(k)===p&&h.raw.get(k+".pdf-v1")===q&&reject(()=>select(h,l,x.ticket,x.anchor),"lease")});
console.log(test);
if(test.some(([,ok])=>!ok))throw Error("synthetic model failures");
