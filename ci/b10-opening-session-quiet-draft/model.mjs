// Independent sequence model, deliberately not SwiftUI, native animation, or lifecycle proof.
function ownerModel() {
  let serial = 0;
  let owner = { selection: ++serial, opening: null, opened: null, closing: null, returning: null, countCover:0, countSeat:0, countOpen:0 };
  return {owner,
    select(book) {
      if (owner.opening !== null || owner.opened !== null || owner.closing !== null) return null;
      owner.selection=++serial; owner.opening=book; return owner.selection;
    },
    open(ticket, book) {
      if(owner.selection!==ticket || owner.opening!==book || owner.opened!==null) return false;
      owner.opened=book; owner.opening=null; owner.countOpen++; return true;
    },
    close(ticket,book) {
      if(owner.selection!==ticket || owner.opened!==book || owner.opening!==null || owner.closing!==null) return false;
      owner.closing=book; return true;
    },
    cover(ticket,book) {
      if(owner.selection!==ticket || owner.closing!==book || owner.opened!==book || owner.opening!==null) return false;
      owner.opened=null; owner.countCover++; return true;
    },
    seat(ticket,book) {
      if(owner.selection!==ticket || owner.closing!==book || owner.opened!==null || owner.opening!==null) return false;
      owner.returning=book; owner.closing=null; owner.countSeat++; return true;
    },
  };
}
function localModel({os=false,quiet=false,looping=false,page=1,markedPage=1}={}) {
  let serial = 0;
  const st = {os,quiet,looping,page,markedPage, generation:null,prepared:false,latched:false,done:false,withdrawing:false,folding:false,expanded:false,count:0};
  const effective=()=>st.os||st.quiet;
  const quietGeneration=()=>!st.looping&&st.prepared&&st.latched&&!st.done?st.generation:null;
  const activeNormal=(g)=>st.generation===g&&g!==null&&st.prepared&&!st.done&&!st.looping&&!effective()&&!st.latched;
  function finish(g) { if(st.generation!==g||g===null||!st.prepared||st.done||st.looping)return false;st.done=true;st.count++;return true; }
  return {st,effective,quietGeneration,activeNormal,
    mount() {
      if(st.looping||st.generation!==null)return st.generation;
      st.generation=++serial;st.prepared=false;st.done=false;st.latched=effective();st.withdrawing=false;st.folding=false;st.expanded=false;
      return st.generation;
    },
    prepare(){st.prepared=true},
    settings(os,quiet) {
      st.os=os;st.quiet=quiet;
      if(effective()&&!st.looping&&st.generation!==null&&!st.done&&!st.latched){
        st.generation=++serial;st.latched=true;
      }
      return st.generation;
    },
    disappear(){ if (!st.looping){st.generation=null;st.prepared=false} },
    route(){return !st.looping&&(effective()||st.latched)?'static':'normal'},
    canRenderStatic(){return st.prepared&&st.latched},
    begin(g) {
      if(!activeNormal(g)||st.folding||st.withdrawing)return false;
      if(st.markedPage===st.page)st.withdrawing=true;else st.folding=true;
      return true;
    },
    withdrawComplete(g){if(!activeNormal(g)||!st.withdrawing)return false;st.folding=true;return true},
    foldComplete(g){if(!activeNormal(g)||!st.folding)return false;st.expanded=true;return true},
    expandComplete(g){return activeNormal(g)&&st.expanded&&finish(g)},
    staticComplete(g,cancelled=false){return !cancelled&&g!==null&&quietGeneration()===g&&finish(g)}
  }
}
export function run() {
 let out=[];
 function test(name,fn){try{out.push([name,fn()===true])}catch(e){out.push([name,false,String(e)])}}
 function ready(opts={}){const m=localModel(opts);const g=m.mount();m.prepare();return[m,g]}
 for(const os of [false,true])for(const q of [false,true])test(`initial OS=${os} quiet=${q} route`,()=>{
   let [m,g]=ready({os,quiet:q});return m.route()===(os||q?'static':'normal')&&((os||q)?m.quietGeneration()===g:m.activeNormal(g))
 })
 test("static not rendered before record preparation",()=>{let m=localModel({quiet:true}),g=m.mount();return !m.canRenderStatic()&&!m.staticComplete(g)})
 test("static handoff after actual ready only",()=>{let [m,g]=ready({quiet:true});return m.canRenderStatic()&&m.staticComplete(g)&&m.st.count===1})
 test("stationary preview retained through finish pending parent",()=>{let [m,g]=ready({quiet:true});return m.staticComplete(g)&&m.quietGeneration()===null&&m.canRenderStatic()})
 test("normal cannot run in quiet initial path",()=>{let [m,g]=ready({quiet:true});return !m.begin(g)&&!m.withdrawComplete(g)&&!m.foldComplete(g)&&!m.expandComplete(g)})
 test("normal remembered page withdraws before focus",()=>{let [m,g]=ready();return m.begin(g)&&m.st.withdrawing&&!m.st.folding&&m.withdrawComplete(g)&&m.foldComplete(g)&&m.expandComplete(g)&&m.st.count===1})
 test("normal unmarked citation uses focus without withdrawing old marker",()=>{let [m,g]=ready({page:2,markedPage:1});return m.begin(g)&&!m.st.withdrawing&&m.st.folding&&m.foldComplete(g)&&m.expandComplete(g)&&m.st.page===2})
 test("normal cannot complete before preparation",()=>{let m=localModel(),g=m.mount();return !m.begin(g)&&!m.expandComplete(g)})
 test("normal finish exactly once",()=>{let [m,g]=ready();m.begin(g);m.withdrawComplete(g);m.foldComplete(g);return m.expandComplete(g)&&!m.expandComplete(g)&&m.st.count===1})
 test("local reduction interrupts unfinished normal generation",()=>{let [m,g]=ready();m.begin(g);let n=m.settings(false,true);return n!==g&&m.route()==='static'&&!m.withdrawComplete(g)&&m.staticComplete(n)})
 test("system reduction interrupts fold completion",()=>{let [m,g]=ready({markedPage:2});m.begin(g);let n=m.settings(true,false);return !m.foldComplete(g)&&m.staticComplete(n)})
 test("reduction interrupts expansion completion",()=>{let [m,g]=ready();m.begin(g);m.withdrawComplete(g);m.foldComplete(g);let n=m.settings(true,false);return !m.expandComplete(g)&&m.staticComplete(n)})
 test("switching reduced off never restarts same opening",()=>{let [m,g]=ready();let n=m.settings(true,false);return m.settings(false,false)===n&&m.route()==='static'&&!m.begin(g)&&!m.begin(n)&&m.staticComplete(n)})
 test("second reduced source does not replace active quiet hold",()=>{let [m,g]=ready({quiet:true});return m.settings(true,true)===g&&m.settings(true,false)===g&&m.route()==='static'})
 test("cancelled quiet hold no handoff",()=>{let [m,g]=ready({quiet:true});return !m.staticComplete(g,true)&&m.st.count===0})
 test("same view duplicate appear does not reissue generation",()=>{let [m,g]=ready();return m.mount()===g&&m.st.prepared})
 test("disappearance revokes normal completion",()=>{let [m,g]=ready();m.begin(g);m.withdrawComplete(g);m.foldComplete(g);m.disappear();return !m.expandComplete(g)})
 test("disappearance revokes quiet completion",()=>{let [m,g]=ready({quiet:true});m.disappear();return !m.staticComplete(g)&&!m.canRenderStatic()})
 test("remount same selection issues fresh local generation",()=>{let [m,g]=ready({quiet:true});m.disappear();let n=m.mount();m.prepare();return n!==g&&!m.staticComplete(g)&&m.staticComplete(n)})
 test("actual new mount can choose normal when reduction now off",()=>{let [m,g]=ready({quiet:true});m.disappear();m.settings(false,false);let n=m.mount();m.prepare();return n!==g&&m.route()==='normal'&&!m.staticComplete(g)&&m.activeNormal(n)})
 test("looping lab stays on original timeline/no handoff",()=>{let m=localModel({quiet:true,looping:true}),g=m.mount();m.prepare();return g===null&&m.route()==='normal'&&!m.begin(g)&&!m.staticComplete(g)})
 test("page and marker unaffected by reduction and handoff",()=>{let [m,g]=ready({quiet:true,page:7,markedPage:7});return m.staticComplete(g)&&m.st.page===7&&m.st.markedPage===7})
 test("duplicate pick cannot supersede active opening",()=>{let m=ownerModel(),g=m.select("A");return m.select("A")===null&&m.open(g,"A")})
 test("different book old opening rejected",()=>{let m=ownerModel(),g=m.select("A");return !m.open(g,"B")&&m.open(g,"A")})
 test("old opening completion accepted once",()=>{let m=ownerModel(),g=m.select("A");return m.open(g,"A")&&!m.open(g,"A")&&m.owner.countOpen===1})
 test("closing requires current opened session",()=>{let m=ownerModel(),g=m.select("A");return !m.close(g,"A")&&m.open(g,"A")&&m.close(g,"A")&&!m.close(g,"A")})
 test("jacket seat before cover rejected",()=>{let m=ownerModel(),g=m.select("A");m.open(g,"A");m.close(g,"A");return !m.seat(g,"A")&&m.cover(g,"A")&&m.seat(g,"A")})
 test("cover and seat callbacks each accepted once",()=>{let m=ownerModel(),g=m.select("A");m.open(g,"A");m.close(g,"A");return m.cover(g,"A")&&!m.cover(g,"A")&&m.seat(g,"A")&&!m.seat(g,"A")&&m.owner.countCover===1&&m.owner.countSeat===1})
 test("same book reopened rejects old reader close",()=>{let m=ownerModel(),g=m.select("A");m.open(g,"A");m.close(g,"A");m.cover(g,"A");m.seat(g,"A");let n=m.select("A");m.open(n,"A");return n!==g&&!m.close(g,"A")&&m.close(n,"A")})
 test("same book reopened rejects old opening and jacket completions",()=>{let m=ownerModel(),g=m.select("A");m.open(g,"A");m.close(g,"A");m.cover(g,"A");m.seat(g,"A");let n=m.select("A");return !m.open(g,"A")&&m.open(n,"A")&&m.close(n,"A")&&!m.cover(g,"A")&&m.cover(n,"A")&&!m.seat(g,"A")&&m.seat(n,"A")&&m.owner.countCover===2&&m.owner.countSeat===2})
 test("old covered callback cannot clear different book",()=>{let m=ownerModel(),g=m.select("A");m.open(g,"A");m.close(g,"A");m.cover(g,"A");m.seat(g,"A");let n=m.select("B");m.open(n,"B");return !m.cover(g,"A")&&m.owner.opened==="B"})
 return out;
}
const results=run(); console.log(results); if(results.some(([,ok])=>!ok)) throw Error("model failure")
