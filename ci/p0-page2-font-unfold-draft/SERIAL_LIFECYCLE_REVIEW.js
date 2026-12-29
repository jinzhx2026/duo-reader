// Dormant synthetic lifecycle controls. No process or Simulator I/O.
// Stock record_shelf76.py (20f2c5a6), lines 91-106: poll, SIGINT if alive,
// wait or kill+wait, event, require alive + exit zero + nonempty file before ACK.
// This is a stock acceptance criterion, not empirical proof that simctl exits
// zero on SIGINT. Production child identity, ownership, original validity,
// closed observation, bounded adapter calls and fresh mapping remain unbound.
async function serial(h) {
 for (const [stem,panel] of [["p0-font-cover","LCD"],["p0-font-unfold-inner","LCD-1"]]) {
  let child, ok=false;
  try {
   const s=await h.startRequest(stem);
   if(!s||s.stem!==stem||!h.sameOwner(s)||!await h.isClosed())return false;
   child=await h.spawnMapped(stem,panel);
   if(!child||!await h.ready(child)||!await h.isClosed()||!await h.alive(child))return false;
   await h.release(s);
   ok=await h.result(s,child);
  } finally {
   if(child){const r=await h.stopAndJoin(child);ok=ok&&!!r&&r.child===child&&r.reaped===true&&r.exit===0&&r.original===true;}
  }
  if(!ok)return false;
  await h.ackEnd(stem);
 }
 return true;
}

async function fixtures(){
let i=0; for(let fault of ["none","uid","stem","inner_not_closed","ready","dead","result","reap","wrongchild","exit","original","inner_ready","throw"]){let log=[],active;let h={startRequest:async stem=>({stem:fault==="stem"?"other":stem}),sameOwner:()=>fault!=="uid",isClosed:async()=>!(fault==="inner_not_closed"&&log.includes("ack:p0-font-cover")),spawnMapped:async(stem,panel)=>{if(active)throw Error("overlap");active={stem,panel};log.push("spawn:"+stem);return active},ready:async c=>fault!=="ready"&&!(fault==="inner_ready"&&c.panel==="LCD-1"),alive:async()=>fault!=="dead",release:async s=>log.push("release:"+s.stem),result:async()=>{if(fault==="throw")throw Error("timeout");return fault!=="result"},stopAndJoin:async c=>{active=undefined;return {child:fault==="wrongchild"?{}:c,reaped:fault!=="reap",exit:fault==="exit"?1:0,original:fault!=="original"}},ackEnd:async s=>log.push("ack:"+s)};let pass=await serial(h).catch(()=>false);if(pass!==(fault==="none")||active||log.includes("release:p0-font-unfold-inner")!==(fault==="none")||(fault==="inner_ready"&&log.includes("ack:p0-font-unfold-inner"))) throw Error(fault);i++}return i;
}

fixtures().then(n=>console.log('synthetic lifecycle controls: '+n));
