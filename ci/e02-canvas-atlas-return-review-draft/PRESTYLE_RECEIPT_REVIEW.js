// Synthetic fixture receipt reducer; never ingest product data.
"use strict";
(() => {
  const literal = "e\u0301👩‍🚀。";
  const original = "甲" + literal + "乙";
  const hex = s => encodeURIComponent(s).replace(/%([0-9a-f]{2})|([^%])/gi,
    (_, byte, ascii) => byte ? byte.toLowerCase() : ascii.charCodeAt(0).toString(16).padStart(2,"0"));
  const identity = { operation:"t1", edition:"fixture-a", page:1 };
  const needle = hex(literal);
  const utf8 = s => hex(s).match(/../g) || [];
  const segmenter = new Intl.Segmenter("und",{granularity:"grapheme"});
  function evaluate(events, pageBytes) {
    if (typeof pageBytes !== "string" || pageBytes.length > 96 || events.length > 8) return "UNKNOWN";
    const ordered = events.filter(e => e.operation === identity.operation && e.render !== "preview");
    if (ordered.length !== 3 || ordered.some((e,i) => e.stage !== ["tap","forwarded","prestyle"][i])) return "UNKNOWN";
    if (ordered.some(e => e.edition !== identity.edition || e.page !== identity.page)) return "WRONG_IDENTITY";
    if (ordered.slice(0,2).some(e => e.literalUTF8Hex !== needle)) return "WRONG_LITERAL";
    const e = ordered[2];
    if(e.beforeStyle !== true) return "UNKNOWN";
    const bytes = utf8(pageBytes);
    const boundary = new Set([0]);
    let n = 0;
    for(const {segment} of segmenter.segment(pageBytes)) { n += utf8(segment).length; boundary.add(n); }
    const len = needle.length/2;
    let hits = 0;
    for(let i=0;i+len<=bytes.length;i++) if(boundary.has(i) && boundary.has(i+len) && bytes.slice(i,i+len).join("") === needle) hits++;
    if(e.matches !== hits) return "UNKNOWN";
    if(hits === 0) return "NO_MATCH";
    if(hits > 1) return "AMBIGUOUS";
    if(!Number.isSafeInteger(e.start) || !Number.isSafeInteger(e.end) || e.start < 0 ||
        e.end <= e.start || e.end > bytes.length || (e.end-e.start)!==len ||
        !boundary.has(e.start) || !boundary.has(e.end) || e.applied !== true) return "UNKNOWN";
    return bytes.slice(e.start,e.end).join("") === needle ? "EXACT" : "WRONG_LITERAL";
  }
  const row = (stage,attrs={}) => ({...identity,stage,...attrs});
  const exact = [row("tap",{literalUTF8Hex:needle}),row("forwarded",{literalUTF8Hex:needle}),
      row("prestyle",{start:3,end:3+needle.length/2,matches:1,beforeStyle:true,applied:true})];
  const modify=(i,props)=>exact.map((e,j)=>i===j?{...e,...props}:e);
  const alias = "é👩‍🚀。";
  const cases = [
    [exact, original,"EXACT"],
    [modify(1,{literalUTF8Hex:hex(alias)}),original,"WRONG_LITERAL"],
    [modify(2,{start:3,end:3+needle.length/2}),"甲a"+"b".repeat(needle.length/2-1)+literal+"乙","WRONG_LITERAL"],
    [modify(1,{edition:"fixture-b"}),original,"WRONG_IDENTITY"],
    [modify(2,{matches:0,applied:false}),"甲"+alias+"乙","NO_MATCH"],
    [modify(2,{matches:2,applied:false}),original+literal,"AMBIGUOUS"],
    [modify(2,{start:4}),original,"UNKNOWN"],
    [modify(2,{beforeStyle:false}),original,"UNKNOWN"],
    [modify(1,{operation:"stale"}),original,"UNKNOWN"],
    [[row("prestyle",{render:"preview"}),...exact],original,"EXACT"],
    [[...exact,exact[2]],original,"UNKNOWN"]
  ];
  cases.forEach(([events, page, expected],i)=>{if(evaluate(events,page)!==expected) throw Error("E02_RECEIPT_FIXTURE_CASE_"+(i+1)+"_FAIL");});
  console.log("E02_SYNTHETIC_PRESTYLE_RECEIPT_OK=11");
})();