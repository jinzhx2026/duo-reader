// Synthetic parser review only: no actual 27.3 transcript validation, command or hinge.
// Stock expected dimensions; fail closed on ambiguous display or section boundaries.
function parse(s){
 const rows=[];let row;
 for(const l of s.split(/\r?\n/)){
  const m=/^[ \t]*\((\d+)\) +([^\n:]+):[ \t]*$/.exec(l);
  if(m){row={id:m[1],panel:m[2].trim(),body:[]};if(!/^(0|[1-9]\d*)$/.test(row.id))return null;rows.push(row);continue}
  if(/^[ \t]*\(\d/.test(l))return null;
  if(row)row.body.push(l);
 }
 if(new Set(rows.map(x=>x.id)).size!==rows.length)return null;
 const map={};
 for(const [label,size] of [["LCD","1398,2034"],["LCD-1","2007,2853"]]){
  const r=rows.filter(x=>x.panel===label);
  if(r.length!==1)return null;
  const ids=r[0].body.filter(l=>/^\s*Screen ID:/.test(l));
  const px=r[0].body.filter(l=>/^\s*Pixel Size:/.test(l));
  if(ids.length!==1||px.length!==1||ids[0].trim()!=="Screen ID: "+r[0].id||px[0].trim().match(/^Pixel Size:\s*\{(\d+),\s*(\d+)\}$/)?.slice(1).join(",")!==size)return null;
  map[label]=r[0].id;
 }
 return map;
}
const a="(0) LCD:\n Screen ID: 0\n Pixel Size: {1398, 2034}\n(1) LCD-1:\n Screen ID: 1\n Pixel Size: {2007, 2853}\n";
const bad=[a+"(1) Other:\n",a.replace("(1)","(01)"),a.replace("Screen ID: 0","Screen ID: 0\n Screen ID: 1"),a.replace("Pixel Size: {1398, 2034}","Pixel Size: {1, 1}\n Pixel Size: {1398, 2034}"),a.replace("(1) LCD-1:","(1) LCD-1"),a.replace("Screen ID: 0","Screen ID: 1"),a.replace("(1) LCD-1:","(1) LCD:")];
if(!parse(a)||bad.some(x=>parse(x)))throw Error("display parser controls failed");
console.log("synthetic display parser controls: "+(bad.length+1));
