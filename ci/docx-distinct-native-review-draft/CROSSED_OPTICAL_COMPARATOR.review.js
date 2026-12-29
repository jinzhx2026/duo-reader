"use strict";
// Synthetic DOCX acceptance comparator. Trusted independent receiver supplies
// case ownership, sealed original digest, actual PTS and optical annotation.
const DONOR = "19298706a99364aadbf2e10d048d9b1e1f50d433162f6dd41b38b04c7b06d486";
const spans = {A:[241,347], B:[559,665]};
function compare(a, r) {
  const keys = (o, k) => o && typeof o === "object" && !Array.isArray(o) &&
    Object.keys(o).length === k.length && k.every(x => Object.hasOwn(o,x));
  const token = v => typeof v === "string" && /^[0-9a-f]{64}$/.test(v);
  if (!keys(a,["run","case","donor","clip","untouched","inputs","ticks"]) ||
      !keys(r,["run","case","donor","clip","frames"]) ||
      typeof a.case !== "string" || !Object.hasOwn(spans,a.case) || a.donor !== DONOR ||
      !token(a.run) || !token(a.clip) || a.untouched !== true ||
      !Array.isArray(a.inputs) || a.inputs.length ||
      !Array.isArray(a.ticks) || a.ticks.length !== 2 || !a.ticks.every(Number.isSafeInteger) ||
      a.ticks[0] < 0 || a.ticks[0] >= a.ticks[1] || !["run","case","donor","clip"].every(k => a[k] === r[k]) ||
      !Array.isArray(r.frames) || r.frames.length !== 2) return false;
  return r.frames.every((f,i) => keys(f,["pts","row","start","end","firstComplete"]) &&
    f.pts === a.ticks[i] && f.row === 10 && f.firstComplete === true &&
    f.start === spans[a.case][0] && f.end === spans[a.case][1]);
}
const cases = [
  ["A exact","A",true,()=>{}],
  ["B exact","B",true,()=>{}],
  ["same row other sentence","A",false,(_,r)=>{r.frames[1].start=559;r.frames[1].end=665;}],
  ["missing untouched original","A",false,(a)=>delete a.untouched],
  ["remedial scroll","B",false,(a)=>a.inputs.push("scroll")],
  ["swapped invocation","A",false,(_,r)=>r.case="B"],
  ["incomplete opening sentence","B",false,(_,r)=>r.frames[0].firstComplete=false],
  ["wrong PTS","B",false,(_,r)=>r.frames[1].pts++],
  ["foreign original clip","B",false,(_,r)=>r.clip="c".repeat(64)],
  ["array coercion cannot identify case","A",false,(a,r)=>{a.case=["A"];r.case=a.case;}]
];
for (const [label,c,want,change] of cases) {
  const a={case:c,donor:DONOR,run:"a".repeat(64),clip:"b".repeat(64),untouched:true,inputs:[],ticks:[5,20]};
  const r={case:c,donor:a.donor,run:a.run,clip:a.clip,frames:a.ticks.map(pts=>({
    pts,row:10,start:spans[c][0],end:spans[c][1],firstComplete:true
  }))};
  change(a,r);
  if (compare(a,r)!==want) throw new Error(label);
}
