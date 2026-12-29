// Independent synthetic sidecar shape/pair model; NOT Swift, Codable, PDFKit,
// UserDefaults, a migration or evidence of actual persisted user data.
const reject = code => { throw Error(code) };
function utf8(s) {
  if (!s.isWellFormed()) reject("utf8");
  const bytes = [];
  for (const c of s) {
    const n = c.codePointAt(0);
    if (n < 0x80) bytes.push(n);
    else if (n < 0x800) bytes.push(0xc0 | n >> 6, 0x80 | n & 63);
    else if (n < 0x10000) bytes.push(0xe0 | n >> 12, 0x80 | n >> 6 & 63, 0x80 | n & 63);
    else bytes.push(0xf0 | n >> 18, 0x80 | n >> 12 & 63, 0x80 | n >> 6 & 63, 0x80 | n & 63);
  }
  return bytes;
}
function decode(bytes) {
  let i=0, result="";
  if (bytes.length > 16*1024) reject("limit");
  while (i < bytes.length) {
    const b=bytes[i++];
    let n, count, min;
    if (b<=0x7f) { n=b; count=0; min=0; }
    else if (b>=0xc2 && b<=0xdf) { n=b&31; count=1; min=0x80; }
    else if (b>=0xe0 && b<=0xef) { n=b&15; count=2; min=0x800; }
    else if (b>=0xf0 && b<=0xf4) { n=b&7; count=3; min=0x10000; }
    else reject("utf8");
    for (let j=0;j<count;j++) {
      const d=bytes[i++];
      if (!(d>=0x80 && d<=0xbf)) reject("utf8");
      n=n*64+(d&63);
    }
    if (n<min || n>0x10ffff || n>=0xd800 && n<=0xdfff) reject("utf8");
    result+=String.fromCodePoint(n);
  }
  return result;
}
function parseAnchor(input) {
  const s=typeof input==="string" ? decode(utf8(input)) :
    input instanceof Uint8Array ? decode([...input]) : reject("type");
  let i=0;
  const ws=()=>{while(i<s.length&&/[ \t\r\n]/.test(s[i]))i++};
  const require=c=>{if(s[i++]!==c)reject("grammar")};
  function key() {
    const start=i;
    require('"');
    let escape=false;
    while(i<s.length) {
      const c=s[i++];
      if(escape){escape=false;continue}
      if(c==="\\"){escape=true;continue}
      if(c==='"'){
        let name;
        try {name=JSON.parse(s.slice(start,i))} catch {reject("grammar")}
        if(!name.isWellFormed())reject("utf8");
        return name;
      }
    }
    reject("grammar");
  }
  function scalar() {
    for(const [token,value] of [["true",true],["false",false],["null",null]]) {
      if(s.startsWith(token,i)){i+=token.length;return value}
    }
    const m=s.slice(i).match(/^-?(?:0|[1-9][0-9]*)/);
    if(!m)reject("scalar");
    const token=m[0],n=BigInt(token);
    if(String(n)!==token||n<-(1n<<63n)||n>(1n<<63n)-1n)reject("integer");
    i+=token.length;
    return n;
  }
  ws();require("{");ws();
  const fields=new Map(), canonicalKeys=new Set();
  if(s[i]!=="}") {
    while(true) {
      ws();const name=key();
      if(fields.has(name)||canonicalKeys.has(name.normalize("NFC")))reject("duplicate");
      canonicalKeys.add(name.normalize("NFC"));
      ws();require(":");ws();
      fields.set(name,scalar());
      if(fields.size>4)reject("shape");
      ws();if(s[i]==="}")break;require(",");
    }
  }
  require("}");ws();if(i!==s.length)reject("trailing");
  if(!(fields.size===3||fields.size===4&&fields.has("line")) ||
       typeof fields.get("page")!=="bigint" ||
       typeof fields.get("reflow")!=="boolean" ||
       typeof fields.get("points")!=="bigint" ||
       fields.has("line")&&typeof fields.get("line")!=="bigint")reject("shape");
  return {page:fields.get("page"),reflow:fields.get("reflow"),
          points:fields.get("points"),line:fields.has("line")?fields.get("line"):undefined};
}
function validate(a,count,lineCount) {
  if(!Number.isSafeInteger(count)||count<=0||a.page<0n||a.page>=BigInt(count)||
     a.points<16n||a.points>34n||a.line!==undefined&&a.line<0n)reject("range");
  if(lineCount!==undefined&&(!Number.isSafeInteger(lineCount)||lineCount<0||
      a.line!==undefined&&a.line>=BigInt(lineCount)))reject("lineRange");
  return a;
}
// primary is a model token from an already validated strict primary snapshot;
// actual ReadingRecord JSON admission is outside this sidecar model.
function pair(primary, raw, count) {
  if(!Number.isSafeInteger(count)||count<=0)return "invalidCount";
  if(primary!==undefined&&(!Number.isSafeInteger(primary)||primary<0||primary>=count))return "invalidPrimary";
  let a;
  try {if(raw!==undefined)a=validate(parseAnchor(raw),count)} catch {return "invalidAnchor"}
  if(primary===undefined&&a===undefined)return "fresh";
  if(primary!==undefined&&a===undefined)return "primaryOnly";
  if(primary===undefined&&a!==undefined)return "sidecarOnly";
  return BigInt(primary)===a.page?"paired":"pageMismatch";
}
function strictOutput(anchor) {
  // Simulated prospective typed output, not JSONEncoder execution.
  const text=JSON.stringify(anchor);
  const a=parseAnchor(text);
  const expectedLine=anchor.line===undefined?undefined:BigInt(anchor.line);
  if(a.page!==BigInt(anchor.page)||a.points!==BigInt(anchor.points)||
     a.reflow!==anchor.reflow||a.line!==expectedLine)reject("roundtrip");
  return text;
}
const A='{"page":2,"reflow":false,"points":22}';
const B='{"page":1,"reflow":true,"points":26}';
const C='{"page":0,"reflow":true,"points":16}';
const results=[];
function check(name,fn){const ok=Boolean(fn());results.push([name,ok]);}
function refused(fn){try{fn();return false}catch{return true}}
function eq(a,p,r,f,line){return a.page===BigInt(p)&&a.reflow===r&&a.points===BigInt(f)&&a.line===(line===undefined?undefined:BigInt(line))}
function yes(name,raw,p,r,f,line){check(name,()=>eq(parseAnchor(raw),p,r,f,line))}
function no(name,raw){check(name,()=>refused(()=>parseAnchor(raw)))}
yes("public A synthetic anchor",A,2,false,22);
yes("public B synthetic anchor",B,1,true,26);
yes("public alternate synthetic anchor",C,0,true,16);
yes("optional line integer retained",'{"line":3,"points":25,"reflow":false,"page":1}',1,false,25,3);
yes("whitespace and order",' \n{ "points": 20, "page": 0, "reflow": true }\r\t',0,true,20);
yes("single escaped ASCII key",'{"\\u0070age":0,"reflow":false,"points":20}',0,false,20);
yes("literal integer lexical Int64 upper",'{"page":9223372036854775807,"reflow":false,"points":20}',9223372036854775807n,false,20);
no("duplicate exact page",'{"page":0,"page":1,"reflow":false,"points":20}');
no("duplicate escaped alias",'{"page":0,"\\u0070age":1,"reflow":false,"points":20}');
no("duplicate before shape even with extra line",'{"page":1,"reflow":false,"points":20,"line":0,"line":2}');
no("duplicate points last wins forbidden",'{"page":1,"reflow":false,"points":22,"points":20}');
no("nested unknown field",'{"page":1,"reflow":false,"points":20,"extra":{"x":2,"x":3}}');
no("fourth unknown field",'{"page":1,"reflow":false,"points":20,"extra":0}');
no("unknown canonically equivalent keys",'{"page":1,"reflow":false,"points":20,"é":0,"e\\u0301":1}');
no("supplementary escaped alias",'{"page":1,"reflow":false,"points":20,"😀":1,"\\uD83D\\uDE00":2}');
no("unpaired surrogate key",'{"page":1,"reflow":false,"points":20,"\\uD800":0}');
no("non-ASCII key lookalike",'{"pаge":1,"reflow":false,"points":20}');
no("missing page",'{"reflow":false,"points":20}');
no("missing reflow",'{"page":0,"points":20,"line":0}');
no("missing points",'{"page":0,"reflow":true,"line":0}');
no("integer as boolean",'{"page":true,"reflow":false,"points":20}');
no("bool as integer",'{"page":0,"reflow":1,"points":20}');
no("bool points",'{"page":0,"reflow":true,"points":false}');
no("bool line",'{"page":0,"reflow":true,"points":20,"line":true}');
no("explicit null line",'{"page":0,"reflow":false,"points":20,"line":null}');
no("null required",'{"page":null,"reflow":false,"points":20}');
no("string reflow",'{"page":0,"reflow":"false","points":20}');
no("decimal page",'{"page":1.0,"reflow":false,"points":20}');
no("exponent font",'{"page":0,"reflow":false,"points":2e1}');
no("leading zero",'{"page":01,"reflow":false,"points":20}');
no("negative zero line",'{"page":0,"reflow":true,"points":20,"line":-0}');
no("integer overflow",'{"page":9223372036854775808,"reflow":true,"points":20}');
no("integer underflow",'{"page":-9223372036854775809,"reflow":true,"points":20}');
no("malformed trailing",'{"page":0,"reflow":false,"points":20}true');
no("trailing comma",'{"page":0,"reflow":false,"points":20,}');
no("root array",'[0,false,20]');
no("wrong storage type",42);
no("UTF8 BOM",'\uFEFF'+A);
no("oversize",' '.repeat(16*1024)+A);
function badUTF8(bad){return new Uint8Array([...utf8('{"'),...bad,...utf8('":0,"page":0,"reflow":false,"points":20}')])}
no("raw invalid UTF8 overlong",badUTF8([0xc0,0xaf]));
no("raw invalid UTF8 surrogate",badUTF8([0xed,0xa0,0x80]));
no("raw invalid UTF8 above max",badUTF8([0xf4,0x90,0x80,0x80]));
no("raw invalid UTF8 truncated",new Uint8Array([0xf0,0x9f]));
check("public fixture A model pair",()=>pair(2,A,3)==="paired");
check("public fixture B model pair",()=>pair(1,B,2)==="paired");
check("all absent only fresh",()=>pair(undefined,undefined,3)==="fresh");
check("invalid count cannot be fresh",()=>pair(undefined,undefined,0)==="invalidCount");
check("valid primary alone requires decision",()=>pair(2,undefined,3)==="primaryOnly");
check("valid sidecar alone requires decision",()=>pair(undefined,B,3)==="sidecarOnly");
check("valid pages disagree requires decision",()=>pair(0,B,3)==="pageMismatch");
check("invalid primary precedes pair conflict",()=>pair("bad",B,3)==="invalidPrimary");
check("malformed sidecar alone not legacy",()=>pair(undefined,'{}',3)==="invalidAnchor");
check("wrong sidecar type not absent",()=>pair(0,false,3)==="invalidAnchor");
check("range invalid sidecar not mismatch",()=>pair(0,A,2)==="invalidAnchor");
check("negative page",()=>pair(0,'{"page":-1,"reflow":true,"points":20}',3)==="invalidAnchor");
check("points under range",()=>pair(0,'{"page":0,"reflow":true,"points":15}',3)==="invalidAnchor");
check("points over range",()=>pair(0,'{"page":0,"reflow":true,"points":35}',3)==="invalidAnchor");
check("negative line",()=>pair(0,'{"page":0,"reflow":true,"points":20,"line":-1}',3)==="invalidAnchor");
check("known line count bounds",()=>refused(()=>validate(parseAnchor('{"page":0,"reflow":false,"points":20,"line":2}'),3,2)));
check("fixed mode prior retained line allowed",()=>eq(validate(parseAnchor('{"page":0,"reflow":false,"points":20,"line":1}'),3,2),0,false,20,1));
check("reflow preference with no text and nil line allowed",()=>eq(validate(parseAnchor('{"page":0,"reflow":true,"points":20}'),3,0),0,true,20));
check("odd size retained within existing range",()=>pair(0,'{"page":0,"reflow":false,"points":21}',3)==="paired");
check("prospective output admitted no-line",()=>strictOutput({page:2,reflow:false,points:22})===A);
check("prospective output admitted with line",()=>eq(parseAnchor(strictOutput({page:1,reflow:true,points:26,line:1})),1,true,26,1));
check("prospective wrong type rejected before any simulated mutation",()=>{let writes=0;const fail=refused(()=>{strictOutput({page:1,reflow:true,points:26,line:null});writes++});return fail&&writes===0});
check("read-only conflict leaves both model inputs intact",()=>{let state={primary:0,raw:B},snapshot=JSON.stringify(state);return pair(state.primary,state.raw,3)==="pageMismatch"&&JSON.stringify(state)===snapshot});
check("read-only invalid keeps bytes",()=>{let state={primary:0,raw:'{"page":1,"page":0,"reflow":false,"points":20}'},snapshot=JSON.stringify(state);return pair(state.primary,state.raw,3)==="invalidAnchor"&&JSON.stringify(state)===snapshot});
const failed=results.filter(x=>!x[1]);
if(failed.length)throw Error(JSON.stringify(failed));
console.log(results.length+" independent synthetic lexical/shape/pair controls passed; no Swift/native.");
