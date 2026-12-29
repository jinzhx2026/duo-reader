// Independent abstract presentation-transition model (not SwiftUI or storage).
let serial = 0;
const fresh = () => "id-" + (++serial);
class Owner {
  constructor() { this.active = null; this.settlements = []; this.retirements = []; this.closeAttempts = []; this.closes = []; this.held = new Map(); }
  present(p) { this.active = p.id; this.held.set(p.id, p); p.appear(); }
  retire(id,status) { this.retirements.push([id,status]); }
  settle(id, outcome) { this.settlements.push([id, outcome]); }
  close(id) { this.closeAttempts.push(id); if(this.active === id) { this.closes.push(id); this.active = null; } }
}
class Presentation {
  constructor(owner, existing = false, text = "", important = false) {
    this.owner = owner; this.id = fresh(); this.existing = existing; this.text = text; this.important = important;
    this.appearance = null; this.retired = false; this.used = false; this.closed = false; this.pending = null;
    this.cancelRequested = false; this.cancellationSent = false; this.publishing = false; this.revalidate = false; this.outcome = null; this.message = null;
    this.removal = false; this.discard = false; this.sends = []; this.cancelCount = 0;
  }
  appear() { if(!this.appearance && !this.closed) { this.appearance = fresh(); if(this.retired && this.message===null && this.pending===null) this.message="retired"; } return this.appearance; }
  retirementStatus(){return this.outcome!==null?"settled:"+this.outcome:this.used?"awaitingOutcome":"unusedTicket";}
  requestCancellation(){if(this.pending&&!this.cancellationSent){this.cancellationSent=true;this.cancelRequested=true;this.cancelCount++;}}
  disappear() { const first=!this.retired; this.retired=true;this.appearance=null; this.revalidate=true; this.removal=false; this.discard=false; this.requestCancellation(); if(first)this.owner.retire(this.id,this.retirementStatus()); }
  matches(a) { return a!==null && a===this.appearance && !this.closed && !this.publishing; }
  writable() { return !!this.appearance && !this.retired && !this.closed && !this.publishing && !this.used && !this.revalidate && !this.pending; }
  edit(a,text) { if(this.matches(a)&&!this.pending&&this.outcome!=="committed") this.text=Array.from(text).slice(0,800).join(""); }
  toggle(a){if(this.matches(a)&&this.writable())this.important=!this.important;}
  requestRemoval(a){if(this.matches(a)&&this.writable()&&this.existing)this.removal=true;}
  dismissRemoval(a){if(this.matches(a))this.removal=false;}
  cancel(a){if(!this.matches(a))return;if(this.pending){this.requestCancellation();}else if(this.revalidate&&this.outcome!=="committed")this.discard=true;else this.finish(a);}
  finish(a){if(!this.matches(a)||this.pending)return;this.closed=true;const first=!this.retired;this.retired=true;this.appearance=null;if(first)this.owner.retire(this.id,this.retirementStatus());this.owner.close(this.id);}
  save(a){return this.start(a,{kind:"save",text:this.text,important:this.important});}
  confirmedDelete(a){return this.start(a,{kind:"delete"});}
  start(a,intent,whilePublishing=null) {
    if(!this.matches(a)||!this.writable())return false;
    if(intent.kind==="save"&&!intent.important&&!intent.text.trim())return false;
    if(intent.kind==="delete"&&!this.existing)return false;
    this.used=true;this.publishing=true;this.message=null;this.cancelRequested=false;this.removal=false;
    if(whilePublishing)whilePublishing();
    this.pending={id:this.id,appearance:a,intent};this.sends.push(intent);if(this.retired)this.requestCancellation();this.publishing=false;return true;
  }
  result(id,a,outcome,whilePublishing=null) {
    if(id!==this.id||!this.used||!this.pending||this.outcome!==null||this.publishing)return false;
    this.publishing=true;this.pending=null; if(whilePublishing)whilePublishing();this.cancelRequested=false;this.outcome=outcome;
    if(outcome==="committed"){if(this.retired)this.message="saved-retired";}
    else {this.revalidate=true;this.message=outcome;}
    this.publishing=false;this.owner.settle(this.id,outcome);
    if(outcome==="committed"&&!this.retired&&this.matches(a))this.finish(a);
    return true;
  }
}
function run(){
  const cases=[];
  const test=(name,fn)=>{try{cases.push([name,!!fn()]);}catch(e){cases.push([name,false,String(e)]);}};
  const setup=(existing=false,text="draft",important=false)=>{const o=new Owner(), p=new Presentation(o,existing,text,important);o.present(p);return [o,p,p.appearance];};
  test("blank unstarred save leaves ticket unused",()=>{const[o,p,a]=setup(false,"  ");return !p.save(a)&&!p.used&&p.sends.length===0;});
  test("star-only explicit save valid",()=>{const[o,p,a]=setup(false,"",true);return p.save(a)&&p.sends.length===1&&p.sends[0].important;});
  test("double save and delete while pending emit one intent",()=>{const[o,p,a]=setup(true);return p.save(a)&&!p.save(a)&&!p.confirmedDelete(a)&&p.sends.length===1;});
  test("pending edits do not overwrite frozen intent",()=>{const[o,p,a]=setup();p.save(a);p.edit(a,"later");p.toggle(a);return p.text==="draft"&&!p.important&&p.sends[0].text==="draft";});
  test("request and cancelled removal make no mutation",()=>{const[o,p,a]=setup(true);p.requestRemoval(a);if(!p.removal)return false;p.dismissRemoval(a);return !p.removal&&!p.used&&p.sends.length===0;});
  test("confirmed deletion is not empty save",()=>{const[o,p,a]=setup(true);p.requestRemoval(a);return p.confirmedDelete(a)&&p.sends[0].kind==="delete";});
  test("absent note deletion blocked",()=>{const[o,p,a]=setup(false);p.requestRemoval(a);return !p.removal&&!p.confirmedDelete(a)&&!p.used;});
  test("precommit cancel reports exactly once and retains draft",()=>{const[o,p,a]=setup(true,"unsent",true);p.save(a);p.cancel(a);p.cancel(a);p.result(p.id,a,"cancelledBeforeCommit");p.result(p.id,a,"committed");return p.cancelCount===1&&p.text==="unsent"&&p.important&&p.revalidate&&!p.writable()&&o.settlements.length===1&&o.closes.length===0;});
  test("postcommit cancel still reports committed and closes once",()=>{const[o,p,a]=setup();p.save(a);p.cancel(a);p.result(p.id,a,"committed");p.result(p.id,a,"cancelledBeforeCommit");return o.settlements.length===1&&o.settlements[0][1]==="committed"&&o.closes.length===1&&p.closed;});
  test("disappear with pending retires immediately, no premature settlement",()=>{const[o,p,a]=setup();p.save(a);p.disappear();return p.retired&&p.revalidate&&p.pending!==null&&p.cancelCount===1&&!p.writable()&&o.settlements.length===0&&o.closes.length===0;});
  test("reappearance cannot revive retired pending ticket",()=>{const[o,p,a]=setup();p.save(a);p.disappear();const b=p.appear();return a!==b&&!p.save(b)&&p.sends.length===1&&p.pending!==null;});
  test("old task committed after same-id reappearance settles but never closes",()=>{const[o,p,a]=setup();p.save(a);p.disappear();const b=p.appear();p.result(p.id,a,"committed");return o.settlements.length===1&&o.closes.length===0&&p.message==="saved-retired"&&!p.writable()&&p.appearance===b;});
  test("precommit failure after retirement retains draft and blocks resubmit",()=>{const[o,p,a]=setup(true,"private draft",true);p.save(a);p.disappear();const b=p.appear();p.result(p.id,a,"rejected.conflict");return p.text==="private draft"&&p.important&&!p.save(b)&&o.settlements.length===1&&o.closes.length===0&&o.held.get(p.id)===p;});
  test("hidden committed result settles without close",()=>{const[o,p,a]=setup();p.save(a);p.disappear();p.result(p.id,a,"committed");return p.appearance===null&&o.settlements[0][1]==="committed"&&o.closeAttempts.length===0;});
  test("new active presentation immune to retired old result",()=>{const[o,p,a]=setup();p.save(a);p.disappear();const q=new Presentation(o,false,"new");o.present(q);p.result(p.id,a,"committed");return o.active===q.id&&q.writable()&&o.closes.length===0&&q.text==="new";});
  test("owner identity check rejects late close before disappear callback",()=>{const[o,p,a]=setup();p.save(a);const q=new Presentation(o,false,"new");o.present(q);p.result(p.id,a,"committed");return o.closeAttempts.length===1&&o.closeAttempts[0]===p.id&&o.closes.length===0&&o.active===q.id;});
  test("stale appearance callbacks cannot change new appearance",()=>{const[o,p,a]=setup();p.disappear();const b=p.appear();p.edit(a,"stale");p.toggle(a);p.finish(a);return p.appearance===b&&p.text==="draft"&&!p.important&&o.closes.length===0;});
  test("retired unused sheet cannot spend old ticket",()=>{const[o,p,a]=setup();p.disappear();const b=p.appear();return !p.save(b)&&p.sends.length===0&&!p.used;});
  test("new identifier cannot settle old presentation",()=>{const[o,p,a]=setup();p.save(a);return !p.result(fresh(),a,"committed")&&p.pending!==null&&o.settlements.length===0;});
  test("uncertain mutation distinct from rejection/cancel",()=>{const[o,p,a]=setup();p.save(a);p.result(p.id,a,"reconciliationRequired");return p.outcome==="reconciliationRequired"&&p.message==="reconciliationRequired"&&p.revalidate&&p.text==="draft"&&!p.save(a);});
  test("failed draft remains copyable/editable, no write",()=>{const[o,p,a]=setup();p.save(a);p.result(p.id,a,"rejected.unavailable");p.edit(a,"copy this");return p.text==="copy this"&&!p.save(a)&&p.sends.length===1;});
  test("failed draft leave requires confirmation",()=>{const[o,p,a]=setup();p.save(a);p.result(p.id,a,"rejected.persistence");p.cancel(a);return p.discard&&o.closes.length===0&&p.text==="draft";});
  test("explicit discard only closes matching presentation once",()=>{const[o,p,a]=setup();p.save(a);p.result(p.id,a,"cancelledBeforeCommit");p.cancel(a);p.finish(a);p.finish(a);return p.closed&&o.closes.length===1&&o.settlements.length===1;});
  test("normal cancel before submission makes no writer call",()=>{const[o,p,a]=setup();p.cancel(a);return o.closes.length===1&&p.sends.length===0&&o.settlements.length===0;});
  test("new presentation fresh identity and separate draft",()=>{const[o,p,a]=setup();p.disappear();const q=new Presentation(o,true,"fresh");o.present(q);return p.id!==q.id&&q.writable()&&q.save(q.appearance)&&p.sends.length===0&&q.sends[0].text==="fresh";});
  test("unused retirement notifies owner exactly once across reappearance/disappear/leave",()=>{const[o,p,a]=setup();p.disappear();let b=p.appear();p.disappear();b=p.appear();p.cancel(b);p.finish(b);return o.retirements.length===1&&o.retirements[0][0]===p.id&&o.retirements[0][1]==="unusedTicket"&&p.sends.length===0;});
  test("pending retirement distinct from unused and later outcome still reported",()=>{const[o,p,a]=setup();p.save(a);p.disappear();p.disappear();p.result(p.id,a,"committed");return o.retirements.length===1&&o.retirements[0][1]==="awaitingOutcome"&&o.settlements.length===1&&p.cancelCount===1;});
  test("committed close retires with exact settled outcome",()=>{const[o,p,a]=setup();p.save(a);p.result(p.id,a,"committed");return o.retirements.length===1&&o.retirements[0][1]==="settled:committed"&&o.closes.length===1;});
  test("reentrant save or close before pending registration blocked",()=>{const[o,p,a]=setup();let reentrant;const ok=p.start(a,{kind:"save",text:"draft",important:false},()=>{reentrant=p.save(a);p.finish(a);});return ok&&!reentrant&&p.sends.length===1&&p.pending!==null&&!p.closed&&o.closes.length===0;});
  test("disappear during registration still cancels exact pending operation",()=>{const[o,p,a]=setup();const ok=p.start(a,{kind:"save",text:"draft",important:false},()=>p.disappear());return ok&&p.retired&&p.cancelCount===1&&p.pending!==null&&p.sends.length===1&&o.retirements[0][1]==="awaitingOutcome";});
  test("reentrant close during outcome publication waits for typed result",()=>{const[o,p,a]=setup();p.save(a);p.result(p.id,a,"reconciliationRequired",()=>p.cancel(a));return o.closes.length===0&&p.revalidate&&o.settlements.length===1&&p.outcome==="reconciliationRequired";});
  return cases;
}
const results=run();
console.log(results);
if(results.some(([,ok])=>!ok)) throw Error("synthetic lifecycle control failed");
