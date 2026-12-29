// Review only. Run with node. Invented metadata; no pixels, IO, or optical verdict.
const a={run:"same",commit:"fixed",clip:"02-epub8-cold",original:"digest",map:"calibrated",stream:[10,20,30,40,50,60],windows:[[10,20],[30,40],[50,60]],surface:[0,0,390,600]};
const rows=["pre-terminate","post-reopen","stable-tail"].map((phase,i)=>({phase,pts:[20,40,60][i],viewport:[0,0,390,600]}));
const base={run:a.run,commit:a.commit,clip:a.clip,original:a.original,map:a.map,rows};
function qualify(r){return ["run","commit","clip","original","map"].every(k=>r[k]===a[k])&&r.rows.length===3&&r.rows.every((x,i)=>x.phase===rows[i].phase&&Number.isSafeInteger(x.pts)&&a.stream.includes(x.pts)&&x.pts>=a.windows[i][0]&&x.pts<=a.windows[i][1]&&JSON.stringify(x.viewport)===JSON.stringify(a.surface));}
const tests=[[()=>{},true],[r=>r.run="other",false],[r=>r.original="other",false],[r=>r.map="not-bound",false],[r=>r.rows[1].pts=35,false],[r=>r.rows[1].pts=50,false],[r=>r.rows[2].viewport[1]=1,false],[r=>r.rows.reverse(),false]];
for(const [m,w] of tests){let r=JSON.parse(JSON.stringify(base));m(r);if(qualify(r)!==w)throw Error("control");}
console.log("EPUB8 OPTICAL INTAKE MODEL 8/8; VISUAL REVIEW PENDING");
