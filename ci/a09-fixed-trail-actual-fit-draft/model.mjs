// Abstract finite-size acceptance policy only. This is NOT a SwiftUI renderer or measured font.
export function verify() {
  const base = {side:true,second:false,compact:false,w:320,h:120,iw:210,ih:96};
  const eligible = x => x.side && !x.second && !x.compact &&
    Number.isFinite(x.w) && Number.isFinite(x.h) && x.w > 12 && x.h > 90;
  const select = x => eligible(x) && x.iw <= x.w && x.ih <= x.h;
  const checks = [
    ["full trail fits", {}, true],
    ["exact ideal dimensions fit", {iw:320,ih:120}, true],
    ["height threshold alone is insufficient", {h:91,ih:104}, false],
    ["scaled caption exceeds spare height", {h:140,ih:151}, false],
    ["ideal width exceeds spare width", {iw:321}, false],
    ["complete names too wide", {w:240,iw:256}, false],
    ["one point over ideal height", {ih:121}, false],
    ["strict established height gate", {h:90,ih:60}, false],
    ["trace width floor", {w:12,iw:8}, false],
    ["nonfinite actual width", {w:Infinity}, false],
    ["nonfinite actual height", {h:NaN}, false],
    ["right leaf", {second:true}, false],
    ["stacked or single topology", {side:false}, false],
    ["compact leaf", {compact:true}, false],
    ["same width and enough spare height", {w:240,h:140,iw:240,ih:100}, true]
  ];
  const result = checks.map(([name,change,expected]) => [name,select({...base,...change})===expected]);
  const mutants = [
    ["old static gate accepts overflow", eligible({...base,h:91,ih:104}) && !select({...base,h:91,ih:104})],
    ["width-only invalidly accepts tall content", eligible({...base,ih:121}) && !select({...base,ih:121})],
    ["height-only invalidly accepts wide content", eligible({...base,iw:321}) && !select({...base,iw:321})],
    ["dropping strict height gate changes behavior", 60 <= 90 && !select({...base,h:90,ih:60})],
    ["dropping left-only gate changes behavior", base.iw<=base.w && base.ih<=base.h && !select({...base,second:true})]
  ];
  return [...result,...mutants];
}
const results = verify();
if (results.some(([,ok])=>!ok)) throw new Error(JSON.stringify(results));
console.log(results.length + " abstract fit-policy controls passed; no measured SwiftUI size.");
