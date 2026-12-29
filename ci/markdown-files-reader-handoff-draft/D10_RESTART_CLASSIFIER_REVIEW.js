"use strict";
// Restart classification only, never a recovery writer. All identity,
// generation, commit and byte observations must be independently proven.
// In stock there is no durable commit proof; never call review-release-only
// based on a filename, matching digest, or a newly created process UUID.
function classify(a,s) {
  const keys=(o,k)=>o && typeof o==="object" && !Array.isArray(o) &&
    Object.keys(o).length===k.length && k.every(n=>Object.hasOwn(o,n));
  const digest=x=>typeof x==="string" && /^[a-f0-9]{64}$/.test(x);
  if (!keys(a,["id","filename","owner"]) || !digest(a.id) || a.filename!==a.id+".md" ||
      typeof a.owner!=="string" || !/^[a-f0-9]{32}$/.test(a.owner)) return "hold";
  const states=["missing","uncertain","owned-matching","other-owner","wrong-bytes"];
  if (!keys(s,["stage","archive","rows","commit","generationChanged"]) ||
      typeof s.generationChanged!=="boolean" || !Array.isArray(s.rows) || s.rows.length>2 ||
      !states.includes(s.archive) || !states.includes(s.stage)) return "hold";
  if (!s.rows.every(r=>keys(r,["id","file","where"]) && r.id===a.id &&
      typeof r.file==="string" && ["live","bin"].includes(r.where))) return "hold";
  if (s.rows.length>1 || s.rows.some(r=>r.where==="bin" || r.file!==a.filename)) return "hold";
  if (s.stage!=="owned-matching" || ["uncertain","other-owner","wrong-bytes"].includes(s.archive))
      return "hold";
  if (s.rows.length===0 && s.commit===null && s.archive==="owned-matching")
      return "retain-for-fresh-admission";
  if (s.rows.length===1 && s.archive==="owned-matching" && !s.generationChanged &&
      keys(s.commit,["id","filename","owner"]) &&
      ["id","filename","owner"].every(k=>s.commit[k]===a[k])) return "review-release-only";
  return "hold";
}
const a={id:"a".repeat(64),filename:"a".repeat(64)+".md",owner:"b".repeat(32)};
const row={id:a.id,file:a.filename,where:"live"};
const s={stage:"owned-matching",archive:"owned-matching",rows:[row],commit:{...a},generationChanged:false};
const tests=[
  ["fully proven commit",()=>{},"review-release-only"],
  ["link without catalog commit",s=>{s.rows=[];s.commit=null;},"retain-for-fresh-admission"],
  ["generation changed after link",s=>s.generationChanged=true,"hold"],
  ["no independent commit",s=>s.commit=null,"hold"],
  ["other archive owner",s=>s.archive="other-owner","hold"],
  ["uncertain archive",s=>s.archive="uncertain","hold"],
  ["wrong bytes",s=>s.archive="wrong-bytes","hold"],
  ["missing stage",s=>s.stage="missing","hold"],
  ["missing archive",s=>s.archive="missing","hold"],
  ["cross-format collision",s=>s.rows[0].file=a.id+".txt","hold"],
  ["bin conflict",s=>s.rows[0].where="bin","hold"],
  ["duplicate",s=>s.rows.push({...row}),"hold"],
  ["wrong commit owner",s=>s.commit.owner="c".repeat(32),"hold"]
];
for(const [name,change,want] of tests){
  const x=JSON.parse(JSON.stringify(s));change(x);
  if(classify(a,x)!==want)throw Error(name);
}
