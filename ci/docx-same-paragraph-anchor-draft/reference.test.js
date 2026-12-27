const assert=require('node:assert/strict'), f=require('./fixture.json');
const b=s=>Buffer.byteLength(s,'utf8');
const graphemes=s=>Array.from(new Intl.Segmenter('zh',{granularity:'grapheme'}).segment(s),x=>x.segment);
function seams(text) {
 let n=0;return [0,...graphemes(text).map(g=>n+=b(g))];
}
const row=f.rows[1], borders=seams(row);
function plan({legacy=1,citation=null,exact=true,revision=f.revision,book=f.archiveDigest,anchor,part}) {
 if(citation!==null)return ['citation',citation];
 const fallback=['legacy',legacy];
 if(!exact||!anchor||!part||anchor.rev!==revision||anchor.book!==book||anchor.version!==1||
    anchor.row!==legacy||part[0]!==anchor.start||part[1]!==anchor.end||
    !(anchor.start<=anchor.point&&anchor.point<anchor.end))return fallback;
 const permitted=seams(f.rows[anchor.row]||'');
 return [anchor.start,anchor.end,anchor.point].every(n=>permitted.includes(n))?['exact',anchor.point]:fallback;
}
const at=[...borders].find(x=>x>f.b[0]+24);
const A={row:1,book:f.archiveDigest,rev:f.revision,version:1,start:f.a[0],end:f.a[1],point:0};
const B={...A,start:f.b[0],end:f.b[1],point:at};
function wrap(width,byte) {
 const char=borders.indexOf(byte); return [Math.floor(char/width), char%width, borders[char]];
}
assert.equal(A.row,B.row); assert.notEqual(A.start,B.start);
const emoji=b(row.slice(0,row.indexOf('🧭')));
const combining=b(row.slice(0,row.lastIndexOf('e\u0301')));
const checks=[
 [plan({anchor:A,part:f.a}),['exact',0]],
 [plan({anchor:B,part:f.b}),['exact',at]],
 [plan({anchor:B,part:f.a}),['legacy',1]],
 [plan({anchor:B,part:f.b,citation:0}),['citation',0]],
 [plan({anchor:B,part:f.b,exact:false}),['legacy',1]],
 [plan({anchor:B,part:f.b,legacy:0}),['legacy',0]],
 [plan({anchor:B,part:f.b,revision:'NFC normalization changes ordered source'}),['legacy',1]],
 [plan({anchor:B,part:f.b,book:'other'}),['legacy',1]],
 [plan({anchor:{...B,point:emoji+1},part:f.b}),['legacy',1]],
 [plan({anchor:{...B,point:combining+1},part:f.b}),['legacy',1]],
 [plan({anchor:{...B,version:2},part:f.b}),['legacy',1]],
 [plan({anchor:{...B,point:B.end},part:f.b}),['legacy',1]],
 [wrap(8,at)[2],wrap(25,at)[2]],
 [wrap(8,at)[0]===wrap(25,at)[0],false],
 [Buffer.from(row).subarray(...f.a).toString()===Buffer.from(row).subarray(...f.b).toString(),false]
];
checks.forEach(([actual,expected])=>assert.deepEqual(actual,expected));
console.log(checks.length+'/15 byte, grapheme, two-sentence and synthetic wrap reference checks PASS', at, wrap(8,at), wrap(25,at));
