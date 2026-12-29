// Independent synthetic graph policy model; not the Swift implementation.
const sample = new Set(["灯塔","栈桥","信封","潮汐","邮戳","航线","值班簿","雾港","河道","泥沙","流速","河湾","沙洲","水位","地图","堤岸","地平线","星光","北极星","地球自转","星轨","银河","光年","暗适应","等高线","比例尺","投影","山谷","图例"]);
const glossary = ["苹果","番茄","西红柿","光合作用","Photosynthesis"];
const exactGlossary = ["苹果是一种水果。","苹果是一家科技公司。","番茄又称西红柿。","西红柿又称番茄。","光合作用的英文是 photosynthesis。","Photosynthesis means 光合作用。"];
const key = "owned."+"a".repeat(64);
const rev = "import-1:"+"a".repeat(64);
const full = "灯塔照着远处。河道绕过村庄。";
const source = {key,rev,paragraph:7,full,admitted:true};
const valid = {text:"我的个人笔记 番茄",important:true,quote:full,subject:"灯塔",rev};
const legacy = {...valid,quote:"灯塔照着远处。",rev:null};
const noteMeta = (row,note)=>note && note.rev===row.rev && note.quote===row.full
    ? {text:note.text,important:note.important,rank:note.subject}
    : null;
function project(row,note) {
    if (!row.admitted) return {graph:null,personal:note?{text:note.text,important:note.important}:null};
    const terms=[...new Set([...sample,...(exactGlossary.includes(row.full)?glossary:[])])].filter(t=>row.full.includes(t));
    const n=noteMeta(row,note);
    const meta=n?{...n,rank:terms.includes(n.rank)?n.rank:null}:null;
    return {graph:{key:row.key,rev:row.rev,paragraph:row.paragraph,full:row.full,terms,note:meta},personal:note&&!n?{text:note.text,important:note.important}:null};
}
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function sourceLines(full) {
    let lines=[], part="";
    for (const ch of full) {
        part+=ch;
        if ("。！？!?\n".includes(ch)) {
            if (part.trim()) lines.push(part.trim());
            part="";
        }
    }
    if (part.trim()) lines.push(part.trim());
    return lines;
}
function gate(witness,current,topic,rawBefore,rawAfter,kind="topic",hitCount=1) {
    if (!witness.graph || !current.graph || !equal(witness.graph,current.graph) ||
        !equal(witness.annotation,current.annotation) || rawBefore!==rawAfter ||
        !topic.length || (kind!=="topic" && hitCount!==1)) return false;
    const g=current.graph;
    if (kind==="topic") return g.terms.includes(topic) && g.full.includes(topic);
    if (kind==="excerpt") return sourceLines(g.full).includes(topic) && g.full.includes(topic);
    if (kind==="fullRow") return g.full===topic;
    return false;
}
function rank(g,t) { return g.note?.rank===t ? (g.note.important?3:g.note.text?2:0) : 0; }
function result(name,value) { return [name,!!value]; }
function run(){
  const admitted=project(source,valid), old=project(source,legacy);
  const A={...admitted,annotation:valid}, deleted={...project(source,null),annotation:null};
  const decomposed={...source,full:full+" e\u0301"};
  const noteNFC={...valid,quote:full+" é"};
  const wrongSubject=project(source,{...valid,subject:"番茄"});
  const glossaryExact=project({...source,full:"番茄又称西红柿。"},null);
  const glossaryElse=project({...source,full:"番茄摆在桌上。"},null);
  const changed={...project(source,{...valid,text:"新笔记"}),annotation:{...valid,text:"新笔记"}};
  const mention={...project({...source,full:"河道边有苹果。"},null),annotation:null};
  return [
    result("both canonical topics survive partial historical note",old.graph.terms.includes("灯塔")&&old.graph.terms.includes("河道")),
    result("legacy note private only",old.graph.note===null&&old.personal.text===legacy.text&&!Object.hasOwn(old.personal,"quote")),
    result("graph input no note quote",!Object.hasOwn(admitted.graph.note,"quote")),
    result("valid note source complete unchanged",admitted.graph.full===full),
    result("rank only selected literal topic",rank(admitted.graph,"灯塔")===3&&rank(admitted.graph,"河道")===0),
    result("personal words do not grant glossary term",!admitted.graph.terms.includes("番茄")),
    result("nonliteral subject has no rank",wrongSubject.graph.note.rank===null&&wrongSubject.graph.terms.includes("河道")),
    result("unadmitted note-only private fallback",project({...source,admitted:false},valid).graph===null&&project({...source,admitted:false},valid).personal.text===valid.text),
    result("NFD/NFC byte inequality removes note metadata",project(decomposed,noteNFC).graph.note===null),
    result("exact glossary endpoints",glossaryExact.graph.terms.includes("番茄")&&glossaryExact.graph.terms.includes("西红柿")),
    result("ordinary mention no glossary grant",!glossaryElse.graph.terms.includes("番茄")),
    result("fresh unchanged accepted",gate(A,A,"河道","raw","raw")),
    result("stale current deletion rejected",!gate(A,deleted,"河道","raw","raw")),
    result("stale edited note rejected",!gate(A,changed,"河道","raw","raw")),
    result("mismatched source rejected",!gate(A,{graph:null,annotation:null},"河道","raw","raw")),
    result("nonliteral gate topic refused",!gate(A,A,"番茄","raw","raw")),
    result("later cross-book raw change refused",!gate(A,A,"河道","raw0","raw1")),
    result("same text partial note remains private",project(source,{...valid,quote:"河道绕过村庄。"}).personal.text===valid.text),
    result("unadmitted literal topic denied even inside current row",!gate(mention,mention,"苹果","raw","raw","topic")),
    result("actual line with unadmitted word remains an excerpt, not topic",gate(mention,mention,"河道边有苹果。","raw","raw","excerpt")&&!gate(mention,mention,"河道边有苹果。","raw","raw","topic")),
    result("excerpt accepts exact source line",gate(A,A,"河道绕过村庄。","raw","raw","excerpt")),
    result("excerpt rejects arbitrary literal substring",!gate(A,A,"河道绕过","raw","raw","excerpt")),
    result("excerpt rejects complete two-line row as one line",!gate(A,A,full,"raw","raw","excerpt")),
    result("full-row note context accepts exact canonical bytes",gate(A,A,full,"raw","raw","fullRow")),
    result("full-row note context refuses partial source",!gate(A,A,"河道绕过村庄。","raw","raw","fullRow")),
    result("non-topic paired request refused",!gate(A,A,full,"raw","raw","fullRow",2)&&!gate(A,A,"河道绕过村庄。","raw","raw","excerpt",2)),
    result("request kind distinguishes otherwise identical context",!equal({kind:"topic",context:"河道"},{kind:"excerpt",context:"河道"})),
    result("exact context identity distinguishes canonical Unicode variants",!equal({kind:"excerpt",context:"e\u0301"},{kind:"excerpt",context:"é"}))
  ];
}
const results=run(); console.log(results); if(results.some(([,ok])=>!ok))throw Error("synthetic model failed");
