"use strict";
// Synthetic app-free comparison only. Fixture owners are relative labels:
// the real shelf/record/forwarding observers must be independently bound.
const A="e\u0301 passage。", B="👩‍🚀 exact。", page=A+"\n"+B;
const len=s=>encodeURIComponent(s).replace(/%[a-f\d]{2}/gi,"x").length;
const begin=len(A+"\n"), end=len(page);
const graphemes=new Intl.Segmenter("und",{granularity:"grapheme"});
const bounds=new Set([0,...Array.from(graphemes.segment(page),s=>len(page.slice(0,s.index+s.segment.length)))]);
const key="reader.sample.mist";
const base={mountedOwner:"fresh",recordOwner:"fresh",forwardOwner:"fresh",
  recordKey:key,edition:key,page:0,saved:B,quote:B,start:begin,end};
function check(x) {
  if (x.mountedOwner!=="fresh" || x.recordOwner!==x.mountedOwner ||
      x.forwardOwner!==x.mountedOwner || x.recordKey!==key ||
      x.edition!==key || x.page!==0) return "WRONG_OWNER";
  if (x.saved!==B || x.quote!==B) return "WRONG_LITERAL";
  if (!bounds.has(x.start) || !bounds.has(x.end) || x.start>=x.end) return "BAD_BOUNDARY";
  return x.start===begin && x.end===end ? "EXACT" : "WRONG_RANGE";
}
const controls=[
  [{}, "EXACT"],
  [{quote:A,start:0,end:len(A)}, "WRONG_LITERAL"],
  [{saved:A}, "WRONG_LITERAL"],
  [{recordOwner:"retired"}, "WRONG_OWNER"],
  [{forwardOwner:"retired"}, "WRONG_OWNER"],
  [{edition:"foreign"}, "WRONG_OWNER"],
  [{start:begin+4}, "BAD_BOUNDARY"],
  [{start:begin+1}, "BAD_BOUNDARY"],
  [{start:0,end:len(A)}, "WRONG_RANGE"],
  [{recordKey:"reader.sample.other"}, "WRONG_OWNER"],
  [{page:1}, "WRONG_OWNER"]
];
for (const [delta,want] of controls) {
  if (check({...base,...delta})!==want) throw Error("E02 cold synthetic fixture failed");
}
