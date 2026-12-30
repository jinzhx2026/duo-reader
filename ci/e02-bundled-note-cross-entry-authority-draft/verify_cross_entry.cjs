// Dormant public source review only. No product, simulator, workflow or store execution.
function verifyReview(A, R, raw, digest) {
  const need=(v,m)=>{if(!v)throw Error(m)};
  for(const [p,h] of Object.entries(A.pins)) need(digest(raw[p])===h,"pin "+p);
  need(JSON.stringify(A.pins)===JSON.stringify(R.pins),"F05 pins changed");
  const P=R.path, original=raw[P];let s=original,history=[];
  const replace=(v,a,b)=>{need(a&&v.split(a).length===2,"nonunique anchor");return v.replace(a,()=>b)};
  const invert=(v,es)=>{for(const [a,b] of [...es].reverse())v=replace(v,b,a);return v};
  function stage(es,post) {
    const before=s; es=es.map(e=>Array.isArray(e)?e:[e.before,e.after]);
    for(const [a,b] of es)s=replace(s,a,b);
    need(digest(s)===post&&invert(s,es)===before,"stage "+post);
    history.push(...es);
  }
  const m=JSON.parse(raw[R.manifest]);
  for(const op of m.plans[P].ops) {
    let es=JSON.parse(raw[op.recipe]);for(const k of op.ptr)es=es[k];
    if(op.slice)es=es.slice(...op.slice);stage(es,op.sha);
  }
  for(const path of R.follow) {
    const f=JSON.parse(raw[path]).files.find(x=>x.path===P);
    need(digest(s)===f.input_sha,"follow input "+path);stage(f.edits,f.output_sha);
  }
  const scope=JSON.parse(raw[R.scopeManifest]);
  need(digest(s)===scope.before_scope[P],"scope input");
  const side=raw[R.scope].split("diff --git a/"+P+" b/"+P);need(side.length===2,"scope boundary");
  const es=side[1].split(/^@@[^\n]*\n/m).slice(1).map(h=>[[" ","-"],[" ","+"]].map(prefix=>h.split("\n").filter(l=>prefix.includes(l[0])).map(l=>l.slice(1)+"\n").join("")));
  need(es.length===scope.scope_hunks[P],"scope count");stage(es,scope.after_scope[P]);
  need(digest(s)===R.input,"F05 input");stage([[R.before,R.after]],R.output);
  need(digest(s)===A.selectedStarExpected&&history.length===77&&invert(s,history)===original,"selected inverse");
  for(const [label,needle,count] of A.checks)need(s.split(needle).length-1===count,label);
  // Abstract expected route behavior, not a Swift or UI execution.
  for(const f of A.controls) {
    const actual={edit:f.unavailable?null:f.old?{quote:f.old.quote,subject:f.old.subject}:{quote:f.nav,subject:f.term},open:f.unavailable&&f.entry==="notes"?null:f.nav};
    need(JSON.stringify(actual)===JSON.stringify(f.expected),"route "+f.entry);
  }
  return {pins:Object.keys(raw).length,edits:history.length,selected:digest(s),selectors:A.checks.length,abstractRoutes:A.controls.length};
}
if(typeof module!=="undefined") {
  module.exports=verifyReview;
  if(require.main===module) {
    const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
    const root=fs.realpathSync(process.argv[2]), A=JSON.parse(fs.readFileSync(path.join(__dirname,"CROSS_ENTRY.review.json"),"utf8"));
    function read(p) {
      const absolute=path.resolve(root,p),resolved=fs.realpathSync(absolute);
      if(resolved!==absolute||!absolute.startsWith(root+path.sep)||!fs.statSync(absolute).isFile())throw Error("unsafe path "+p);
      const b=fs.readFileSync(absolute),s=b.toString("utf8");
      if(!Buffer.from(s,"utf8").equals(b))throw Error("invalid UTF8 "+p);return s;
    }
    const digest=s=>{const b=Buffer.from(s,"utf8");return crypto.createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex")};
    const recipe=read(A.f05Recipe.path);if(digest(recipe)!==A.f05Recipe.sha)throw Error("F05 recipe");
    const raw=Object.fromEntries(Object.keys(A.pins).map(p=>[p,read(p)]));
    console.log(JSON.stringify(verifyReview(A,JSON.parse(recipe),raw,digest)));
  }
}
