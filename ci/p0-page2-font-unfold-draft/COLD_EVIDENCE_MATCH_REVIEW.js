"use strict";
// Evidence comparison only; not an OS, clock, or video issuer. Inputs
// must be case-owned and independently authenticated before being passed in.
function cold(expected, before, after, visual) {
  const ids = ["run","uid","install","bundle","source"];
  const typed = x => typeof x === "string" && x.length > 0 && x.length <= 128;
  const owned = x => x?.read === "ok" &&
    ids.every(k => typed(expected[k]) && x[k] === expected[k]);
  const process = x => Number.isSafeInteger(x.pid) && x.pid > 0 && typed(x.birth);
  const record = x => x.key === "reader.sample.mist" && x.page === 1 && x.points === 22;
  const order = [expected?.open,before?.at,expected?.terminate,expected?.launch,
    after?.at,visual?.firstReadable,visual?.settings,expected?.close];
  const ascending = order.every((t,i) => Number.isSafeInteger(t) && t >= 0 && (!i || order[i-1] < t));
  if (!ascending || ![before,after,visual].every(owned) ||
      ![before,after].every(process) || ![before,after].every(record) ||
      before.pid === after.pid || before.birth === after.birth ||
      visual.pid !== after.pid || visual.birth !== after.birth ||
      visual.originalPTS !== "verified-window" || visual.exactEyeSentence !== true ||
      visual.noCorrection !== true) return "COLD_PENDING";
  return "COLD_EVIDENCE_MATCH";
}
const ids = {run:"synthetic-run",uid:"synthetic-device",install:"synthetic-install",
  bundle:"synthetic-bundle",source:"synthetic-edition"};
const e = {...ids,open:1,terminate:3,launch:4,close:8};
const rec = {...ids,read:"ok",key:"reader.sample.mist",page:1,points:22};
const b = {...rec,at:2,pid:10,birth:"old"};
const a = {...rec,at:5,pid:11,birth:"new"};
const v = {...ids,read:"ok",pid:11,birth:"new",firstReadable:6,settings:7,
  originalPTS:"verified-window",exactEyeSentence:true,noCorrection:true};
const cases = [
  ["positive",()=>{}],
  ["reused pid",(_,b,a)=>a.pid=b.pid],
  ["same birth",(_,b,a)=>a.birth=b.birth],
  ["read denied",(_,b)=>b.read="denied"],
  ["foreign install",(_,b,a)=>a.install="other"],
  ["foreign book",(_,b)=>b.key="reader.sample.other"],
  ["wrong points",(_,b)=>b.points=24],
  ["stale window",(e,b)=>b.at=e.open],
  ["missing original",(_,b,a,v)=>delete v.originalPTS],
  ["missing first eye sentence",(_,b,a,v)=>delete v.exactEyeSentence],
  ["settings too early",(_,b,a,v)=>v.settings=v.firstReadable],
  ["corrective action",(_,b,a,v)=>v.noCorrection=false],
  ["foreign visible process",(_,b,a,v)=>v.pid=99]
];
for (let i=0;i<cases.length;i++) {
  const x = JSON.parse(JSON.stringify([e,b,a,v])); const [label,alter] = cases[i];
  alter(...x);
  if (cold(...x) !== (i ? "COLD_PENDING" : "COLD_EVIDENCE_MATCH")) throw Error(label);
}
