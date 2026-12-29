// Dormant, object-level review fixture. No JSON parser, host access or native approval.
// Both inputs must come from a separately qualified, bounded schema/transport boundary.
const CASE = "DuoReaderUITests/EPUBRootTests/testExportEPUBFirstReadable8WarmAndColdReopen";
const CLIP = "02-epub8-cold";
const PHASES = ["start","before-terminate","terminated","relaunched","restored","end"];
const B = ["udid","runtime","boot","bundle","executable","container","catalog","storageKey","original"];
const R = ["phase","binding","request","observation","ack","process","marker"];
const Q = ["nonce","time","deadline"];
const M = ["pid","start","time","primary","paragraphs","sidecar"];
const token = x => typeof x === "string" && x.length > 0 && x.length <= 192 && !/[\u0000-\u001f]/.test(x);
const sha = x => typeof x === "string" && /^[a-f0-9]{64}$/.test(x);
const time = x => Number.isSafeInteger(x) && x >= 0;
const pid = x => Number.isSafeInteger(x) && x > 0;
const own = (o,k) => Object.getOwnPropertyDescriptor(o,k);
function keys(o, list) {
    if (!o || typeof o !== "object" || Object.getPrototypeOf(o) !== Object.prototype) return false;
    const names = Reflect.ownKeys(o);
    return names.length === list.length && list.every(k => {
        const d = own(o,k);
        return d && d.enumerable === true && "value" in d;
    });
}
function sequence(a, length) {
    return Array.isArray(a) && Object.getPrototypeOf(a) === Array.prototype &&
        a.length === length && Reflect.ownKeys(a).length === length+1 &&
        Array.from({length},(_,i)=>own(a,String(i))).every(d=>d && "value" in d);
}
const same = (a,b,ks) => keys(a,ks) && keys(b,ks) && ks.every(k=>a[k]===b[k]);
const isBinding = o => keys(o,B) && B.every(k=>token(o[k])) && sha(o.original) && sha(o.executable);
const isPresent = o => keys(o,["kind","pid","start"]) && o.kind==="present" && pid(o.pid) && time(o.start);
const sameProcess = (x,y) => isPresent(x) && isPresent(y) && x.pid===y.pid && x.start===y.start;
const outcome = ok => ({structural:ok,visualReview:"pending"});
function verify(receipt, authority) {
    const fail = outcome(false);
    const head = ["case","run","commit","clip","nonce"];
    if (!keys(authority,[...head,"binding","old","next","requests","bootOwned","soleInput","noCorrectiveInput"]) ||
        !keys(receipt,[...head,"rows"]) || head.some(k=>receipt[k]!==authority[k]) ||
        authority.case!==CASE || authority.clip!==CLIP || !token(authority.run) || !token(authority.nonce) ||
        typeof authority.commit!=="string" || !/^[a-f0-9]{40}$/.test(authority.commit) ||
        authority.bootOwned!==true || authority.soleInput!==true || authority.noCorrectiveInput!==true ||
        !isBinding(authority.binding) || !isPresent(authority.old) || !isPresent(authority.next) ||
        authority.old.pid===authority.next.pid || authority.old.start>=authority.next.start ||
        !sequence(authority.requests,6) || !sequence(receipt.rows,6)) return fail;
    let prev=-1, relaunchedAt=null, fresh=null;
    const seen=new Set();
    for (let i=0;i<6;i++) {
        const r=receipt.rows[i];
        if (!keys(r,R) || r.phase!==PHASES[i] || !same(r.binding,authority.binding,B) ||
            !same(r.request,authority.requests[i],Q) || !keys(r.ack,["nonce","time"])) return fail;
        const q=r.request,a=r.ack;
        if (!token(q.nonce) || seen.has(q.nonce) || q.nonce!==a.nonce ||
            ![q.time,q.deadline,r.observation,a.time].every(time) ||
            !(prev<q.time && q.time<=r.observation && r.observation<=a.time && a.time<q.deadline)) return fail;
        seen.add(q.nonce); prev=a.time;
        const expected=i<2?authority.old:authority.next;
        if (i===2) {
            const o=r.process;
            if (!keys(o,["kind","querySucceeded","old"]) || o.kind!=="absent" ||
                o.querySucceeded!==true || !sameProcess(o.old,authority.old) ||
                authority.next.start<=a.time || r.marker!==null) return fail;
            continue;
        }
        if (!sameProcess(r.process,expected) || !(expected.start<=r.observation)) return fail;
        if (i===3) {
            relaunchedAt=a.time;
            if (r.marker!==null) return fail;
            continue;
        }
        const m=r.marker;
        if (!keys(m,M) || m.pid!==expected.pid || m.start!==expected.start ||
            !time(m.time) || m.time<expected.start || m.time>r.observation ||
            m.primary!==7 || m.paragraphs!==16 || m.sidecar!==7) return fail;
        if (i>=4 && !(m.time>relaunchedAt)) return fail;
        if (i===4) fresh=m;
        if (i===5 && !same(m,fresh,M)) return fail;
    }
    return outcome(true);
}
function fixtures() {
    const binding={udid:"sim-a",runtime:"27.3",boot:"boot-a",bundle:"fixture",executable:"e".repeat(64),container:"container-a",catalog:"book-a",storageKey:"owned-fixture",original:"3".repeat(64)};
    const old={kind:"present",pid:11,start:1},next={kind:"present",pid:22,start:46};
    const requests=PHASES.map((_,i)=>({nonce:"p-"+i,time:10+i*11,deadline:20+i*11}));
    const header={case:CASE,run:"test-run",commit:"a".repeat(40),clip:CLIP,nonce:"session-a"};
    const authority={...header,binding,old,next,requests,bootOwned:true,soleInput:true,noCorrectiveInput:true};
    const receipt={...header,rows:PHASES.map((phase,i)=>({
        phase,binding:{...binding},request:{...requests[i]},observation:14+i*11,
        ack:{nonce:requests[i].nonce,time:17+i*11},
        process:i<2?{...old}:i===2?{kind:"absent",querySucceeded:true,old:{...old}}:{...next},
        marker:i===2||i===3?null:{pid:i<2?11:22,start:i<2?1:46,time:i<2?5:54,primary:7,paragraphs:16,sidecar:7}
    }))};
    const checks=[
        ["exact",()=>{},true],
        ["key order irrelevant",r=>r.rows[0].ack={time:17,nonce:"p-0"},true],
        ["same UDID reboot",r=>r.rows[3].binding.boot="boot-b"],
        ["PID reused",(r,a)=>{a.next.pid=11;for(const row of r.rows.slice(3)){row.process.pid=11;if(row.marker)row.marker.pid=11;}}],
        ["query failure",r=>r.rows[2].process.querySucceeded=false],
        ["unproved absence",r=>r.rows[2].process={kind:"absent",querySucceeded:true}],
        ["early new start",(r,a)=>{a.next.start=39;for(const row of r.rows.slice(3)){row.process.start=39;if(row.marker)row.marker.start=39;}}],
        ["stale restored marker",r=>r.rows[4].marker.time=49],
        ["old marker owner",r=>r.rows[4].marker.pid=11],
        ["replayed ACK",r=>r.rows[4].ack.nonce="p-3"],
        ["late ACK",r=>r.rows[4].ack.time=r.rows[4].request.deadline],
        ["container drift",r=>r.rows[5].binding.container="container-b"],
        ["changed original",r=>r.rows[5].binding.original="4".repeat(64)],
        ["corrective scroll",(_,a)=>a.noCorrectiveInput=false],
        ["false optical grant",r=>r.visualReview="passed"],
        ["comma-shaped key",r=>{delete r.rows[0].ack.nonce;delete r.rows[0].ack.time;r.rows[0].ack["nonce,time"]="p-0";}],
        ["getter field",r=>Object.defineProperty(r.rows[4].ack,"time",{enumerable:true,get(){throw Error("must not call");}})],
        ["missing separate authority",(_,a)=>delete a.bootOwned],
        ["case mismatch",r=>r.case="EPUB8-COLD-V2"]
    ];
    for (const [name,mut,want=false] of checks) {
        const clone=x=>JSON.parse(JSON.stringify(x));
        const r=clone(receipt),a=clone(authority);
        mut(r,a);
        const result=verify(r,a);
        if (result.structural!==want || result.visualReview!=="pending") throw Error(name);
    }
    return checks.length;
}

console.log("EPUB8_COLD_RECEIPT_OBJECT_CONTROLS_OK "+fixtures());
