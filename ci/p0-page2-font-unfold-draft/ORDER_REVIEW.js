// Dormant P0 ordered-capture review. Synthetic observations only, no recorder/host/native I/O.
const METHOD="DuoReaderUITests/ShelfAtlasTests/testShelfPage2FontNativeUnfold()";
const SUBJECT="page-2/ink-1-0";
const ID=["run","udid","boot","appPid","appStart","subject","method"];
const C=["map","request","ready","release","beforeFont","fontAction","afterFont","result","stopRequest","reap"];
const I=["mapping","request","ready","release","hinge","settled","result","stopRequest","reap"];
const A=[...ID,"coverDisplay","innerDisplay"];
const keys=(object, names)=>{
    if(!object||typeof object!=="object"||Object.getPrototypeOf(object)!==Object.prototype||
       Reflect.ownKeys(object).length!==names.length)return false;
    return names.every(k=>{const d=Object.getOwnPropertyDescriptor(object,k);return d&&d.enumerable&&"value" in d;});
};
const token=x=>typeof x==="string"&&x.length>0&&x.length<=192&&!/[\u0000-\u001f]/.test(x);
const ordered=(t)=>t.every((x,i)=>Number.isSafeInteger(x)&&x>=0&&(!i||t[i-1]<x));
function admit(cover,inner,authority){
    const verdict=structural=>({structural,visualReview:"pending",synchronizedTransition:false});
    if(!keys(authority,A)||!A.every(k=>token(authority[k]))||authority.subject!==SUBJECT||authority.method!==METHOD||
       authority.coverDisplay===authority.innerDisplay||
       !keys(cover,[...ID,...C,"stem","panel","display","exit","originalPresent","anchor","pointsBefore","pointsAfter"])||
       !keys(inner,[...ID,...I,"stem","panel","display","exit","originalPresent","anchor","stillClosedAtReady","nativeActuationObserved","synchronizedClaim"]))return verdict(false);
    const good=ID.every(k=>cover[k]===authority[k]&&inner[k]===authority[k])&&
        cover.stem==="p0-font-cover"&&inner.stem==="p0-font-unfold-inner"&&cover.panel==="LCD"&&inner.panel==="LCD-1"&&
        cover.display===authority.coverDisplay&&inner.display===authority.innerDisplay&&
        cover.exit===0&&inner.exit===0&&cover.originalPresent===true&&inner.originalPresent===true&&
        cover.anchor===2&&inner.anchor===2&&cover.pointsBefore===20&&cover.pointsAfter===22&&
        inner.stillClosedAtReady===true&&inner.nativeActuationObserved===true&&inner.synchronizedClaim===false&&
        ordered([...C.map(k=>cover[k]),...I.map(k=>inner[k])]);
    return verdict(good);
}
function fixture(){
    const ids={run:"r1",udid:"d1",boot:"b1",appPid:"p1",appStart:"s1",subject:SUBJECT,method:METHOD};
    const authority={...ids,coverDisplay:"mapped-cover",innerDisplay:"mapped-inner"};
    const cover={...ids,...Object.fromEntries(C.map((k,i)=>[k,i+1])),stem:"p0-font-cover",panel:"LCD",
        display:authority.coverDisplay,exit:0,originalPresent:true,anchor:2,pointsBefore:20,pointsAfter:22};
    const inner={...ids,...Object.fromEntries(I.map((k,i)=>[k,i+C.length+1])),stem:"p0-font-unfold-inner",panel:"LCD-1",
        display:authority.innerDisplay,exit:0,originalPresent:true,anchor:2,stillClosedAtReady:true,nativeActuationObserved:true,synchronizedClaim:false};
    return [cover,inner,authority];
}
const controls=[
    ["positive",()=>{},true],
    ["release before ready",c=>c.release=c.ready],
    ["font before release",c=>c.fontAction=c.release],
    ["inner maps before cover reaped",(c,i)=>i.mapping=c.reap-1],
    ["hinge before inner ready",(_,i)=>i.hinge=i.ready-1],
    ["inner starts already open",(_,i)=>i.stillClosedAtReady=false],
    ["injected or absent hinge",(_,i)=>i.nativeActuationObserved=false],
    ["display alias",(c,i)=>i.display=c.display],
    ["wrong panel",(_,i)=>i.panel="LCD"],
    ["cross-run",(_,i)=>i.run="r2"],
    ["cross-device",(_,i)=>i.udid="d2"],
    ["same UDID reboot",(_,i)=>i.boot="b2"],
    ["same app PID with reused start",(_,i)=>i.appStart="s2"],
    ["wrong subject",(_,i)=>i.subject="page-1/ink-0-0"],
    ["metadata says wrong active page",(_,i)=>i.anchor=1],
    ["same reported font",c=>c.pointsAfter=20],
    ["nonzero recorder exit",(_,i)=>i.exit=2],
    ["missing original",c=>c.originalPresent=false],
    ["overclaim synchronization",(_,i)=>i.synchronizedClaim=true],
    ["unknown optical grant",(_,i)=>i.optical="verified"],
    ["fractional host time",c=>c.ready=3.5]
];
for(const [name,mutate,want=false] of controls){
    const [cover,inner,authority]=fixture();
    mutate(cover,inner,authority);
    const out=admit(cover,inner,authority);
    if(out.structural!==want||out.visualReview!=="pending"||out.synchronizedTransition!==false)throw Error(name);
}
console.log("P0_SEQUENTIAL_RECORDING_CONTROLS_OK "+controls.length);
