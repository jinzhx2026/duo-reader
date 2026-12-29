// Independent read-owner abstraction. No app/Swift/storage or actor simulation.
class Owner {
  constructor(samples = ["sample"]) {
    this.samples = [...samples]; this.rev = 1; this.active = true; this.reload = 0;
    this.loadSerial = 0; this.routeSerial = 0; this.loadID = null; this.routeID = null;
    this.snapshot = null; this.resolved = null; this.ever = false; this.focus = null;
    this.graph = [...samples]; this.navigated = []; this.sampleWrites = 0;
    this.importWrites = 0; this.routeUnavailable = false;
  }
  request() { return [this.rev, this.active, this.reload] }
  same(a,b) { return JSON.stringify(a) === JSON.stringify(b) }
  ready() { return this.active && this.same(this.request(), this.resolved) }
  begin(req = this.request()) {
    if (!this.same(req, this.request())) return null;
    const id = ++this.loadSerial; this.loadID = id; this.routeID = null;
    this.snapshot = null; this.resolved = null;
    return req[1] ? {id, req} : null;
  }
  complete(token, snapshot, cancelled=false) {
    if (cancelled || !token || token.id !== this.loadID || !this.same(token.req,this.request())) return false;
    const prior = this.ever ? this.focus : null;
    this.snapshot = snapshot;
    this.graph = [...this.samples, ...(snapshot?.rows ?? [])];
    this.focus = prior === null ? (this.graph[0] ?? null) : (this.graph.includes(prior) ? prior : "unavailable");
    this.ever = true; this.resolved = token.req;
    return true;
  }
  sampleSave(sample) { this.sampleWrites++; this.samples.push(sample) }
  body(tab) {
    if (!this.ready()) return "waiting";
    if (tab === "notes") return { private: this.snapshot?.personal ?? [], unavailable: this.snapshot?.unavailable ?? [], graph: this.graph };
    return this.graph.length ? "graph" : "empty";
  }
  gate(hit, kind, subject, quote) {
    if (!hit.owned) return true;
    if (!this.ready() || !this.snapshot || !hit.witness) return false;
    if (kind === "topic") return hit.terms.includes(subject) && hit.topicQuote === quote;
    if (kind === "excerpt") return hit.lines.includes(quote);
    if (kind === "fullRow") return hit.full === quote;
    return false;
  }
  start(hit, kind, subject, quote) {
    if (!hit.owned) {
      this.routeID = null; this.loadID = null; this.navigated.push(hit.id); return null;
    }
    if (!this.ready() || !this.snapshot) return null;
    if (kind === "topic" && (!subject || quote !== hit.topicQuote)) return null;
    const route = ++this.routeSerial;
    this.routeID = route; this.routeUnavailable = false;
    return {id: route, snap: this.snapshot.id, hit,kind,subject,quote};
  }
  retire() { this.routeID = null; this.loadID = null }
  finish(token, valid, cancelled=false) {
    if (!token || cancelled || token.id !== this.routeID || !this.ready() || this.snapshot?.id !== token.snap) return false;
    this.routeID = null;
    if (!valid || !this.gate(token.hit,token.kind,token.subject,token.quote)) {
      this.routeUnavailable = true; this.reload++; return false;
    }
    this.loadID = null; this.navigated.push(token.hit.id); return true;
  }
  note(hit,kind,subject,quote) {
    if (hit.owned) return this.start(hit,kind,subject,quote);
    this.routeID = null; this.sampleWrites++; return null;
  }
}
const a={owned:true,id:"owned.a#0",witness:true,terms:["灯塔","河道"],full:"灯塔照着远处。河道绕过村庄。",lines:["灯塔照着远处。","河道绕过村庄。"],topicQuote:"灯塔照着远处。"};
const b={...a,id:"owned.b#0",full:"灯塔在海边。",lines:["灯塔在海边。"],topicQuote:"灯塔在海边。",terms:["灯塔"]};
const sample={owned:false,id:"sample#0"};
const snap=(id,rows=[],personal=[],unavailable=[])=>({id,rows,personal,unavailable});
function opened(s=snap("A",[a.id])) { const o=new Owner(); o.complete(o.begin(),s); return o }
function run() {
 const tests=[];
 const t=(name,fn)=>tests.push([name,Boolean(fn())]);
 t("initial loading does not expose prior graph",()=>new Owner().body("sky")==="waiting");
 t("stale older load cannot overwrite newer",()=>{let o=new Owner(),x=o.begin();o.rev=2;let y=o.begin();return o.complete(y,snap("B",[b.id]))&&!o.complete(x,snap("A",[a.id]))&&o.snapshot.id==="B"});
 t("same revision retry has exclusive generation",()=>{let o=new Owner(),x=o.begin(),y=o.begin();return !o.complete(x,snap("A"))&&o.complete(y,snap("B"))});
 t("cancelled load cannot resolve",()=>{let o=new Owner(),x=o.begin();return !o.complete(x,snap("A"),true)&&!o.ready()});
 t("revision invalidates old display even before reload",()=>{let o=opened();o.rev++;return o.body("notes")==="waiting"});
 t("scene inactive invalidates display and no source loading",()=>{let o=opened();o.active=false;return o.begin()===null&&o.body("sky")==="waiting"});
 t("old inactive request cannot publish after resume",()=>{let o=new Owner(),x=o.begin();o.active=false;o.begin();o.active=true;let y=o.begin();return !o.complete(x,snap("A"))&&o.complete(y,snap("B"))});
 t("nil verification is sample-only, not stale imports",()=>{let o=opened();o.rev++;return o.complete(o.begin(),null)&&o.ready()&&o.snapshot===null&&o.graph.length===o.samples.length});
 t("latest sample save survives source await",()=>{let o=new Owner(),x=o.begin();o.sampleSave("new-sample");return o.complete(x,snap("A",[a.id]))&&o.graph.includes("new-sample")});
 t("first resolution takes real graph initial focus",()=>{let o=new Owner([]);o.focus="placeholder";return o.complete(o.begin(),snap("A",[a.id]))&&o.focus===a.id});
 t("later focus retained when source still exists",()=>{let o=opened();o.focus=a.id;o.rev++;return o.complete(o.begin(),snap("B",[b.id,a.id]))&&o.focus===a.id});
 t("lost focus does not silently relabel source",()=>{let o=opened();o.focus=a.id;o.rev++;return o.complete(o.begin(),snap("B",[b.id]))&&o.focus==="unavailable"});
 t("private-only notes reachable with empty graph",()=>{let o=new Owner([]);o.complete(o.begin(),snap("P",[],["private words"]));return o.body("sky")==="empty"&&o.body("notes").private[0]==="private words"});
 t("unavailable private records listed separately",()=>{let o=new Owner([]);o.complete(o.begin(),snap("P",[],[],["invalid book"]));return o.body("notes").unavailable[0]==="invalid book"});
 t("owned row without witness not routed",()=>{let o=opened();return !o.gate({...a,witness:false},"topic","灯塔",a.topicQuote)});
 t("actual topic route succeeds",()=>{let o=opened(),r=o.start(a,"topic","灯塔",a.topicQuote);return o.finish(r,true)&&o.navigated[0]===a.id});
 t("arbitrary non-vocabulary literal is not topic",()=>{let o=opened(),r=o.start(a,"topic","照着",a.topicQuote);return !o.finish(r,true)&&o.navigated.length===0});
 t("topic quote cannot relabel another line",()=>{let o=opened();return o.start(a,"topic","灯塔",a.lines[1])===null});
 t("excerpt exact line only",()=>{let o=opened();return o.gate(a,"excerpt",null,a.lines[1])&&!o.gate(a,"excerpt",null,"河道")});
 t("full-row context exact whole UTF8",()=>{let o=opened();return o.gate(a,"fullRow",null,a.full)&&!o.gate(a,"fullRow",null,a.lines[0])});
 t("later selected action wins, old completion ignored",()=>{let o=opened(snap("A",[a.id,b.id])),x=o.start(a,"topic","灯塔",a.topicQuote),y=o.start(b,"topic","灯塔",b.topicQuote);return !o.finish(x,true)&&o.finish(y,true)&&o.navigated[0]===b.id});
 t("fresh gate refusal invalidates snapshot request",()=>{let o=opened(),r=o.start(a,"topic","灯塔",a.topicQuote);return !o.finish(r,false)&&!o.ready()&&o.routeUnavailable});
 t("stale route after revision never navigates",()=>{let o=opened(),r=o.start(a,"topic","灯塔",a.topicQuote);o.rev++;return !o.finish(r,true)});
 t("stale route after same-revision new snapshot never navigates",()=>{let o=opened(),r=o.start(a,"topic","灯塔",a.topicQuote);o.complete(o.begin(),snap("B",[a.id]));return !o.finish(r,true)});
 t("retired owner ignores route completion",()=>{let o=opened(),r=o.start(a,"topic","灯塔",a.topicQuote);o.retire();return !o.finish(r,true)});
 t("sample open cancels pending owned navigation",()=>{let o=opened(),r=o.start(a,"topic","灯塔",a.topicQuote);o.start(sample,"topic","灯塔","sample");return !o.finish(r,true)&&o.navigated.length===1&&o.navigated[0]===sample.id});
 t("owned note action only navigates, never edits",()=>{let o=opened(),r=o.note(a,"fullRow",null,a.full);return o.finish(r,true)&&o.importWrites===0&&o.sampleWrites===0});
 t("ordinary sample note behavior preserved",()=>{let o=opened();o.note(sample,"topic","灯塔","sample");return o.sampleWrites===1&&o.importWrites===0});
 return tests;
}
const results=run(); console.log(results); if(results.some(([,ok])=>!ok))throw Error("synthetic model failed");
