// Review-only abstract controls; no filesystem, store, network or product imports.
// Baseline formal eb870345cc074c02c5c3305be98887577b780cc1.
// Stock ReadingRecord fd912b6e91bb853492c786a1d42407eb2593cd69,
// LibraryView 73ee907b5a7f391022f3b0da3a3c312057e6f882.
// Selected ReadingRecord de6001158fc53a3df21c48c02a679da86b7518d9,
// source recipe ec698d56f6ab064eff8a4d0a4081955183247297.
// Existing imported coordinator 78b345d7e025bdb0010907d0427edf6016e392ad;
// editor lifetime 54b77cb15b753560977a8d67c24ba0cc22bcb3cb.
// JS normalization/scalar count is fixture-only; not Swift grapheme/whitespace proof.
const old={text:"甲",important:false,quote:"原文 e\u0301",subject:null,evidenceTerms:["原文","e\u0301"],capturedRevision:"revision"};
const initial={page:3,bookmarks:[1],visited:[1,3],annotations:{"1":old,"3":{text:"其他",important:true,quote:"旁文"}}};
const stringify=JSON.stringify,clone=o=>JSON.parse(stringify(o));const opened=stringify(initial);
function transition(raw, expected, page, intent, {identity=true,source=true,strict=true,readback=true}={}){
  if(!identity||!source||!strict||raw!==expected)return{kind:"rejected",raw,writes:0};
  let rec=JSON.parse(raw),old=rec.annotations[String(page)];if(!old||rec.paragraphCount!=null)return{kind:"rejected",raw,writes:0};
  if(intent.kind==="save"){
    let text=intent.text.trim();if([...text].length>800||(!text&&!intent.important))return{kind:"rejected",raw,writes:0};
    if(text===old.text&&intent.important===old.important)return{kind:"unchanged",raw,writes:0};
    rec.annotations[String(page)]={...old,text,important:intent.important};
  }else if(intent.kind==="delete") delete rec.annotations[String(page)];else throw Error();
  let next=stringify(rec);return{kind:readback?"observedWrite":"reconciliationRequired",raw:next,writes:1};
}
let tests=[];
function check(name,fn){if(!fn())throw Error(name);tests.push(name)}
const save=(text,important=false)=>({kind:"save",text,important});
check("trim-only preserving raw",()=>{let x=transition(opened,opened,1,save(" 甲 "));return x.kind==="unchanged"&&x.raw===opened&&x.writes===0});
check("star-only preserve exact metadata and siblings",()=>{let x=transition(opened,opened,1,save("甲",true));let n=JSON.parse(x.raw),e=clone(initial);e.annotations[1].important=true;return x.kind==="observedWrite"&&x.raw===stringify(e)});
check("personal text edit preserve order and metadata",()=>{let x=transition(opened,opened,1,save("乙"));let e=clone(initial);e.annotations[1].text="乙";return x.raw===stringify(e)});
check("canonical equivalent is distinct byte mutation",()=>{let e=clone(initial);e.annotations[1].text="e\u0301";let r=stringify(e);let x=transition(r,r,1,save("\u00e9"));return x.writes===1&&JSON.parse(x.raw).annotations[1].text==="\u00e9"});
let changed=clone(initial);changed.annotations[1].subject="新";let fresh=stringify(changed);
for(let intent of [save("新"),{kind:"delete"}])check("stale "+intent.kind,()=>{let x=transition(fresh,opened,1,intent);return x.kind==="rejected"&&x.raw===fresh&&!x.writes});
check("explicit delete only",()=>{let x=transition(opened,opened,1,{kind:"delete"});let e=clone(initial);delete e.annotations[1];return x.raw===stringify(e)});
check("blank save not delete",()=>transition(opened,opened,1,save(" ")).writes===0);
check("overlong rejects",()=>transition(opened,opened,1,save("甲".repeat(801))).writes===0);
check("bad source and identity",()=>["identity","source","strict"].every(key=>transition(opened,opened,1,save("乙"),{[key]:false}).writes===0));
check("readback uncertainty is not no-write",()=>{let x=transition(opened,opened,1,save("乙"),{readback:false});return x.kind==="reconciliationRequired"&&x.writes===1});
console.log(JSON.stringify({tests,count:tests.length}));
