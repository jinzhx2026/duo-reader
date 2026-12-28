function model(fixed) {
 let s={view:"A",active:null,loaded:null,request:null,data:null,content:null,failure:false,prefs:{},seq:0};
 return {s, switchTo:(id)=>s.view=id,
 start(id,cancelled=false){let t={id,n:++s.seq,cancelled}; if(fixed&&cancelled)return t;s.active=t.n;s.request=id;s.loaded=null;s.data=null;s.content=null;s.failure=false;return t},
 settle(t,result){if(result==="cancel")return;
 if(fixed&&(t.cancelled||t.n!==s.active||s.request!==t.id))return;
 if(result==="error"){s.failure=true;return}
 if(t.cancelled)return;
 s.data=t.id;s.content=s.prefs[t.id]&&result!=="adaptiveFail"?"adaptive:"+t.id:"source:"+t.id;s.loaded=t.id},
 show(mode,success=true){if(s.loaded!==s.view||!s.data)return;if(success){s.content=mode+":"+s.data;s.prefs[s.view]=mode==="adaptive";s.failure=false}else s.failure=true},
 render(){let f=s.failure&&(!fixed||s.request===s.view);let c=s.content&&(!fixed||s.loaded===s.view)?s.content:null;return {f,c,progress:!f&&!c}}}
}
const cases=[
 ["stale cancelled ordinary error",m=>{let a=m.start("A");a.cancelled=true;m.switchTo("B");let b=m.start("B");m.settle(b,"ok");m.settle(a,"error");return !m.render().f&&m.render().c==="source:B"}],
 ["stale same-id previous request error",m=>{let a=m.start("A");m.switchTo("B");let b=m.start("B");m.switchTo("A");let a2=m.start("A");m.settle(a2,"ok");m.settle(a,"error");return !m.render().f&&m.render().c==="source:A"}],
 ["pre-task old content not displayed",m=>{let a=m.start("A");m.settle(a,"ok");m.switchTo("B");return m.render().progress&&m.render().c===null}],
 ["pre-task old failure not displayed",m=>{let a=m.start("A");m.settle(a,"error");m.switchTo("B");return m.render().progress&&!m.render().f}],
 ["cancelled task starts late",m=>{m.switchTo("B");let b=m.start("B");m.settle(b,"ok");m.start("A",true);return m.render().c==="source:B"}],
 ["independent prefs",m=>{let a=m.start("A");m.settle(a,"ok");m.show("adaptive");m.switchTo("B");let b=m.start("B");m.settle(b,"ok");return m.render().c==="source:B"&&m.s.prefs.A===true&&!Object.hasOwn(m.s.prefs,"B")}],
 ["failed switch retains view and prefs",m=>{let a=m.start("A");m.settle(a,"ok");m.show("adaptive",false);return m.render().c==="source:A"&&m.render().f&&!Object.hasOwn(m.s.prefs,"A")}],
 ["failed auto restore keeps pref and source",m=>{let a=m.start("A");m.settle(a,"ok");m.show("adaptive");let a2=m.start("A");m.settle(a2,"adaptiveFail");return m.render().c==="source:A"&&m.s.prefs.A===true}],
 ["successful explicit source alters only target book",m=>{let a=m.start("A");m.settle(a,"ok");m.show("adaptive");m.show("source");return m.s.prefs.A===false&&!Object.hasOwn(m.s.prefs,"B")}]
];const rows=cases.map(([name,test])=>({name,before:test(model(false)),after:test(model(true))}));console.log(rows);if(rows.length!==9||rows.filter(r=>r.before).length!==4||!rows.every(r=>r.after)||rows.slice(0,5).some(r=>r.before)||rows.slice(5).some(r=>!r.before))throw Error("candidate model failed");
