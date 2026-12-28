const row=(id,group,source)=>({id,group,...(source?{source:null}:{})});
const groups=[{id:"inbox",name:"待整理",words:[]},{id:"geography",name:"地理",words:["河流"]}];
const rows=[row("A","inbox",false),row("B","geography",true)];
const cases=[
["absent",groups,rows,undefined,true,true],
["null",groups,rows,null,true,true],
["empty",groups,rows,[],true,false],
["duplicate",groups.concat(groups[1]),rows,undefined,false,true],
["missing inbox",[groups[1]],[row("A","geography",false),rows[1]],undefined,false,true],
["orphan",groups,[rows[0],row("B","legacy-missing",true)],undefined,false,true]];
const predicate=x=>new Set(x.groups.map(g=>g.id)).size===x.groups.length&&x.groups.some(g=>g.id==="inbox")&&x.volumes.every(b=>x.groups.some(g=>g.id===b.group));
for(const [name,gs,rs,removed,ok,nil] of cases){
 let raw=JSON.stringify({groups:gs,volumes:rs,automatic:false,...(removed===undefined?{}:{removed})});
 const x=JSON.parse(raw);
 if(predicate(x)!==ok || (x.removed==null)!==nil || (x.removed??[]).length!==0||x.volumes.some(b=>b.source!=null))throw Error(name);
 if(JSON.stringify(x)!==raw)throw Error("roundtrip "+name);
}
const deleted=JSON.parse(JSON.stringify({groups,volumes:rows,removed:[{book:{id:"C",group:"deleted"},position:0}]}));
if(!predicate(deleted)||deleted.removed[0].book.group!=="deleted")throw Error("archived old group");
console.log('D10 SERIALIZED LEGACY MODEL 7/7; NO SWIFT');
