"use strict";
// Comparator only: no original decoder, live anchor authority, font-glyph
// matcher, or cadence proof. Authenticated annotations must be independent.
const line="雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。";
const ids=["original","stream","viewport","book","run"];
const time=x=>Number.isSafeInteger(x)&&x>=0;
function admit(e,b,a) {
  if (e?.book!=="reader.sample.mist" || typeof e.original!=="string" ||
      !/^[0-9a-f]{64}$/.test(e.original) ||
      ![b,a].every(x=>x && ids.every(k=>typeof e[k]==="string" && e[k].length>0 &&
        e[k].length<=128 && x[k]===e[k]))) return false;
  if (![b,a].every(x=>typeof x.frame==="string" && x.frame.length>0 &&
      x.frame.length<=128 && x.anchor===2 && x.page===2 && x.line===line &&
      x.full===true && x.visible===true && x.settings===false)) return false;
  const t=[e.open,b.at,e.tap,a.at,e.close];
  return b.phase==="before" && a.phase==="after" && b.points===20 && a.points===22 &&
    b.frame!==a.frame && time(b.pts) && time(a.pts) && b.pts<a.pts &&
    t.every((v,i)=>time(v)&&(!i||t[i-1]<v));
}
const e={original:"a".repeat(64),stream:"cover",viewport:"fixture-same-size-and-zoom",
  book:"reader.sample.mist",run:"owned-synthetic-run",open:1,tap:3,close:5};
const b={...e,frame:"before-1",anchor:2,page:2,line,full:true,visible:true,
  settings:false,pts:1,at:2,phase:"before",points:20};
const a={...b,frame:"after-2",pts:2,at:4,phase:"after",points:22};
const bad=[{pts:1},{frame:b.frame},{line:"other"},{page:1},{anchor:1},{full:false},
  {visible:false},{settings:true},{original:"b".repeat(64)},{viewport:"other"},
  {at:3},{phase:"before"},{points:20},{stream:"inner"},{book:"other"},{pts:-1}];
if(!admit(e,b,a)||bad.some(x=>admit(e,b,{...a,...x}))||admit(e,{...b,pts:-1},a))
  throw Error("optical identity synthetic control failed");
