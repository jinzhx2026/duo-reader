function layout(w,h,axis,posture){const spread=posture!=="closed"&&(axis!==null||posture==="open"||posture==="partial"||Math.min(w,h)>=600);return {orientation:w===h?"square":w>h?"landscape":"portrait",spread,stacked:spread&&(axis!==null?axis==="horizontal":((posture==="open"||posture==="partial")&&h>w))}}
const V=layout(1000,912,"vertical","open"),H=layout(1000,912,"horizontal","partial"),C=layout(466,678,null,"closed");
function eq(a,b){return a!=null&&b!=null&&a.orientation===b.orientation&&a.spread===b.spread&&a.stacked===b.stacked}
function execute(mutant){let r={page:5,seen:new Set([5])},opened=V,pending=11;
 function visit(l){const step=l.spread?2:1,base=Math.floor(r.page/step)*step;for(let p=base;p<base+step&&p<12;p++)r.seen.add(p)}
 function same(a,b){return mutant==="spreadOnly"?a&&b&&a.spread===b.spread:eq(a,b)}
 function confirm(l){if(same(l,opened)&&pending>=0&&pending<12)r.page=pending}
 function cancel(l){if(mutant==="resetBase")r.page=Math.floor(r.page/(l.spread?2:1))*(l.spread?2:1);opened=null;pending=r.page}
 function seen(...x){return [...r.seen].sort((a,b)=>a-b).join(",")===x.join(",")}
 const t=[];visit(V);t.push(["start odd anchor in two leaves",r.page===5&&seen(4,5)]);
 if(mutant==="visitPreview")r.seen.add(pending);
 confirm(H);visit(H);t.push(["same-spread axis guarded unconfirmed target",r.page===5&&seen(4,5)]);
 cancel(H);visit(C);t.push(["folded cover preserves exact odd anchor",r.page===5&&seen(4,5)&&opened===null]);
 visit(V);confirm(V);t.push(["observed round trip no old ticket",r.page===5&&seen(4,5)]);
 opened=H;pending=9;confirm(H);visit(H);t.push(["fresh explicit confirmation reaches right leaf",r.page===9&&seen(4,5,8,9)]);
 cancel(H);visit(C);t.push(["close and retain fresh odd anchor",r.page===9&&seen(4,5,8,9)]);
 return t
}
let cases=["exact","spreadOnly","resetBase","visitPreview"].map(x=>({model:x,results:execute(x)}));console.log(cases);if(cases[0].results.some(x=>!x[1])||cases.slice(1).some(c=>c.results.every(x=>x[1])))throw Error("not discriminating")

const counts=cases.map(x=>x.results.filter(t=>t[1]).length);console.log("A07 pass counts",counts);if(counts.join(",")!=="6,1,3,1")throw Error("unexpected case counts");
