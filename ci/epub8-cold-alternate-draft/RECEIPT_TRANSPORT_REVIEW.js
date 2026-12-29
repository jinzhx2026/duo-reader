// Dormant EPUB cold receipt transport review. No host, wire acquisition, or native approval.
// Accept strictly bounded UTF-8 receipt bytes. Independent authority is not read here.
function parse(bytes) {
    if (!(bytes instanceof Uint8Array) || bytes.length===0 || bytes.length>65536) throw Error("size");
    const s=decodeURIComponent(Array.from(bytes,b=>"%"+b.toString(16).padStart(2,"0")).join(""));
    let i=0,n=0;
    const need=x=>{if(!x)throw Error("wire");};
    const ws=()=>{while(" \r\n\t".includes(s[i]??"\0"))i++;};
    function string(){
        need(s[i]==='"');
        const start=i++;
        while(i<s.length){
            const c=s[i++];
            if(c==="\\"){i++;continue;}
            if(c!=='"')continue;
            const x=JSON.parse(s.slice(start,i));
            for(let j=0;j<x.length;j++){
                const u=x.charCodeAt(j);
                if(u>=0xd800&&u<=0xdbff){const v=x.charCodeAt(++j);need(v>=0xdc00&&v<=0xdfff);}
                else need(!(u>=0xdc00&&u<=0xdfff));
            }
            return x;
        }
        throw Error("string");
    }
    function value(d){
        need(d<=12&&++n<=2048);ws();
        const c=s[i];
        if(c==='"')return string();
        if(c==="{"||c==="["){
            const object=c==="{", end=object?"}":"]", v=object?Object.create(null):[], seen=new Set();
            i++;ws();if(s[i]===end){i++;return v;}
            for(;;){
                ws();
                if(object){
                    const k=string();need(!seen.has(k));seen.add(k);ws();need(s[i++]===":");
                    v[k]=value(d+1);
                }else v.push(value(d+1));
                ws();if(s[i]===end){i++;return v;}need(s[i++]===",");
            }
        }
        const m=/^(?:true|false|null|-?(?:0|[1-9][0-9]*))/.exec(s.slice(i));need(m);
        i+=m[0].length;
        const v=JSON.parse(m[0]);
        if(typeof v==="number")need(Number.isSafeInteger(v)&&!Object.is(v,-0));
        return v;
    }
    const out=value(0);ws();
    need(i===s.length&&out!==null&&typeof out==="object"&&!Array.isArray(out));
    return out;
}
// Receives only parse() output, never arbitrary objects or getters.
function bridge(v){
    if(v===null||typeof v!=="object")return v;
    if(Array.isArray(v))return v.map(bridge);
    if(Object.getPrototypeOf(v)!==null)throw Error("source prototype");
    const d={};
    for(const k of Object.keys(v)){
        if(k==="__proto__"||k==="prototype"||k==="constructor")throw Error("forbidden key");
        Object.defineProperty(d,k,{value:bridge(v[k]),enumerable:true,writable:true,configurable:true});
    }
    return d;
}
const parseReceipt=bytes=>bridge(parse(bytes));
// ASCII fixture input only; no conversion of real receipt strings.
const ascii=s=>Uint8Array.from(Array.from(s,x=>x.charCodeAt(0)));
const controls=[
    ['{"case":"ok","rows":[{"t":2}]}',true],
    ['{"x":1,"x":2}',false],
    ['{"x":1,"\\u0078":2}',false],
    ['{"row":{"n":1,"n":2}}',false],
    ['{"x":"\\ud800"}',false],
    ['{"x":"\\ud83d\\ude00"}',true],
    ['{"x":9007199254740993}',false],
    ['{"x":5e1}',false],
    ['{"x":-0}',false],
    ['{} {}',false],
    ['[{}]',false],
    ['{"x":'+'['.repeat(13)+'0'+']'.repeat(13)+'}',false],
    [new Uint8Array([239,187,191,123,125]),false],
    [new Uint8Array([123,34,120,34,58,34,192,175,34,125]),false],
    [new Uint8Array(65537),false],
    ['{"__proto__":{}}',false],
    ['{"\\u005f_proto__":{}}',false],
    ['{"row":{"constructor":"x"}}',false],
    ['{"row":{"prototype":"x"}}',false],
    [new Uint8Array([123,34,120,34,58,34,228,184,173,34,125]),true],
    ['{"x":['+Array(2048).fill("0").join(",")+']}',false]
];
for(const [x,want] of controls){
    let accepted;
    try{parseReceipt(typeof x==="string"?ascii(x):x);accepted=true;}catch{accepted=false;}
    if(accepted!==want)throw Error("transport control");
}
console.log("EPUB8_COLD_RECEIPT_TRANSPORT_CONTROLS_OK "+controls.length);
