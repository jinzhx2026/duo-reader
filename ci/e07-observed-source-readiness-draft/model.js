function model(fix) {
  let pending=null,presentation=null,serial=0,obs,ctx={consent:"A",pair:"P",model:true,source:true,active:true,cancel:false};
  let avail=()=>ctx.model&&ctx.source;
  let signal=()=>fix?avail():ctx.model;
  let matches=t=>!!t&&t.consent===ctx.consent&&t.pair===ctx.pair&&avail()&&ctx.active&&!ctx.cancel;
  let ticket=()=>pending??presentation?.ticket??null;
  function event(value,captured){if(!value&&captured&&captured===ticket()){pending=null;presentation=null;}}
  obs=signal();
  return {begin(){pending=null;presentation=null;if(ctx.consent&&avail()&&ctx.active&&!ctx.cancel)pending={id:++serial,consent:ctx.consent,pair:ctx.pair};return pending},complete(t){if(pending!==t)return;if(!matches(t)){pending=null;presentation=null;return;}presentation={ticket:t,text:"synthetic"};pending=null},abandon(t){if(pending===t)pending=null},observe(update,deliver=true){Object.assign(ctx,update);let v=signal(),captured=ticket();let e=v!==obs?()=>event(v,captured):()=>{};obs=v;if(deliver)e();return e},visible:()=>presentation&&matches(presentation.ticket)?presentation.text:null,permits:t=>pending===t&&matches(t),pending:()=>pending,event,ctx};
}
const tests=[
["source loss then recovery does not restore published",m=>{let t=m.begin();m.complete(t);m.observe({source:false});if(m.visible()!==null)return false;m.observe({source:true});return m.visible()===null;}],
["source loss then recovery discards inflight",m=>{let t=m.begin();m.observe({source:false});m.observe({source:true});m.complete(t);return m.pending()===null&&m.visible()===null;}],
["source unavailable blocks admission",m=>{m.observe({source:false});return m.begin()===null}],
["delayed source loss cannot clear newer ticket",m=>{let old=m.begin();let e=m.observe({source:false},false);m.observe({source:true});let fresh=m.begin();e();m.complete(old);m.abandon(old);return m.pending()===fresh&&m.permits(fresh)}],
["model readiness prior behavior unchanged",m=>{let t=m.begin();m.complete(t);m.observe({model:false});m.observe({model:true});return m.visible()===null}],
["combined source/model unavailable overlap",m=>{let t=m.begin();m.complete(t);m.observe({model:false});m.observe({source:false});m.observe({model:true});if(m.visible()!==null)return false;m.observe({source:true});return m.visible()===null}],
["revoke and fresh consent keep old ticket ineligible",m=>{let t=m.begin();m.ctx.consent=null;if(m.permits(t))return false;m.ctx.consent="B";m.complete(t);return m.visible()===null&&m.pending()===null;}],
["normal new explicit request after loss recovery",m=>{let old=m.begin();m.observe({source:false});m.observe({source:true});let fresh=m.begin();m.complete(old);m.abandon(old);m.complete(fresh);return m.visible()==="synthetic";}]
];let rows=tests.map(([name,t])=>({name,before:t(model(false)),after:t(model(true))}));console.log(rows);if(rows.filter(x=>!x.before).length!==2||rows.some(x=>!x.after))throw Error("unexpected");
