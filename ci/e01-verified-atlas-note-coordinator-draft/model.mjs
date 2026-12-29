// Independent synthetic transaction schedule model, not Swift or UserDefaults.
const EQ=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const clone=x=>JSON.parse(JSON.stringify(x));
const full="灯塔照着远处。河道绕过村庄。", nfd="e\u0301";
const key="owned."+"a".repeat(64), rev="import-1:"+"a".repeat(64), key2="owned."+"b".repeat(64), rev2="import-1:"+"b".repeat(64);
const makeExtract=(row=full,r=rev,dwell=rev)=>({index:1,text:row,capturedRevision:r,dwellRevision:dwell});
const makeNote=(over={})=>({text:"旧",important:false,quote:full,subject:null,capturedRevision:rev,evidenceTerms:["灯塔"],...over});
function record(over={}){return {paragraphCount:3,page:2,seen:[0],extracts:[makeExtract()],notes:{2:{text:"别段",important:true,quote:"另一段",subject:null,capturedRevision:rev}},bookmarks:[2],flowPoints:23,flowPosition:"anchor",passageBookmarks:["p"],...over};}
function book(k=key,r=rev,rec=record(),rows=["开头",full,"另一段"]){return {key:k,rev:r,rows,raw:JSON.stringify(rec),life:1,mutation:1,live:true,sourceOK:true,readable:true,ticket:null,ready:null};}
let serial=0;
class Coordinator{
  constructor(b=book()){this.books=new Map([[b.key,b]]);this.storeRev=1;this.owner={};this.writes=0;}
  version(b){return {life:b.life,mutation:b.mutation,raw:b.raw};}
  readRecord(b){if(!b.live||!b.readable||typeof b.raw!=="string")return null;let r;try{r=JSON.parse(b.raw)}catch{return null;}if(!Number.isInteger(r.paragraphCount)||r.paragraphCount<=0||new Set(r.extracts.map(e=>e.index)).size!==r.extracts.length)return null;return r;}
  mutate(b,change){let r=this.readRecord(b);if(!r)throw Error("invalid");change(r);b.raw=JSON.stringify(r);b.mutation++;this.writes++;}
  membershipABA(b){b.live=false;b.life++;b.ticket=b.ready=null;this.storeRev++;b.live=true;b.life++;this.storeRev++;}
  current(t,b){return t.owner===this.owner&&b.ticket===t.id&&b.key===t.key;}
  retire(t){const b=this.books.get(t.key);if(b&&this.current(t,b)){b.ticket=b.ready=null;}}
  independent(b,r,i){return r.extracts.some(e=>e.index===i&&e.text===b.rows[i]&&e.capturedRevision===b.rev&&(r.seen.includes(i)||e.dwellRevision===b.rev));}
  source(b,i,subject){
    const r=this.readRecord(b);if(!r||!b.sourceOK||r.paragraphCount!==b.rows.length||!r.seen.length||!b.rows[i])return null;
    const row=b.rows[i],old=r.notes[i]??null;
    const oldVerified=old!==null&&old.quote===row&&old.capturedRevision===b.rev;
    const admitted=this.independent(b,r,i)||(oldVerified&&r.seen.includes(i));
    if(!admitted)return null;
    const terms=["灯塔","河道"].filter(term=>row.includes(term));
    if(subject!==null&&!terms.includes(subject))return null;
    if(old!==null){
      if(!oldVerified||(!old.important&&!old.text))return null;
      return {i,row,revision:b.rev,old:clone(old),subject:old.subject};
    }
    if(!this.independent(b,r,i))return null;
    return {i,row,revision:b.rev,old:null,subject};
  }
  begin(k=key,i=1,subject=null,hooks={}){
    const b=this.books.get(k),r=b&&this.readRecord(b);if(!b||!r)return null;
    const start=this.version(b),epoch=this.storeRev,t={owner:this.owner,key:k,id:++serial};
    b.ready=null;b.ticket=t.id;
    const first=this.source(b,i,subject);hooks.duringFirst?.(this,b,t);
    if(hooks.cancel||!this.current(t,b)||epoch!==this.storeRev||!EQ(start,this.version(b))||!first){this.retire(t);return null;}
    b.ready={t,start,epoch,first,subject};
    return {ticket:t,fullRow:first.row,subject:first.subject,initial:first.old};
  }
  submit(t,intent,opts={}){
    let b=this.books.get(t.key);if(!b||!this.current(t,b)||b.ready?.t.id!==t.id)return "conflict";
    const state=b.ready;b.ready=null;
    let result;
    const finish=x=>(this.retire(t),x);
    if(opts.cancelBefore)return finish("cancelled");
    if(intent.kind==="save"){
      let content=intent.text.trim();if(content.length>800||(!content&&!intent.important))return finish("unavailable");intent={...intent,text:content};
    }else if(intent.kind!=="delete"||state.first.old===null)return finish("conflict");
    const current=()=>this.current(t,b)&&state.epoch===this.storeRev&&EQ(state.start,this.version(b));
    if(!current())return finish("conflict");
    const second=this.source(b,state.first.i,state.subject);opts.duringSecond?.(this,b,t);
    if(opts.cancelVerify)return finish("cancelled");
    if(!current())return finish("conflict");
    if(!second)return finish("unavailable");if(!EQ(second,state.first))return finish("conflict");
    if(opts.cancelBeforeSet)return finish("cancelled");
    const i=second.i;
    this.mutate(b,r=>{
      if(intent.kind==="delete")delete r.notes[i];
      else r.notes[i]={text:intent.text,important:intent.important,quote:second.row,subject:second.subject,capturedRevision:second.revision,evidenceTerms:second.old?.evidenceTerms??null};
    });
    const written=this.version(b);
    if(opts.unconfirmed)return finish("reconcile");
    opts.afterCommit?.(this,b,t);
    // The post-commit path ignores submitting-task cancellation, but may
    // honestly require reconciliation rather than claim success.
    if(opts.reloadFail||!b.live||!b.sourceOK||state.epoch!==this.storeRev||!EQ(written,this.version(b)))return finish("reconcile");
    const now=this.readRecord(b);
    if(!now||b.rows[i]!==second.row||b.rev!==second.revision)return finish("reconcile");
    if(intent.kind==="delete"){if(now.notes[i]!==undefined)return finish("reconcile");}
    else if(!this.source(b,i,state.subject))return finish("reconcile");
    result="committed";
    return finish(result);
  }
}
const save=(text="新",important=false)=>({kind:"save",text,important}),del={kind:"delete"};
const cWith=(r=record(),rows)=>new Coordinator(book(key,rev,r,rows));
const test=[];
const run=(name,fn)=>{let ok=false;try{ok=!!fn();}catch(e){console.error(name,e)}test.push([name,ok]);};
const fresh=(c,subject=null)=>c.begin(key,1,subject);
const edit=(over={})=>cWith(record({notes:{1:makeNote(over),2:makeNote({text:"别段",quote:"另一段"})}}));
const noWrite=(c,f)=>{const b=c.books.get(key),before=b.raw,w=c.writes;return f()&&before===b.raw&&w===c.writes;};
run("fresh full independent dwell, explicit topic preserved",()=>{let c=cWith(),t=fresh(c,"灯塔");return t.fullRow===full&&c.submit(t.ticket,save())==="committed"&&JSON.parse(c.books.get(key).raw).notes[1].subject==="灯塔";});
run("fresh full independent seen without dwell",()=>{let c=cWith(record({seen:[0,1],extracts:[makeExtract(full,rev,null)]}));return !!fresh(c);});
run("fresh unvisited and no dwell refused",()=>!fresh(cWith(record({extracts:[makeExtract(full,rev,null)]}))));
run("fresh no committed visit refused",()=>!fresh(cWith(record({seen:[]}))));
run("fresh stale extract refused",()=>!fresh(cWith(record({extracts:[makeExtract(full,"old",rev)]}))));
run("fresh partial quote refused",()=>!fresh(cWith(record({extracts:[makeExtract("灯塔",rev,rev)]}))));
run("duplicate extract indices refused before write",()=>!fresh(cWith(record({extracts:[makeExtract(),makeExtract()]}))));
run("canonical equivalent but byte-distinct source refused",()=>!fresh(cWith(record({extracts:[makeExtract("é",rev,rev)]}),["开头",nfd,"另一段"])));
run("unadmitted requested literal subject refused",()=>!fresh(cWith(record({extracts:[makeExtract(full+"苹果。")]}),["开头",full+"苹果。","另一段"]),"苹果"));
run("legacy note not treated as absent despite valid extract",()=>!fresh(edit({capturedRevision:null})));
run("legacy partial old quote not recertified",()=>!fresh(edit({quote:"灯塔"})));
run("old nil subject preserved despite requested valid topic",()=>{let c=edit(),t=fresh(c,"河道");return t.subject===null&&c.submit(t.ticket,save())==="committed"&&JSON.parse(c.books.get(key).raw).notes[1].subject===null;});
run("old stored invalid-ranking subject preserved not retargeted",()=>{let c=edit({subject:"旧主题"}),t=fresh(c,"灯塔");return t.subject==="旧主题"&&c.submit(t.ticket,save())==="committed"&&JSON.parse(c.books.get(key).raw).notes[1].subject==="旧主题";});
run("important-only is explicit save not delete",()=>{let c=cWith(),t=fresh(c);return c.submit(t.ticket,save(" ",true))==="committed"&&JSON.parse(c.books.get(key).raw).notes[1].important;});
run("empty unimportant save fails without write",()=>{let c=edit(),t=fresh(c);return noWrite(c,()=>c.submit(t.ticket,save(" "))==="unavailable");});
run("overlong intent rejected not truncated",()=>{let c=edit(),t=fresh(c);return noWrite(c,()=>c.submit(t.ticket,save("a".repeat(801)))==="unavailable");});
run("delete fresh missing note rejected",()=>{let c=cWith(),t=fresh(c);return noWrite(c,()=>c.submit(t.ticket,del)==="conflict");});
run("delete existing preserves independent extract and seen",()=>{let c=edit(),b=c.books.get(key),old=JSON.parse(b.raw),t=fresh(c);if(c.submit(t.ticket,del)!=="committed")return false;delete old.notes[1];return EQ(JSON.parse(b.raw),old);});
run("note-only last admitted row can disappear and confirm",()=>{let c=cWith(record({seen:[1],extracts:[],notes:{1:makeNote()}})),t=fresh(c);return !!t&&c.submit(t.ticket,del)==="committed"&&!c.source(c.books.get(key),1,null);});
run("save preserves progress side fields and all other notes",()=>{let c=edit(),b=c.books.get(key),old=JSON.parse(b.raw),t=fresh(c);if(c.submit(t.ticket,save())!=="committed")return false;const after=JSON.parse(b.raw);old.notes[1]=after.notes[1];return EQ(old,after);});
run("begin source suspension detects same-byte ABA",()=>{let c=cWith(),b=c.books.get(key);return !c.begin(key,1,null,{duringFirst:(m)=>{const a=b.raw;m.mutate(b,r=>r.page=1);m.mutate(b,r=>r.page=2);if(b.raw!==a)throw Error("not ABA");}});});
run("submit checks same-byte ABA despite original raw",()=>{let c=cWith(),b=c.books.get(key),t=fresh(c),raw=b.raw;c.mutate(b,r=>r.page=1);c.mutate(b,r=>r.page=2);return b.raw===raw&&noWrite(c,()=>c.submit(t.ticket,save())==="conflict");});
run("archive and recover ABA invalidates opening",()=>{let c=cWith(),t=fresh(c);c.membershipABA(c.books.get(key));return noWrite(c,()=>c.submit(t.ticket,save())==="conflict");});
run("new same-book opening retires old only",()=>{let c=cWith(),a=fresh(c),b=fresh(c);return noWrite(c,()=>c.submit(a.ticket,save())==="conflict")&&c.submit(b.ticket,save())==="committed";});
run("old sheet end cannot retire new opening",()=>{let c=cWith(),a=fresh(c),b=fresh(c);c.retire(a.ticket);return c.submit(b.ticket,save())==="committed";});
run("foreign owner ticket rejected",()=>{let c=cWith(),t=fresh(c),x=cWith();return noWrite(x,()=>x.submit(t.ticket,save())==="conflict");});
run("single-use ticket consumed before second await",()=>{let c=cWith(),t=fresh(c),second;const first=c.submit(t.ticket,save(),{duringSecond:(m)=>{second=m.submit(t.ticket,save("forged"));}});return second==="conflict"&&first==="committed"&&c.writes===1;});
run("retirement during second source keeps draft/no write",()=>{let c=cWith(),t=fresh(c);return noWrite(c,()=>c.submit(t.ticket,save(),{duringSecond:m=>m.retire(t.ticket)})==="conflict");});
run("new begin during second verification rejects old",()=>{let c=cWith(),t=fresh(c),next;return noWrite(c,()=>c.submit(t.ticket,save(),{duringSecond:m=>{next=fresh(m);}})==="conflict")&&c.submit(next.ticket,save())==="committed";});
run("source unavailable on second independent read",()=>{let c=cWith(),t=fresh(c);c.books.get(key).sourceOK=false;return noWrite(c,()=>c.submit(t.ticket,save())==="unavailable");});
run("record mutation during second read prevents stale edit",()=>{let c=cWith(),b=c.books.get(key),t=fresh(c);return c.submit(t.ticket,save(),{duringSecond:m=>m.mutate(b,r=>r.notes[1]=makeNote({text:"并发编辑"}))})==="conflict"&&JSON.parse(b.raw).notes[1].text==="并发编辑"&&c.writes===1;});
run("other book writer does not invalidate primary version",()=>{let c=cWith(),other=book(key2,rev2);c.books.set(key2,other);let t=fresh(c);c.mutate(other,r=>r.page=1);const raw=other.raw;return c.submit(t.ticket,save())==="committed"&&other.raw===raw;});
run("cancel before submission is no write and consumes ticket",()=>{let c=cWith(),t=fresh(c);return noWrite(c,()=>c.submit(t.ticket,save(),{cancelBefore:true})==="cancelled"&&c.submit(t.ticket,save())==="conflict");});
run("cancel during verification no write",()=>{let c=cWith(),t=fresh(c);return noWrite(c,()=>c.submit(t.ticket,save(),{cancelVerify:true})==="cancelled");});
run("cancel immediately before set no write",()=>{let c=cWith(),t=fresh(c);return noWrite(c,()=>c.submit(t.ticket,save(),{cancelBeforeSet:true})==="cancelled");});
run("post-commit submit cancellation still committed on reload",()=>{let c=cWith(),t=fresh(c);return c.submit(t.ticket,save(),{cancelAfterCommit:true})==="committed"&&c.writes===1;});
run("post-commit reload failure honest uncertain result",()=>{let c=cWith(),t=fresh(c);return c.submit(t.ticket,save(),{reloadFail:true,cancelAfterCommit:true})==="reconcile"&&c.writes===1&&c.submit(t.ticket,save())==="conflict";});
run("unconfirmed set never reported no write or retry",()=>{let c=cWith(),t=fresh(c);return c.submit(t.ticket,save(),{unconfirmed:true})==="reconcile"&&c.writes===1;});
run("post-commit same-byte coordinated ABA needs reconciliation",()=>{let c=cWith(),t=fresh(c),b=c.books.get(key);return c.submit(t.ticket,save(),{afterCommit:m=>{const bytes=b.raw;m.mutate(b,r=>r.page=1);m.mutate(b,r=>r.page=2);if(b.raw!==bytes)throw Error("not ABA");}})==="reconcile";});
run("source loss after commit is reconciliation not cancellation",()=>{let c=cWith(),t=fresh(c);return c.submit(t.ticket,save(),{afterCommit:(m,b)=>{b.sourceOK=false;}})==="reconcile"&&c.writes===1;});
run("corrupt data is not reset",()=>{let c=cWith(),b=c.books.get(key);b.raw="{broken";return noWrite(c,()=>!fresh(c));});
run("wrong type is not absent",()=>{let c=cWith(),b=c.books.get(key);b.raw=7;return noWrite(c,()=>!fresh(c));});
run("fresh dwell revision mismatch without seen refused",()=>!fresh(cWith(record({extracts:[makeExtract(full,rev,"other")]}))));
run("note-only full long row is not truncated on edit or delete",()=>{let row=full+"长".repeat(260),c=cWith(record({seen:[1],extracts:[],notes:{1:makeNote({quote:row})}}),["开头",row,"另一段"]),t=fresh(c);if(t.fullRow!==row||c.submit(t.ticket,save())!=="committed")return false;let second=fresh(c);return second.fullRow===row&&c.submit(second.ticket,del)==="committed"&&!c.source(c.books.get(key),1,null);});
run("same-book supersession during first source rejects older",()=>{let c=cWith(),newer;const older=c.begin(key,1,null,{duringFirst:m=>{newer=fresh(m);}});return older===null&&c.submit(newer.ticket,save())==="committed";});
run("changed full source on second read never rewrites note",()=>{let c=edit(),t=fresh(c);c.books.get(key).rows[1]="改写";return noWrite(c,()=>c.submit(t.ticket,save())==="unavailable");});
run("new editor after commit is not retired by old completion",()=>{let c=cWith(),t=fresh(c),next;let result=c.submit(t.ticket,save(),{afterCommit:m=>{next=fresh(m);}});return result==="committed"&&c.submit(next.ticket,save("二次"))==="committed";});
console.log(test);if(test.some(([,ok])=>!ok))throw Error("synthetic schedule failures");
