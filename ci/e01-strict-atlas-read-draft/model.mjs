const fail = (name) => { throw new Error(name); };
const utf8 = (s) => Array.from(encodeURIComponent(s).matchAll(/%([0-9A-F]{2})|([^%])/g),
    m => m[1] ? parseInt(m[1], 16) : m[2].charCodeAt(0));
const decodeBytes = (bytes) => {
    try { return decodeURIComponent(bytes.map(b => "%" + b.toString(16).padStart(2, "0")).join("")); }
    catch { fail("malformed"); }
};
const exactString = s => {
    for (let n = 0; n < s.length; n++) {
        const c = s.charCodeAt(n);
        if (c >= 0xd800 && c <= 0xdbff) {
            const next = s.charCodeAt(++n);
            if (!(next >= 0xdc00 && next <= 0xdfff)) fail("malformed");
        } else if (c >= 0xdc00 && c <= 0xdfff) fail("malformed");
    }
    return s;
};

function parse(raw) {
    let p = 0, remaining = 2_000_000;
    const space = () => { while (p < raw.length && /[ \t\r\n]/.test(raw[p])) p++; };
    const eat = token => raw.startsWith(token, p) ? (p += token.length, true) : false;
    const require = token => { if (!eat(token)) fail("malformed"); };
    function quoted() {
        const start = p;
        require('"');
        while (p < raw.length) {
            const c = raw[p++];
            if (c === '"') {
                let decoded;
                try { decoded = JSON.parse(raw.slice(start, p)); }
                catch { fail("malformed"); }
                return exactString(decoded);
            }
            if (c === "\\") {
                if (p >= raw.length) fail("malformed");
                p++;
            }
        }
        fail("malformed");
    }
    function object(depth) {
        require("{"); space();
        const members = new Map(), normalized = new Set();
        if (eat("}")) return ["o", []];
        while (true) {
            space();
            const key = quoted();
            if (members.has(key)) fail("duplicateMember");
            if (normalized.has(key.normalize("NFC"))) fail("ambiguousMember");
            normalized.add(key.normalize("NFC"));
            space(); require(":");
            members.set(key, value(depth + 1));
            space();
            if (eat("}")) return ["o", [...members].sort(([a],[b]) => a < b ? -1 : a > b ? 1 : 0)];
            require(",");
        }
    }
    function array(depth) {
        require("["); space();
        const items = [];
        if (eat("]")) return ["a", items];
        while (true) {
            items.push(value(depth + 1)); space();
            if (eat("]")) return ["a", items];
            require(",");
        }
    }
    function value(depth) {
        if (depth > 32 || --remaining < 0) fail("resourceLimit");
        space();
        if (raw[p] === "{") return object(depth);
        if (raw[p] === "[") return array(depth);
        if (raw[p] === '"') return ["s", quoted()];
        if (eat("true")) return ["b", true];
        if (eat("false")) return ["b", false];
        if (eat("null")) return ["n"];
        if (raw[p] === "-" || /^[0-9]$/.test(raw[p] || "")) {
            const match = /^-?(?:0|[1-9][0-9]*)/.exec(raw.slice(p));
            if (!match) fail("malformed");
            const token = match[0];
            p += token.length;
            if (/^[0-9.eE]$/.test(raw[p] || "")) fail("unsupportedInteger");
            const integer = BigInt(token);
            if (integer < -(1n << 63n) || integer > (1n << 63n)-1n ||
                integer.toString() !== token) fail("unsupportedInteger");
            return ["i", token];
        }
        fail("malformed");
    }
    const root = value(0); space();
    if (p !== raw.length) fail("malformed");
    if (root[0] !== "o") fail("schemaMismatch");
    return root;
}
// Independent model of the exact existing source-shaped schema; lexical
// parser above is inherited from the project's prior independent model.
// Legacy optional null normalization is performed by recursive known-schema
// projection, unlike candidate Swift's explicit per-location preprocessing.
const annotation = {req:{text:"s",important:"b",quote:"s"},opt:{subject:"s",evidenceTerms:["array","s"],capturedRevision:"s"}};
const extract = {req:{index:"i",text:"s",terms:["array","s"]},opt:{capturedRevision:"s",dwellRevision:"s"}};
const passage = {req:{edition:"s",chapter:"s",revision:"s",offset:"i",quote:"s",before:"s",after:"s"},opt:{}};
const record = {req:{page:"i",bookmarks:["set","i"]},opt:{
 continuous:"b",flowPosition:"s",flowPoints:"i",paragraphCount:"i",extracts:["array",extract],
 savedPassages:["array",passage],visited:["set","i"],annotations:["dict",annotation]
}};
function inspect(raw, allowLegacyNulls) {
 let used = false;
 const before = parse(raw);
 function validate(node,schema,path) {
   if (typeof schema === "string") {
     if (node[0] !== schema) fail("wrong type");
     if(path === "/flowPosition") {
       // Model only canonical base64 spelling (actual Data codec is an unrun Swift check).
       if(!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}[AEIMQUYcgkosw048]=|[A-Za-z0-9+/][AQgw]==)?$/.test(node[1])) fail("base64");
     }
     return node;
   }
   if (Array.isArray(schema)) {
     const [kind, item] = schema;
     if (kind === "dict") {
       if(node[0] !== "o") fail("dict");
       for(const [key,val] of node[1]) {
         if(!/^-?(0|[1-9][0-9]*)$/.test(key)) fail("alias");
         const n=BigInt(key);
         if(n.toString()!==key || n< -(1n<<63n)||n>(1n<<63n)-1n)fail("alias");
         validate(val,item,path+"/"+key);
       }
       return node;
     }
     if(node[0]!=="a")fail("array");
     for(const val of node[1])validate(val,item,path+"/[]");
     if(kind==="set"&&new Set(node[1].map(x=>x[1])).size!==node[1].length)fail("duplicate set");
     return node;
   }
   if(node[0]!=="o")fail("object");
   const m=new Map(node[1]);
   for(const k of Object.keys(schema.req))if(!m.has(k))fail("required");
   for(const [k,v] of m) {
     if(Object.hasOwn(schema.req,k))validate(v,schema.req[k],path+"/"+k);
     else if(Object.hasOwn(schema.opt,k)) {
       if(v[0]==="n") {
         if(!allowLegacyNulls)fail("optional null");
         used=true;
       } else validate(v,schema.opt[k],path+"/"+k);
     } else fail("unknown");
   }
   return node;
 }
 validate(before,record,"");
 const annotations=new Map(before[1]).get("annotations");
 const notes=annotations?.[0]==="o" ? [...annotations[1]].sort((a,b)=>BigInt(a[0])<BigInt(b[0])?-1:BigInt(a[0])>BigInt(b[0])?1:0).map(([,val])=>{
    const m=new Map(val[1]);return [m.get("text")[1],m.get("important")[1]];
 }):[];
 return {notes,used};
}
const auth = raw => {try {inspect(raw,false);return "strict"} catch {return "refused"}};
const privateOnly = raw => { try {const v=inspect(raw,true);return [v.used?"legacy":"strict",v.notes]} catch {return ["unavailable",[]]} };
const fixtures=[];
const base={page:0,bookmarks:[]};
const note={text:"个人e\u0301😀",important:true,quote:"河湾"};
const old={...base,annotations:{"0":note}};
const noteResult=[["个人e\u0301😀",true]];
const add=(name,raw,expected,notes=[])=>fixtures.push({name,raw:typeof raw==="string"?raw:JSON.stringify(raw),expected,notes});
add("empty",base,"strict");
add("legacy omitted optional fields",old,"strict",noteResult);
add("strict full verified", {...old,visited:[0],paragraphCount:1,annotations:{"0":{...note,subject:"河湾",evidenceTerms:["河湾"],capturedRevision:"import-1:"+"a".repeat(64)}}},"strict",noteResult);
add("two note exact numeric order",{...base,annotations:{"20":{...note,text:"later"},"-1":{...note,text:"private without source"}}},"strict",[["private without source",true],["later",true]]);
add("escaped text exact", '{"page":0,"bookmarks":[],"annotations":{"0":{"text":"个人e\\u0301\\ud83d\\ude00","important":true,"quote":"河湾"}}}',"strict",noteResult);
for(const field of Object.keys(record.opt)) add("root optional null "+field,{...old,[field]:null},"legacy",field==="annotations"?[]:noteResult);
for(const field of Object.keys(annotation.opt))add("note optional null "+field,{...old,annotations:{"0":{...note,[field]:null}}},"legacy",noteResult);
for(const field of Object.keys(extract.opt))add("extract optional null "+field,{...old,extracts:[{index:0,text:"河湾",terms:["河湾"],[field]:null}]},"legacy",noteResult);
add("combined optional nulls",{...old,flowPosition:null,visited:null,annotations:{"0":{...note,subject:null,evidenceTerms:null,capturedRevision:null}},extracts:[{index:0,text:"河湾",terms:[],capturedRevision:null,dwellRevision:null}]},"legacy",noteResult);
add("known flow data",{...old,flowPosition:"Zg=="},"strict",noteResult);
add("unknown root null",{...old,unknown:null},"unavailable");
add("unknown note null",{...old,annotations:{"0":{...note,unknown:null}}},"unavailable");
add("unknown extract null",{...old,extracts:[{index:0,text:"河湾",terms:[],unknown:null}]},"unavailable");
add("unknown passage null",{...old,savedPassages:[{edition:"e",chapter:"c",revision:"r",offset:1,quote:"q",before:"b",after:"a",unknown:null}]},"unavailable");
for(const key of Object.keys(record.req))add("required root null "+key,{...old,[key]:null},"unavailable");
for(const key of Object.keys(annotation.req))add("required note null "+key,{...old,annotations:{"0":{...note,[key]:null}}},"unavailable");
for(const key of Object.keys(extract.req))add("required extract null "+key,{...old,extracts:[{index:0,text:"河湾",terms:[],[key]:null}]},"unavailable");
add("bad flow data",{...old,flowPosition:"!"},"unavailable");
add("duplicate annotation map key",'{"page":0,"bookmarks":[],"annotations":{"0":{"text":"a","important":true,"quote":"q"},"\\u0030":{"text":"b","important":true,"quote":"q"}}}',"unavailable");
add("duplicate field escaped",'{"page":0,"bookmarks":[],"annotations":{"0":{"text":"a","\\u0074ext":"b","important":true,"quote":"q"}}}',"unavailable");
add("duplicate optional null",'{"page":0,"bookmarks":[],"continuous":null,"\\u0063ontinuous":null}',"unavailable");
add("unknown equivalent Unicode members",'{"page":0,"bookmarks":[],"e\\u0301":null,"é":null}',"unavailable");
add("annotation typed alias",{...base,annotations:{"00":note}},"unavailable");
add("annotation noncanonical negative zero",{...base,annotations:{"-0":note}},"unavailable");
add("annotation overflow",{...base,annotations:{"9223372036854775808":note}},"unavailable");
add("duplicate bookmarks",{...old,bookmarks:[1,1]},"unavailable");
add("duplicate visited",{...old,visited:[0,0]},"unavailable");
add("bool as Int",{...old,page:true},"unavailable");
add("Int as Bool",{...old,annotations:{"0":{...note,important:1}}},"unavailable");
add("fraction integer",'{"page":0.0,"bookmarks":[]}',"unavailable");
add("exponent integer",'{"page":0e0,"bookmarks":[]}',"unavailable");
add("negative zero integer",'{"page":-0,"bookmarks":[]}',"unavailable");
add("lone surrogate",'{"page":0,"bookmarks":[],"annotations":{"0":{"text":"\\ud800","important":true,"quote":"q"}}}',"unavailable");
add("numeric string",{...old,page:"0"},"unavailable");
add("annotation null value",{...base,annotations:{"0":null}},"unavailable");
add("array annotation shape",{...base,annotations:[note]},"unavailable");
add("nested null list item",{...old,annotations:{"0":{...note,evidenceTerms:[null]}}},"unavailable");
add("extra bytes",'{"page":0,"bookmarks":[]}{}',"unavailable");

const failures=[];
for(const f of fixtures) {
 const actual=privateOnly(f.raw);
 if(JSON.stringify(actual)!==JSON.stringify([f.expected,f.notes]))failures.push([f.name,actual,[f.expected,f.notes]]);
 const expectedStrict=f.expected==="strict"?"strict":"refused";
 if(auth(f.raw)!==expectedStrict)failures.push([f.name,"strict",auth(f.raw),expectedStrict]);
}
// Separate graph gate abstraction: strict data is necessary, but not proof;
// independent dwell row survives stale/partial/private note; legacy private
// compatibility cannot create graph evidence; unknown cannot be counted empty.
function graph(raw,current,sourceOK,epochOK,memberOK,bytesSame) {
 if(!epochOK||!memberOK||!bytesSame)return "discardSnapshot";
 const [status,notes]=privateOnly(raw);
 if(status==="unavailable")return "unavailable";
 if(status==="legacy")return ["legacyPrivate",notes.length];
 const value=JSON.parse(raw);
 const exact=(a,b)=>a===b;
 const extraction=value.extracts?.some(x=>x.index===0&&x.dwellRevision==="r"&&x.capturedRevision==="r"&&exact(x.text,current));
 const existing=value.annotations?.["0"];
 const full=existing?.capturedRevision==="r"&&exact(existing.quote,current);
 if(!sourceOK||value.paragraphCount!==1||!value.visited?.length||!(extraction||full))return ["privateOnly",notes.length];
 return ["canonical",full?1:0,full?notes.length-1:notes.length];
}
const graphRecord=(n)=>JSON.stringify({...base,paragraphCount:1,visited:[0],extracts:[{index:0,text:"河湾e\u0301",terms:["河湾"],capturedRevision:"r",dwellRevision:"r"}],annotations:{"0":n}});
const graphCases=[
 ["verified full",graphRecord({...note,quote:"河湾e\u0301",capturedRevision:"r"}),"河湾e\u0301",true,true,true,true,["canonical",1,0]],
 ["partial private coexists",graphRecord({...note,quote:"河湾",capturedRevision:"r"}),"河湾e\u0301",true,true,true,true,["canonical",0,1]],
 ["NFC mismatch preserves other canonical evidence",graphRecord({...note,quote:"河湾é",capturedRevision:"r"}),"河湾e\u0301",true,true,true,true,["canonical",0,1]],
 ["unversioned private coexists",graphRecord(note),"河湾e\u0301",true,true,true,true,["canonical",0,1]],
 ["source cannot be reopened",graphRecord(note),"河湾e\u0301",false,true,true,true,["privateOnly",1]],
 ["record exact Data mismatch",graphRecord(note),"河湾e\u0301",true,true,true,false,"discardSnapshot"],
 ["epoch mismatch",graphRecord(note),"河湾e\u0301",true,false,true,true,"discardSnapshot"],
 ["membership mismatch",graphRecord(note),"河湾e\u0301",true,true,false,true,"discardSnapshot"],
 ["null compatibility cannot confer source",graphRecord({...note,subject:null}),"河湾e\u0301",true,true,true,true,["legacyPrivate",1]],
 ["malformed record classified",JSON.stringify({...old,unknown:null}),"河湾",true,true,true,true,"unavailable"],
 ["missed visits cannot admit",JSON.stringify({...old,visited:[]}),"河湾",true,true,true,true,["privateOnly",1]]
];
for(const [name,raw,row,source,epoch,member,bytes,expected] of graphCases) {
 const actual=graph(raw,row,source,epoch,member,bytes);
 if(JSON.stringify(actual)!==JSON.stringify(expected))failures.push([name,actual,expected]);
}
const result={fixtures:fixtures.length,strictAndPrivate:fixtures.length*2,graph:graphCases.length,failures};
console.log(JSON.stringify(result));
if(failures.length)throw Error("synthetic model failed");
