const old=x=>new Set(x.volumes.map(b=>b.id)).size===x.volumes.length&&new Set(x.bin.map(b=>b.id)).size===x.bin.length&&!x.volumes.some(b=>x.bin.some(q=>q.id===b.id));
const next=x=>old(x)&&new Set(x.groups).size===x.groups.length&&x.groups.includes("inbox")&&x.volumes.every(b=>x.groups.includes(b.group));
const cases=[
["healthy",{groups:["inbox","g"],volumes:[{id:"A",group:"g"}],bin:[]},true,true],
["duplicate group",{groups:["inbox","g","g"],volumes:[{id:"A",group:"g"}],bin:[]},true,false],
["missing inbox",{groups:["g"],volumes:[{id:"A",group:"g"}],bin:[]},true,false],
["orphaned live",{groups:["inbox"],volumes:[{id:"A",group:"g"}],bin:[]},true,false],
["archived deleted group",{groups:["inbox"],volumes:[],bin:[{id:"A",group:"g"}]},true,true],
["absent anchor legitimate",{groups:["inbox","x"],volumes:[{id:"A",group:"x"}],bin:[]},true,true],
["existing overlap",{groups:["inbox"],volumes:[{id:"A",group:"inbox"}],bin:[{id:"A",group:"g"}]},false,false]
];
for(const [name,x,a,b] of cases){if(old(x)!==a||next(x)!==b)throw Error(name)}
const x=cases[1][1];
const paths=x.groups.flatMap(g=>x.volumes.filter(b=>b.group===g).map(b=>b.id));
if(paths.join(",")!=="A,A")throw Error("duplicate not reproduced");
console.log('D10 GROUP IDENTITY MODEL: 7/7 + DUPLICATE SHELF PROJECTION');
