"use strict";
function runModel() {

// Synthetic reference model only. Object identities are fabricated.
function need(ok, why){ if(!ok) throw Error(why); }
class Owner {
  constructor(){this.active=null;this.seen=new Set();this.ordinal=0;this.failed=false;}
  bind(c,p){if(this.failed||this.active||this.seen.size>=3||this.seen.has(p)){this.failed=true;return false;}
    this.seen.add(p);this.active={controller:c,presentation:p};return true;}
  observe(c,p,k,a){
    if(this.failed||this.ordinal>=3||!this.active||this.active.controller!==c||
       this.active.presentation!==p||!a||k!==["selected","cancelled","cancelled"][this.ordinal]){
      this.failed=true;return {guard:"callbackBlocked"};}
    this.active=null;this.ordinal++;return {guard:"callbackObserved",row:{presentation:p,ordinal:this.ordinal,kind:k}};
  }
  get complete(){return !this.failed&&!this.active&&this.ordinal===3&&this.seen.size===3;}
}
class Journal{
  constructor(owner,session){this.owner=owner;this.session=session;this.attempts=[];this.failed=false;this.overflow=false;}
  reserve(){if(this.attempts.length>=12){this.failed=true;this.overflow=true;return false;}return true;}
  refusal(s,p){if(this.failed)return "priorFailure";if(s!==this.session)return "wrongSession";if(p===null)return "missingPresentation";return null;}
  bind(c,s,p){if(!this.reserve())return;const reason=this.refusal(s,p);
    const outcome=reason?{guard:"notInvoked",reason}:{guard:this.owner.bind(c,p)?"bindAccepted":"bindRejected"};
    this.attempts.push({ordinal:this.attempts.length+1,phase:"bind",session:s,presentation:p,kind:null,count:null,matched:null,completionAvailable:null,payloadValid:null,outcome});
    if(outcome.guard!=="bindAccepted")this.failed=true;}
  observe(c,s,p,k,n,m,a){if(!this.reserve())return;
    const payloadValid=k==="selected"?n===1&&m===true:n===0&&m===false;
    const reason=this.refusal(s,p);
    const outcome=reason?{guard:"notInvoked",reason}:this.owner.observe(c,p,k,a);
    this.attempts.push({ordinal:this.attempts.length+1,phase:"delegate",session:s,presentation:p,kind:k,count:n,matched:m,completionAvailable:a,payloadValid,outcome});
    if(outcome.guard!=="callbackObserved"||!payloadValid)this.failed=true;}
  get complete(){
    if(this.failed||this.overflow||!this.owner.complete||this.attempts.length!==6)return false;
    const kinds=["selected","cancelled","cancelled"],seen=new Set();
    for(let i=0;i<3;i++){
      const b=this.attempts[2*i],r=this.attempts[2*i+1],p=b.presentation,k=kinds[i];
      if(p===null||seen.has(p))return false;seen.add(p);
      if(b.ordinal!==2*i+1||r.ordinal!==2*i+2||b.phase!=="bind"||r.phase!=="delegate"||
         b.session!==this.session||r.session!==this.session||r.presentation!==p||
         b.outcome.guard!=="bindAccepted"||b.kind!==null||b.count!==null||b.matched!==null||b.completionAvailable!==null||b.payloadValid!==null||
         r.kind!==k||r.completionAvailable!==true||r.payloadValid!==true||r.count!==(i===0?1:0)||r.matched!==(i===0)||
         r.outcome.guard!=="callbackObserved"||r.outcome.row.presentation!==p||r.outcome.row.ordinal!==i+1||r.outcome.row.kind!==k)return false;
    }
    return true;
  }
}
class CoordinatorModel {
 constructor(j=null,s=null){this.j=j;this.s=s;this.p=null;this.completion=true;this.resolveCalls=[];this.delivered=0;}
 bind(c,p){if(this.j){this.p=p;this.j.bind(c,this.s,p);}}
 callback(c,k,n,m){if(this.j)this.j.observe(c,this.s,this.p,k,n,m,this.completion);
   // Unconditional original resolve; retained completion invoked once.
   this.resolveCalls.push(k);if(this.completion)this.delivered++;this.completion=false;}
}
const tests=[];
function test(name,fn){fn();tests.push(name);}
const a={},b={},c={};const fresh=()=>new Journal(new Owner(),"session");
const last=j=>j.attempts[j.attempts.length-1];
function bound(j){j.bind(a,"session","p");}
test("absent explicit journal",()=>{let q=new CoordinatorModel();q.bind(a,"p");q.callback(a,"selected",1,true);need(q.j===null&&q.delivered===1&&q.resolveCalls.length===1,"missing default forwarding");});
test("exact three presentations",()=>{let j=fresh();[a,b,c].forEach((obj,i)=>{let q=new CoordinatorModel(j,"session");q.bind(obj,String(i));q.callback(obj,i===0?"selected":"cancelled",i===0?1:0,i===0);need(q.delivered===1,"product");});need(j.complete&&j.attempts.length===6,"complete");});
test("wrong session bind + raw callback",()=>{let j=fresh(),q=new CoordinatorModel(j,"wrong");q.bind(a,"p");q.callback(a,"selected",1,true);need(j.attempts[0].outcome.reason==="wrongSession"&&last(j).outcome.reason==="priorFailure"&&q.delivered===1&&!j.complete,"wrong session");});
test("missing session",()=>{let j=fresh();j.bind(a,null,"p");need(last(j).outcome.reason==="wrongSession","missing session");});
test("missing presentation",()=>{let j=fresh(),q=new CoordinatorModel(j,"session");q.callback(a,"selected",1,true);need(last(j).outcome.reason==="missingPresentation"&&q.delivered===1,"missing presentation");});
test("wrong controller",()=>{let j=fresh(),q=new CoordinatorModel(j,"session");q.bind(a,"p");q.callback(b,"selected",1,true);need(last(j).outcome.guard==="callbackBlocked"&&q.delivered===1&&!j.complete,"wrong controller");});
test("wrong presentation",()=>{let j=fresh();bound(j);j.observe(a,"session","q","selected",1,true,true);need(last(j).outcome.guard==="callbackBlocked","wrong presentation");});
test("wrong kind",()=>{let j=fresh();bound(j);j.observe(a,"session","p","cancelled",0,false,true);need(last(j).outcome.guard==="callbackBlocked","wrong kind");});
test("completion nil",()=>{let j=fresh();bound(j);j.observe(a,"session","p","selected",1,true,false);need(last(j).outcome.guard==="callbackBlocked","completion nil");});
test("owner observed but payload wrong",()=>{let j=fresh();bound(j);j.observe(a,"session","p","selected",2,false,true);need(last(j).outcome.guard==="callbackObserved"&&last(j).payloadValid===false&&j.failed&&!j.complete,"separate payload");});
test("duplicate raw delegate",()=>{let j=fresh(),q=new CoordinatorModel(j,"session");q.bind(a,"p");q.callback(a,"selected",1,true);q.callback(a,"selected",1,true);need(last(j).outcome.guard==="callbackBlocked"&&q.resolveCalls.length===2&&q.delivered===1,"duplicate");});
test("overlapping bind",()=>{let j=fresh();bound(j);j.bind(b,"session","q");need(last(j).outcome.guard==="bindRejected","overlap");});
test("simulated lost weak controller",()=>{let j=fresh();bound(j);j.owner.active.controller=null;j.observe(a,"session","p","selected",1,true,true);need(last(j).outcome.guard==="callbackBlocked","lost controller");});
test("overflow fails closed",()=>{let j=fresh();for(let i=0;i<13;i++)j.observe(a,null,null,"selected",1,true,true);need(j.overflow&&j.attempts.length===12&&!j.complete,"overflow");});
test("external owner success cannot substitute for journal",()=>{let j=fresh();[a,b,c].forEach((v,i)=>{let k=i===0?"selected":"cancelled";j.owner.bind(v,String(i));j.owner.observe(v,String(i),k,true);});need(j.owner.complete&&!j.complete,"external owner");});
test("callback session mismatch after valid bind",()=>{let j=fresh();bound(j);j.observe(a,"wrong","p","selected",1,true,true);need(last(j).outcome.reason==="wrongSession"&&!j.complete,"callback session");});
return {tests,scope:"synthetic-model-only",hostIdentityProven:false,nativeAccepted:false};

}
console.log(JSON.stringify(runModel()));
