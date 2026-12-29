"use strict";
// App-free topology checks only. The caller must authenticate the original,
// decode its PTS, attest input trace coverage, and independently review ink.
function qualify(a, r) {
  const integer = Number.isSafeInteger;
  const keys = (o, k) => o !== null && typeof o === "object" &&
    !Array.isArray(o) && Object.keys(o).length === k.length && k.every(x => Object.hasOwn(o, x));
  const count = (v, n) => Array.isArray(v) && v.length === n;
  const tick = v => integer(v) && v >= 0 && v <= 1_000_000_000_000;
  if (!keys(a, ["clip","digest","run","actions","inputs","height","onsets","windows","ticks"]) ||
      !keys(r, ["clip","digest","run","frames"])) return false;
  if (a.clip !== "02-epub8-cold" || typeof a.digest !== "string" ||
      typeof a.run !== "string" || !/^[0-9a-f]{64}$/.test(a.digest) ||
      !/^[0-9a-f]{16}$/.test(a.run) || !["clip","digest","run"].every(k => r[k] === a[k])) return false;
  const actions = ["before-terminate","terminated","relaunched","restored"];
  if (!count(a.actions, 4) || !a.actions.every((v,i) => v === actions[i]) ||
      !count(a.inputs, 0) || !integer(a.height) || a.height < 1 || a.height > 8192 ||
      !count(a.onsets, 2) || !count(a.windows, 2) || !Array.isArray(a.ticks) ||
      a.ticks.length < 4 || a.ticks.length > 4096 ||
      !a.ticks.every((t,i) => tick(t) && (!i || t > a.ticks[i-1])) || !count(r.frames, 4)) return false;
  if (!a.windows.every(w => count(w, 2) && w.every(tick) && w[0] < w[1]) ||
      a.windows[0][1] >= a.windows[1][0]) return false;
  return r.frames.every((f,i) => {
    const j = i >> 1, w = a.windows[j], onset = a.onsets[j], previous = r.frames[i-1];
    if (!keys(f, ["pts","err","lines"]) || !tick(onset) || !a.ticks.includes(onset) ||
        !tick(f.pts) || !tick(f.err) || !a.ticks.includes(f.pts) ||
        f.pts - f.err < w[0] || f.pts + f.err > w[1] ||
        (i % 2 === 0 ? f.pts !== onset : f.pts <= onset) || (i > 0 && f.pts <= previous.pts) ||
        !Array.isArray(f.lines) || f.lines.length > 64) return false;
    if (!f.lines.every((l,k) => keys(l, ["target","top","bottom"]) && typeof l.target === "boolean" &&
        integer(l.top) && integer(l.bottom) && l.top >= -8192 && l.bottom <= 16384 &&
        l.top < l.bottom && (!k || l.top >= f.lines[k-1].bottom))) return false;
    const l = f.lines.find(x => x.bottom > 0 && x.top < a.height);
    return !!l && l.target && l.top >= 0 && l.bottom <= a.height;
  });
}

const context = {clip:"02-epub8-cold",digest:"a".repeat(64),run:"b".repeat(16),
  actions:["before-terminate","terminated","relaunched","restored"],inputs:[],height:600,
  onsets:[10,20],windows:[[8,14],[18,24]],ticks:[10,12,20,22]};
const review = {clip:context.clip,digest:context.digest,run:context.run,
  frames:context.ticks.map(pts=>({pts,err:1,lines:[{target:true,top:3,bottom:17}]}))};
const tests = [
  ["eligible frame references",()=>{},true],
  ["preceding ink visible",(_,r)=>r.frames[2].lines.unshift({target:false,top:-10,bottom:1}),false],
  ["preceding ink just touches",(_,r)=>r.frames[2].lines.unshift({target:false,top:-10,bottom:0}),true],
  ["uncertainty outside window",(_,r)=>r.frames[2].err=3,false],
  ["not a decoded PTS",(_,r)=>r.frames[3].pts=21,false],
  ["corrective input",a=>a.inputs.push("scroll"),false],
  ["target line clipped",(_,r)=>r.frames[2].lines[0].top=-1,false],
  ["different run",(_,r)=>r.run="c".repeat(16),false],
  ["reused frame",(_,r)=>r.frames[3].pts=20,false],
  ["shifted onset",a=>a.onsets[1]=22,false],
  ["overlapping phase windows",a=>a.windows[1][0]=13,false],
  ["string coercion rejected",a=>a.digest=[a.digest],false]
];
for (const [name,mutate,wanted] of tests) {
  const [a,r] = JSON.parse(JSON.stringify([context,review]));
  mutate(a,r);
  if (qualify(a,r) !== wanted) throw new Error(name);
}
