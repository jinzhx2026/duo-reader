// Independent synthetic state machine; NOT a Swift/UserDefaults implementation.
let serial = 0;
const token = () => ++serial;
const clone = x => JSON.parse(JSON.stringify(x));
const error = s => { throw Error(s); };
const eq = (a,b) => JSON.stringify(a) === JSON.stringify(b);
class State {
    constructor() { this.owner=token(); this.live=new Map(); this.records=new Map(); this.sidecars=new Map(); this.openings=new Map(); this.generations=new Map(); }
    install(key,format="txt"){this.live.set(key,{format,title:key});}
    archive(key){this.live.delete(key);this.openings.delete(key);this.generations.set(key,token());}
    recover(key,format="txt"){this.install(key,format);this.openings.delete(key);this.generations.set(key,token());}
    purge(key){this.archive(key);this.records.delete(key);this.sidecars.delete(key);}
    begin(key) {
        let b=this.live.get(key);
        if(!b||!["txt","epub","docx"].includes(b.format))error("unavailable");
        let lease={owner:this.owner,key,opening:token(),book:clone(b)};
        this.openings.set(key,{lease,source:null,mutation:token(),pending:null});
        return clone(lease);
    }
    get(lease) {
        let o=this.openings.get(lease.key);
        if(!o||!eq(o.lease,lease)||!eq(this.live.get(lease.key),lease.book))error("lease");
        return o;
    }
    end(lease){try{this.get(lease);this.openings.delete(lease.key)}catch{}}
    pair(o,count){
        const hasRecord=this.records.has(o.lease.key),hasSide=this.sidecars.has(o.lease.key);
        if(hasRecord!==hasSide)error("pair");
        if(!hasRecord)return {record:{page:0,paragraphCount:null,seen:[],notes:{},extracts:[],bookmarks:[]},raw:null};
        const record=clone(this.records.get(o.lease.key)),side=this.sidecars.get(o.lease.key);
        if(!record||record.corrupt)error("record");
        if(side?.kind!=="int"||!Number.isSafeInteger(side.value)||side.value<0||side.value>=count||
           record.page!==side.value||record.paragraphCount!==count)error("pair");
        return {record,raw:side.value};
    }
    state(o,p){return {record:clone(p.record),paragraph:p.raw??0,progress:{owner:this.owner,key:o.lease.key,opening:o.lease.opening,mutation:o.mutation,raw:p.raw}};}
    require(o,p,t){if(!eq(this.state(o,p).progress,t))error("ticket");}
    bind(lease,source,{hash=true,afterHash=()=>{}}={}){
        let o=this.get(lease);if(o.source||!source.length)error("source");
        afterHash();if(!hash)error("source");
        o=this.get(lease);if(o.source)error("lease");
        const p=this.pair(o,source.length);o.source=clone(source);return this.state(o,p);
    }
    select(lease,t,page,{cancel=false,afterPrimary=()=>{},unconfirmed=false,sidecarFail=false}={}){
        if(cancel)error("cancel");
        let o=this.get(lease);if(!o.source||!Number.isInteger(page)||page<0||page>=o.source.length)error("page");
        let p=this.pair(o,o.source.length);this.require(o,p,t);
        let updated=p.record;updated.page=page;updated.paragraphCount=o.source.length;if(!updated.seen.length)updated.seen=[page];
        this.records.set(lease.key,clone(updated));this.generations.set(lease.key,token());
        const uncertain=()=>{this.end(lease);return "reconciliation"};
        if(unconfirmed)return uncertain();
        afterPrimary();
        try {
            const now=this.get(lease);
            const raw=this.sidecars.has(lease.key)?this.sidecars.get(lease.key):null;
            if(now.mutation!==o.mutation||!eq(raw,p.raw===null?null:{kind:"int",value:p.raw})||!eq(this.records.get(lease.key),updated))return uncertain();
            now.mutation=token();now.pending=null;
            if(sidecarFail)return uncertain();
            this.sidecars.set(lease.key,{kind:"int",value:page});
            return this.state(now,this.pair(now,now.source.length));
        } catch{return uncertain();}
    }
    edit(key,page,note){let r=this.records.get(key);if(note===null)delete r.notes[page];else r.notes[page]=note;this.generations.set(key,token());}
    beginDwell(lease,t,index,now=0){
        let o=this.get(lease),p=this.pair(o,o.source.length);this.require(o,p,t);if(p.raw!==index)error("position");
        let ticket={lease:clone(lease),progress:clone(t),index,nonce:token(),ready:now+1400};o.pending=ticket.nonce;return ticket;
    }
    cancelDwell(t){try{let o=this.get(t.lease);if(o.pending===t.nonce)o.pending=null}catch{}}
    dwell(t){let o=this.get(t.lease),p=this.pair(o,o.source.length);if(o.pending!==t.nonce)error("nonce");this.require(o,p,t.progress);if(p.raw!==t.index)error("position");return {o,p};}
    verify(t,{now=1400,hash=true,afterHash=()=>{}}={}){
        let {o}=this.dwell(t);if(now<t.ready)error("time");
        let row=o.source[t.index];afterHash();if(!hash)error("source");
        if(this.dwell(t).o.source[t.index]!==row)error("source");
        return {ticket:clone(t),excerpt:Array.from(row).slice(0,240).join(""),full:row};
    }
    commit(proof,{now=1400,cancel=false,unconfirmed=false}={}){
        if(cancel)error("cancel");
        let t=proof.ticket,{o,p}=this.dwell(t);
        let row=o.source[t.index],excerpt=Array.from(row).slice(0,240).join("");
        if(now<t.ready||proof.excerpt!==excerpt||proof.full!==row)error("proof");
        this.cancelDwell(t);
        let existing=p.record.extracts.find(x=>x.index===t.index),valid=excerpt===row&&(!existing||existing.capturedRevision==="current");
        p.record.extracts=p.record.extracts.filter(x=>x.index!==t.index);
        p.record.extracts.push({index:t.index,text:excerpt,capturedRevision:valid?"current":null,dwellRevision:valid?"current":null});
        this.records.set(t.lease.key,clone(p.record));this.generations.set(t.lease.key,token());
        if(unconfirmed){this.end(t.lease);return "reconciliation";}
        return this.state(o,this.pair(o,o.source.length));
    }
}
const cases=[];
function check(name,fn){try{cases.push([name,!!fn()]);}catch(e){cases.push([name,false,String(e)]);}}
const refuses=(f,why)=>{try{f();return false;}catch(e){return e.message===why}};
const rows=["灯塔照着远处。河道绕过村庄。","二","三"];
function fixture(format="txt",page=0){let s=new State();s.install("b",format);let l=s.begin("b"),v=s.bind(l,rows);let p=s.select(l,v.progress,page);return {s,l,p};}
check("fresh absent pair selects real page",()=>{let {p}=fixture("txt",2);return p.paragraph===2&&eq(p.record.seen,[2]);});
check("EPUB keeps original paragraph indices",()=>fixture("epub",1).p.record.paragraphCount===3);
check("DOCX keeps reflow-only paragraph indices",()=>fixture("docx",1).p.paragraph===1);
check("PDF not admitted by text wrapper",()=>{let s=new State();s.install("b","pdf");return refuses(()=>s.begin("b"),"unavailable");});
check("prepared source hash fails before bind",()=>{let s=new State();s.install("b");let l=s.begin("b");return refuses(()=>s.bind(l,rows,{hash:false}),"source")&&!s.records.has("b");});
check("open A superseded during await cannot revive",()=>{let s=new State();s.install("b");let a=s.begin("b");return refuses(()=>s.bind(a,rows,{afterHash:()=>s.begin("b")}),"lease");});
check("archive/recover during source await revokes exact lease",()=>{let s=new State();s.install("b");let l=s.begin("b");return refuses(()=>s.bind(l,rows,{afterHash:()=>{s.archive("b");s.recover("b")}}),"lease");});
check("same opening binds once",()=>{let {s,l}=fixture();return refuses(()=>s.bind(l,rows),"source");});
check("primary-only fails without repair",()=>{let {s,l}=fixture();s.end(l);s.sidecars.delete("b");let a=s.begin("b");return refuses(()=>s.bind(a,rows),"pair")&&s.records.has("b")&&!s.sidecars.has("b");});
check("sidecar-only fails without repair",()=>{let {s,l}=fixture();s.end(l);s.records.delete("b");let a=s.begin("b");return refuses(()=>s.bind(a,rows),"pair")&&s.sidecars.has("b")&&!s.records.has("b");});
for(let kind of ["bool","float","string","data"])check(kind+" sidecar not coerced",()=>{let {s,l}=fixture();s.end(l);s.sidecars.set("b",{kind,value:0});let a=s.begin("b");return refuses(()=>s.bind(a,rows),"pair")&&s.sidecars.get("b").kind===kind;});
check("stored out of range fails not clamped",()=>{let {s,l}=fixture();s.end(l);s.sidecars.set("b",{kind:"int",value:99});let a=s.begin("b");return refuses(()=>s.bind(a,rows),"pair");});
check("mismatching primary and sidecar fail",()=>{let {s,l}=fixture();s.end(l);s.sidecars.set("b",{kind:"int",value:1});return refuses(()=>s.bind(s.begin("b"),rows),"pair");});
check("wrong paragraph count not silently repaired",()=>{let {s,l}=fixture();s.end(l);s.records.get("b").paragraphCount=9;return refuses(()=>s.bind(s.begin("b"),rows),"pair");});
check("corrupt primary retained",()=>{let {s,l}=fixture();s.end(l);s.records.set("b",{corrupt:true});return refuses(()=>s.bind(s.begin("b"),rows),"record")&&s.records.get("b").corrupt;});
check("typed progress rebase preserves independently edited note",()=>{let {s,l,p}=fixture();s.edit("b",0,"new");let next=s.select(l,p.progress,2);return next.record.notes[0]==="new"&&eq(next.record.seen,[0]);});
check("typed progress preserves deletion",()=>{let {s,l,p}=fixture();s.edit("b",0,"old");s.edit("b",0,null);return !Object.hasOwn(s.select(l,p.progress,1).record.notes,0);});
check("progress A-B-A does not revive old ticket",()=>{let {s,l,p}=fixture();let a=s.select(l,p.progress,1);let b=s.select(l,a.progress,0);return b.paragraph===0&&refuses(()=>s.select(l,p.progress,2),"ticket");});
check("same page saved burns generation",()=>{let {s,l,p}=fixture();s.select(l,p.progress,0);return refuses(()=>s.select(l,p.progress,0),"ticket");});
check("foreign book ticket cannot authorize page",()=>{let {s,l,p}=fixture();s.install("c");let c=s.begin("c"),a=s.bind(c,rows);return refuses(()=>s.select(l,a.progress,1),"ticket");});
check("foreign owner lease rejected",()=>{let {s,l}=fixture(),other=new State();other.install("b");other.begin("b");return refuses(()=>other.get(l),"lease");});
check("precommit cancellation no writes",()=>{let {s,l,p}=fixture();let old=clone(s.records.get("b"));return refuses(()=>s.select(l,p.progress,2,{cancel:true}),"cancel")&&eq(old,s.records.get("b"));});
check("after primary unconfirmed retires, sidecar stays old",()=>{let {s,l,p}=fixture();return s.select(l,p.progress,2,{unconfirmed:true})==="reconciliation"&&s.records.get("b").page===2&&s.sidecars.get("b").value===0&&refuses(()=>s.get(l),"lease");});
check("sidecar write failure is uncertainty",()=>{let {s,l,p}=fixture();return s.select(l,p.progress,1,{sidecarFail:true})==="reconciliation"&&s.records.get("b").page===1&&s.sidecars.get("b").value===0;});
check("end after primary prevents sidecar recreation",()=>{let {s,l,p}=fixture();return s.select(l,p.progress,1,{afterPrimary:()=>s.end(l)})==="reconciliation"&&s.sidecars.get("b").value===0;});
check("purge/recover after primary does not recreate data",()=>{let {s,l,p}=fixture();return s.select(l,p.progress,1,{afterPrimary:()=>{s.purge("b");s.recover("b")}})==="reconciliation"&&!s.records.has("b")&&!s.sidecars.has("b");});
check("dwell needs actual current page",()=>{let {s,l,p}=fixture();return refuses(()=>s.beginDwell(l,p.progress,1),"position");});
check("dwell minimum 1400",()=>{let {s,l,p}=fixture();let d=s.beginDwell(l,p.progress,0);return refuses(()=>s.verify(d,{now:1399}),"time");});
check("dwell stale hash refuses no capture",()=>{let {s,l,p}=fixture();let d=s.beginDwell(l,p.progress,0);return refuses(()=>s.verify(d,{hash:false}),"source")&&s.records.get("b").extracts.length===0;});
check("dwell progress ABA invalidates old nonce",()=>{let {s,l,p}=fixture();let d=s.beginDwell(l,p.progress,0),a=s.select(l,p.progress,1),b=s.select(l,a.progress,0);return b.paragraph===0&&refuses(()=>s.verify(d),"nonce");});
check("dwell nonce replacement cancels old only",()=>{let {s,l,p}=fixture();let a=s.beginDwell(l,p.progress,0),b=s.beginDwell(l,p.progress,0);s.cancelDwell(a);return refuses(()=>s.verify(a),"nonce")&&s.verify(b).excerpt===rows[0];});
check("dwell archive recovery during hash refuses",()=>{let {s,l,p}=fixture();let d=s.beginDwell(l,p.progress,0);return refuses(()=>s.verify(d,{afterHash:()=>{s.archive("b");s.recover("b")}}),"lease");});
check("dwell verifies exact full short quote and sidecar unchanged",()=>{let {s,l,p}=fixture();let d=s.beginDwell(l,p.progress,0),v=s.verify(d),n=s.commit(v);return n.record.extracts[0].text===rows[0]&&n.record.extracts[0].dwellRevision==="current"&&s.sidecars.get("b").value===0&&eq(n.progress,p.progress);});
check("dwell rebase preserves later notes",()=>{let {s,l,p}=fixture();let d=s.beginDwell(l,p.progress,0),v=s.verify(d);s.edit("b",0,"new");return s.commit(v).record.notes[0]==="new";});
check("dwell rebase preserves later deletion",()=>{let {s,l,p}=fixture();s.edit("b",0,"old");let d=s.beginDwell(l,p.progress,0),v=s.verify(d);s.edit("b",0,null);return !Object.hasOwn(s.commit(v).record.notes,0);});
check("legacy existing extract never recertified",()=>{let {s,l,p}=fixture();s.records.get("b").extracts=[{index:0,text:rows[0],capturedRevision:null}];let d=s.beginDwell(l,p.progress,0);return s.commit(s.verify(d)).record.extracts[0].capturedRevision===null;});
check("long paragraph truncated without provenance",()=>{let s=new State();s.install("b");let l=s.begin("b");let source=["字".repeat(241)],v=s.bind(l,source),p=s.select(l,v.progress,0),d=s.beginDwell(l,p.progress,0);let n=s.commit(s.verify(d));return n.record.extracts[0].text.length===240&&n.record.extracts[0].dwellRevision===null;});
check("single-use verified proof cannot be repeated",()=>{let {s,l,p}=fixture();let d=s.beginDwell(l,p.progress,0),v=s.verify(d);s.commit(v);return refuses(()=>s.commit(v),"nonce");});
check("tampered quote denied",()=>{let {s,l,p}=fixture(),d=s.beginDwell(l,p.progress,0),v=s.verify(d);v.excerpt="灯塔";return refuses(()=>s.commit(v),"proof");});
check("canceled dwell does not mutate",()=>{let {s,l,p}=fixture(),d=s.beginDwell(l,p.progress,0),v=s.verify(d);return refuses(()=>s.commit(v,{cancel:true}),"cancel")&&s.records.get("b").extracts.length===0;});
check("uncertain dwell result retires without rollback",()=>{let {s,l,p}=fixture(),d=s.beginDwell(l,p.progress,0),v=s.verify(d);return s.commit(v,{unconfirmed:true})==="reconciliation"&&s.records.get("b").extracts.length===1&&refuses(()=>s.get(l),"lease");});
check("stale close from superseded opening leaves new lease",()=>{let {s,l}=fixture(),newer=s.begin("b");s.end(l);return eq(s.get(newer).lease,newer);});
console.log(cases);if(cases.some(([,ok])=>!ok))throw Error("failed synthetic text wrapper controls");
