// Dormant synthetic order model. No file reads/writes, PDFKit, native authority, or product hooks.
const POS=["first-read","pdfkit","park","unchanged","release","second-read","writer-enter","ready","close"];
const NEG=["first-read","pdfkit","park","owned-copy-swap","release","second-read","changed-refusal","close"];
const exact=(o,keys)=>o!==null&&typeof o==="object"&&Object.getPrototypeOf(o)===Object.prototype&&
    Reflect.ownKeys(o).length===keys.length&&keys.every(k=>{const d=Object.getOwnPropertyDescriptor(o,k);return d&&d.enumerable&&"value" in d;});
const nonempty=x=>typeof x==="string"&&x.length>0&&x.length<=128;
function verify(r,a){
    const auth=["build","lease","donor","catalog","old","replacement","prefs","acceptedPrefs"];
    const root=["mode","build","lease","sourceClass","donorBefore","donorAfter","catalogBefore","catalogAfter","prefsBefore","prefsAfter","visits","events"];
    if(!exact(a,auth)||!auth.every(k=>nonempty(a[k]))||a.old===a.replacement||!exact(r,root))return false;
    const good=r.mode==="positive",seq=good?POS:r.mode==="changed"?NEG:null;
    if(!seq||r.build!==a.build||r.lease!==a.lease||r.sourceClass!=="disposable-installed-copy"||
        r.donorBefore!==a.donor||r.donorAfter!==a.donor||r.catalogBefore!==a.catalog||r.catalogAfter!==a.catalog||
        r.prefsBefore!==a.prefs||!Array.isArray(r.events)||r.events.length!==seq.length)return false;
    let prev=-1;
    for(let i=0;i<seq.length;i++){
        const phase=seq[i],e=r.events[i],keys=["phase","token","t"];
        if(phase==="first-read"||phase==="second-read")keys.push("digest");
        if(phase==="owned-copy-swap")keys.push("before","after");
        if(!exact(e,keys)||e.phase!==phase||e.token!==a.lease||!Number.isSafeInteger(e.t)||e.t<=prev)return false;
        prev=e.t;
    }
    if(r.events[0].digest!==a.old||r.events[5].digest!==(good?a.old:a.replacement))return false;
    if(good)return r.visits===1&&r.prefsAfter===a.acceptedPrefs;
    const swap=r.events[3];
    return swap.before===a.old&&swap.after===a.replacement&&r.visits===0&&r.prefsAfter===a.prefs;
}
function fixture(good){
    const a={build:"signed-test-build",lease:"fresh-owned-test-device",donor:"D",catalog:"C",old:"A",replacement:"B",prefs:"P",acceptedPrefs:"test-page"};
    const seq=good?POS:NEG;
    const r={mode:good?"positive":"changed",build:a.build,lease:a.lease,sourceClass:"disposable-installed-copy",donorBefore:a.donor,donorAfter:a.donor,catalogBefore:a.catalog,catalogAfter:a.catalog,prefsBefore:a.prefs,prefsAfter:good?a.acceptedPrefs:a.prefs,visits:good?1:0,events:seq.map((phase,t)=>({phase,t,token:a.lease}))};
    r.events[0].digest=a.old; r.events[5].digest=good?a.old:a.replacement;
    if(!good)Object.assign(r.events[3],{before:a.old,after:a.replacement});
    return [r,a];
}
const controls=[
    ["ready",true,()=>{},true],["changed",false,()=>{},true],
    ["wrong order",false,r=>[r.events[2],r.events[3]]=[r.events[3],r.events[2]]],
    ["old again",false,r=>r.events[5].digest="A"],["user original",false,r=>r.sourceClass="user-original"],
    ["donor changed",false,r=>r.donorAfter="B"],["negative visit",false,r=>r.visits=1],
    ["prefs changed",false,r=>r.prefsAfter="changed"],["positive no visit",true,r=>r.visits=0],
    ["stale lease",false,r=>r.events[4].token="stale"],["equal timestamps",false,r=>r.events[3].t=r.events[4].t],
    ["missing event",false,r=>delete r.events[4]],["unknown field",false,r=>r.events[4].optical="accepted"],
    ["same replacement digest",false,(_,a)=>a.replacement=a.old]
];
for(const [label,good,mutate,want=false] of controls){const [r,a]=fixture(good);mutate(r,a);if(verify(r,a)!==want)throw Error(label);}
console.log("PDF_INITIAL_REVERIFY_ORDER_CONTROLS_OK "+controls.length);
