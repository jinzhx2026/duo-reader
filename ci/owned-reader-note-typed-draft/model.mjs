// Independent abstract schedules. It does not run Swift, Foundation, hashing,
// actor scheduling, UI, UserDefaults or actual storage.
const clone = x => JSON.parse(JSON.stringify(x));
const equal = (a,b) => JSON.stringify(a) === JSON.stringify(b);
const rev = "import-1:digest";
let serial = 0;
const next = () => ++serial;
const old = (quote, revision, subject=null, extra={}) => ({
  text:"old",important:false,quote,subject,evidenceTerms:null,capturedRevision:revision,...extra
});
function book(rows=["原文 river","other row"]){
  return {rows, actual:clone(rows), live:true, lease:next(), progress:next(),
    page:0, gen:next(), record:{page:0,paragraphCount:rows.length,seen:[0],
      bookmarks:[1],extracts:{},notes:{1:old("other row",rev,"other")}},
    sidecar:0,pending:null,dwell:next(),writes:0, uncertain:false};
}
function currentSource(b,s){return b.live && equal(b.actual,b.rows) && equal(s.row,b.rows[s.i])}
function version(b){return {gen:b.gen,raw:JSON.stringify(b.record),page:b.sidecar,progress:b.progress}}
function same(b,s){return b.live && b.lease===s.lease && b.pending?.id===s.id && equal(version(b),s.ver)}
function begin(b,i){
  if(!b.live||b.page!==b.sidecar||!b.rows[i])return null;
  const s={id:next(),lease:b.lease,i,row:b.rows[i],ver:version(b),ready:false,spent:false};
  b.dwell=null; b.pending=s; return s;
}
function finishBegin(b,s){if(!same(b,s)||!currentSource(b,s)) return false; s.ready=true;return true}
function retire(b,s){if(b.pending?.id===s.id&&b.lease===s.lease)b.pending=null}
function submit(b,s,intent){
  if(!same(b,s)||!s.ready||s.spent)return null;
  s.ready=false;s.spent=true;
  return {s,intent:clone(intent)};
}
function external(b,fn){fn(b.record);b.gen=next()}
function changeProgress(b,i){b.page=i;b.sidecar=i;b.record.page=i;b.gen=next();b.progress=next();b.pending=null}
function currentNote(n,row){return n?.quote===row&&n.capturedRevision===rev}
function save(text,important=false){return {kind:"save",text,important}}
const del={kind:"delete"};
// Model independently represents the stock capture's relevant provenance
// effects: recent extract eligibility and note issuance; no actual NLTagger.
function capture(r,i,row,text,important,n){
  const before=r.extracts[i];
  const short=[...row].length<=240;
  const verified=short&&(!before||before.capturedRevision===rev)?rev:null;
  const excerpt=[...row].slice(0,240).join("");
  const retained=verified!==null&&before?.capturedRevision===verified&&before?.dwellRevision===verified&&before?.text===row;
  r.extracts[i]={text:excerpt,capturedRevision:verified,dwellRevision:retained?verified:null};
  r.notes[i]={text,important,quote:row,subject:n?n.subject:"derived",
    evidenceTerms:["derived"],capturedRevision:n?n.capturedRevision:rev};
}
function apply(b,p,opts={}){
  if(!p)return "conflict";
  const{s,intent}=p;
  if(opts.cancelBefore){retire(b,s);return "cancelled"}
  if(!same(b,s)||!currentSource(b,s)){retire(b,s);return "conflict"}
  let r=clone(b.record), n=r.notes[s.i];
  if(intent.kind==="delete"){
    if(!n){retire(b,s);return "conflict"}
    delete r.notes[s.i];
  }else{
    let text=intent.text.trim();
    if((!text&&!intent.important)||[...text].length>800){retire(b,s);return "rejected"}
    if(n&&!currentNote(n,s.row))r.notes[s.i]={...n,text,important:intent.important};
    else capture(r,s.i,s.row,text,intent.important,n);
  }
  b.record=r; b.gen=next(); b.writes++;
  const written=version(b);
  if(opts.unconfirmed){b.live=false;b.pending=null;return "uncertain"}
  if(opts.after)opts.after(b);
  if(!same(b,{...s,ver:written})||!currentSource(b,s)){
    // An old completion must not retire an already superseded reader lease.
    if(b.lease===s.lease){b.live=false;b.pending=null}
    return "uncertain"
  }
  retire(b,s);
  return "committed"; // cancelAfter intentionally doesn't become no-write
}
function opened(b,i=0){let s=begin(b,i);if(!s||!finishBegin(b,s))throw Error("fixture incomplete");return s}
function newer(b){b.lease=next();b.progress=next();b.pending=null;b.live=true}
function host(){return {request:null,active:null,held:null,settlement:null,oldNotice:false}}
function hostBegin(h,id){if(h.request||h.held||h.settlement)return false;h.request=id;return true}
function hostOpen(h,id){if(h.request!==id||h.held||h.settlement)return false;h.held={id,draft:"draft",retired:false,pending:false};h.active=id;h.request=null;return true}
function hostDismiss(h,id){if(h.active!==id)return false;h.active=null;h.held.retired=true;return true}
function recover(h){if(h.active||!h.held)return false;h.active=h.held.id;return true}
function hostSettle(h,id,outcome){if(h.held?.id!==id||h.settlement)return false;h.settlement={id,outcome};if(outcome==="committed"&&h.active===null)h.held=null;return true}
function refresh(h,id){if(h.settlement?.id!==id)return false;h.settlement=null;return true}
function hostClose(h,id){if(h.active!==id||h.held?.id!==id)return false;h.active=null;h.held=null;return true}
function run(){
 const ok=[];
 function t(name,fn){let value=false;try{value=fn()}catch(e){throw Error(name+": "+e.message)}if(!value)throw Error(name);ok.push([name,true])}
 t("fresh full note, original short extract, unchanged unrelated data",()=>{let b=book(),r=clone(b.record),s=opened(b);return apply(b,submit(b,s,save("new")))==="committed"&&b.record.notes[0].capturedRevision===rev&&b.record.notes[0].quote===b.rows[0]&&b.record.extracts[0].capturedRevision===rev&&b.record.extracts[0].dwellRevision===null&&equal(b.record.notes[1],r.notes[1])&&equal(b.record.seen,r.seen)&&equal(b.record.bookmarks,r.bookmarks)&&b.record.page===r.page&&b.sidecar===r.page})
 t("long paragraph full note proof without short-extract proof",()=>{let b=book(["a".repeat(300),"other row"]),s=opened(b);return apply(b,submit(b,s,save("note")))==="committed"&&b.record.notes[0].quote.length===300&&b.record.notes[0].capturedRevision===rev&&b.record.extracts[0].text.length===240&&b.record.extracts[0].capturedRevision===null})
 t("fresh note never re-certifies legacy excerpt",()=>{let b=book();b.record.extracts[0]={text:b.rows[0],capturedRevision:null,dwellRevision:null};let s=opened(b);return apply(b,submit(b,s,save("fresh")))==="committed"&&b.record.notes[0].capturedRevision===rev&&b.record.extracts[0].capturedRevision===null})
 t("valid existing whole note stock capture retains nil subject",()=>{let b=book();b.record.notes[0]=old(b.rows[0],rev,null);let s=opened(b);return apply(b,submit(b,s,save("edited",true)))==="committed"&&b.record.notes[0].subject===null&&b.record.notes[0].capturedRevision===rev&&b.record.extracts[0].capturedRevision===rev})
 t("valid current dwell retained by stock reader capture",()=>{let b=book();b.record.notes[0]=old(b.rows[0],rev,"river");b.record.extracts[0]={text:b.rows[0],capturedRevision:rev,dwellRevision:rev};let s=opened(b);return apply(b,submit(b,s,save("saved")))==="committed"&&b.record.extracts[0].dwellRevision===rev})
 t("legacy full-byte match with nil revision stays private",()=>{let b=book();let n=old(b.rows[0],null,null,{evidenceTerms:["x"]});b.record.notes[0]=n;let s=opened(b);return apply(b,submit(b,s,save("edited",true)))==="committed"&&equal(b.record.notes[0],{...n,text:"edited",important:true})&&equal(b.record.extracts,{})})
 t("partial legacy quote and old revision bytes preserved",()=>{let b=book();let n=old("river","old-revision","legacy",{evidenceTerms:["river","other"]});b.record.notes[0]=n;b.record.extracts[0]={text:"old extract",capturedRevision:null,dwellRevision:null};let ext=clone(b.record.extracts),s=opened(b);return apply(b,submit(b,s,save("personal")))==="committed"&&equal(b.record.notes[0],{...n,text:"personal"})&&equal(ext,b.record.extracts)})
 t("canonically equivalent but byte-distinct legacy quote not promoted",()=>{let b=book(["é","other row"]);let n=old("e\u0301",rev,null);b.record.notes[0]=n;let s=opened(b);return apply(b,submit(b,s,save("edit")))==="committed"&&b.record.notes[0].quote===n.quote&&equal(b.record.extracts,{})})
 t("explicit delete valid note-only creates no extract",()=>{let b=book();b.record.notes[0]=old(b.rows[0],rev);let s=opened(b);return apply(b,submit(b,s,del))==="committed"&&!b.record.notes[0]&&equal(b.record.extracts,{})})
 t("explicit delete legacy note preserves independent exact dwell",()=>{let b=book();b.record.notes[0]=old("old",null);b.record.extracts[0]={text:b.rows[0],capturedRevision:rev,dwellRevision:rev};let q=clone(b.record.extracts),s=opened(b);return apply(b,submit(b,s,del))==="committed"&&equal(q,b.record.extracts)&&!b.record.notes[0]})
 t("delete absent does not write/create",()=>{let b=book(),s=opened(b);return apply(b,submit(b,s,del))==="conflict"&&b.writes===0})
 t("empty unimportant save is not delete",()=>{let b=book();b.record.notes[0]=old(b.rows[0],rev);let r=clone(b.record),s=opened(b);return apply(b,submit(b,s,save(" ")))==="rejected"&&equal(r,b.record)&&!b.writes})
 t("important-only explicit save",()=>{let b=book(),s=opened(b);return apply(b,submit(b,s,save(" ",true)))==="committed"&&b.record.notes[0].important&&b.record.notes[0].text===""})
 t("overlength input refused not truncated",()=>{let b=book(),s=opened(b);return apply(b,submit(b,s,save("x".repeat(801))))==="rejected"&&!b.writes})
 t("typed reader may annotate another actual visible row without page change",()=>{let b=book(["row0","row1","row2"]),s=opened(b,2);return apply(b,submit(b,s,save("second")))==="committed"&&b.record.notes[2].quote==="row2"&&b.page===0&&b.record.page===0&&b.sidecar===0&&equal(b.record.seen,[0])})
 t("invalid row refused before ticket",()=>{let b=book();return begin(b,17)===null})
 t("strict pair mismatch refuses initial note",()=>{let b=book();b.sidecar=1;return begin(b,0)===null})
 t("begin rehash rejects changed actual bytes",()=>{let b=book(),s=begin(b,0);b.actual[0]="mutated";return !finishBegin(b,s)&&!b.writes})
 t("begin same raw ABA rejects new generation",()=>{let b=book(),s=begin(b,0),raw=JSON.stringify(b.record);external(b,r=>r.page=1);external(b,r=>r.page=0);return JSON.stringify(b.record)===raw&&!finishBegin(b,s)})
 t("new lease during begin rejects stale opening",()=>{let b=book(),s=begin(b,0);newer(b);return !finishBegin(b,s)})
 t("new note opening supersedes old reservation",()=>{let b=book(),s=opened(b),n=opened(b);retire(b,s);return b.pending===n&&submit(b,s,save("old"))===null})
 t("begin invalidates actual pending dwell token",()=>{let b=book();return b.dwell!==null&&!!begin(b,0)&&b.dwell===null})
 t("spent ticket cannot submit twice",()=>{let b=book(),s=opened(b),p=submit(b,s,save("a"));return !!p&&submit(b,s,save("b"))===null})
 t("cancel before write consumes ticket",()=>{let b=book(),s=opened(b),p=submit(b,s,save("a"));return apply(b,p,{cancelBefore:true})==="cancelled"&&!b.writes&&submit(b,s,save("again"))===null})
 t("old snapshot after exact newer note save cannot replace it",()=>{let b=book(),s=opened(b),p=submit(b,s,save("stale"));external(b,r=>r.notes[0]=old(b.rows[0],rev,null,{text:"newer"}));return apply(b,p)==="conflict"&&b.record.notes[0].text==="newer"&&!b.writes})
 t("stale editor never recreates externally deleted note",()=>{let b=book();b.record.notes[0]=old(b.rows[0],rev);let s=opened(b),p=submit(b,s,save("stale"));external(b,r=>delete r.notes[0]);return apply(b,p)==="conflict"&&!b.record.notes[0]})
 t("same raw ABA while second source check suspended rejects",()=>{let b=book(),s=opened(b),p=submit(b,s,save("x"));let raw=JSON.stringify(b.record);external(b,r=>r.page=1);external(b,r=>r.page=0);return JSON.stringify(b.record)===raw&&apply(b,p)==="conflict"&&!b.writes})
 t("changed actual source at save rejects",()=>{let b=book(),s=opened(b),p=submit(b,s,save("x"));b.actual[0]="changed";return apply(b,p)==="conflict"&&!b.writes})
 t("real same-page progress burns ticket",()=>{let b=book(),s=opened(b),p=submit(b,s,save("x"));changeProgress(b,0);return apply(b,p)==="conflict"&&!b.writes})
 t("expired archive/open cannot write",()=>{let b=book(),s=opened(b),p=submit(b,s,save("x"));b.live=false;newer(b);return apply(b,p)==="conflict"&&!b.writes})
 t("postcommit cancellation never relabels success",()=>{let b=book(),s=opened(b);return apply(b,submit(b,s,save("x")),{cancelAfter:true})==="committed"&&b.record.notes[0].text==="x"})
 t("write unconfirmed is uncertain and no rollback",()=>{let b=book(),s=opened(b);return apply(b,submit(b,s,save("x")),{unconfirmed:true})==="uncertain"&&b.record.notes[0].text==="x"&&!b.live&&b.writes===1})
 t("postcommit source lost reports uncertain, not no-write",()=>{let b=book(),s=opened(b);return apply(b,submit(b,s,save("x")),{after:b=>b.actual[0]="different"})==="uncertain"&&b.record.notes[0].text==="x"&&b.writes===1})
 t("postcommit version changed requires reconciliation",()=>{let b=book(),s=opened(b);return apply(b,submit(b,s,save("x")),{after:b=>external(b,r=>r.notes[0].text="newer")})==="uncertain"&&b.record.notes[0].text==="newer"})
 t("old postcommit settlement must not retire a newer lease",()=>{let b=book(),s=opened(b);return apply(b,submit(b,s,save("x")),{after:newer})==="uncertain"&&b.live&&b.lease!==s.lease})
 t("host stale preparation never presents another request",()=>{let h=host();hostBegin(h,"a");h.request=null;hostBegin(h,"b");return !hostOpen(h,"a")&&hostOpen(h,"b")})
 t("host system dismissal retains exact draft, no new ticket",()=>{let h=host();hostBegin(h,"a");hostOpen(h,"a");return hostDismiss(h,"a")&&h.held.draft==="draft"&&h.held.retired&&!hostBegin(h,"b")&&recover(h)&&h.active==="a"})
 t("host hidden rejected settlement retains draft",()=>{let h=host();hostBegin(h,"a");hostOpen(h,"a");hostDismiss(h,"a");return hostSettle(h,"a","rejected")&&refresh(h,"a")&&!!h.held&&recover(h)&&!hostBegin(h,"b")})
 t("host hidden committed settlement frees only after refresh",()=>{let h=host();hostBegin(h,"a");hostOpen(h,"a");hostDismiss(h,"a");return hostSettle(h,"a","committed")&&!h.held&&!hostBegin(h,"b")&&refresh(h,"a")&&hostBegin(h,"b")})
 t("host uncertain retains until explicit discard",()=>{let h=host();hostBegin(h,"a");hostOpen(h,"a");hostDismiss(h,"a");hostSettle(h,"a","uncertain");refresh(h,"a");return recover(h)&&!hostClose(h,"wrong")&&hostClose(h,"a")&&hostBegin(h,"b")})
 t("host old closure cannot close new active sheet",()=>{let h=host();hostBegin(h,"a");hostOpen(h,"a");hostClose(h,"a");hostBegin(h,"b");hostOpen(h,"b");return !hostClose(h,"a")&&!hostSettle(h,"a","committed")&&h.active==="b"})
 t("host pending settlement cannot be silently skipped",()=>{let h=host();hostBegin(h,"a");hostOpen(h,"a");hostSettle(h,"a","committed");hostClose(h,"a");return !hostBegin(h,"b")&&!refresh(h,"bad")&&refresh(h,"a")&&hostBegin(h,"b")})
 return ok;
}
const results=run();
console.log(JSON.stringify(results));
