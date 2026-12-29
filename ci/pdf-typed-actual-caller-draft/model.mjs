// Independent synthetic caller schedule model; no PDFKit, Swift or storage.
function run() {
  const reports = [];
  const test = (name, fn) => { if (!fn()) throw Error(name); reports.push(name); };
  const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  let seed = 0;
  const uuid = () => String(++seed);
  const anchor = (page=0, reflow=false, line=null, points=20) => ({page,reflow,line,points});
  const document = (name="A", blocks=[3,0,5], bytes="checked-A") => ({name,blocks,bytes});
  // Fake store explicitly limits its contract to the supplied typed outcomes.
  // A commit log is not a simulation of real UserDefaults durability.
  class Store {
    constructor() { this.pairs = new Map(); this.live = new Map(); this.calls = []; }
    set(key, primary, sidecar) { this.pairs.set(key,{primary,sidecar}); }
    pair(key) { return this.pairs.get(key) ?? {primary:null,sidecar:null}; }
    begin(key) { const lease=uuid(); this.live.set(key,lease); return lease; }
    end(key,lease) { if(this.live.get(key)===lease)this.live.delete(key); }
    bind(key,lease) {
      if(this.live.get(key)!==lease)throw Error("stale");
      const {primary:p,sidecar:s}=this.pair(key);
      if(p==="bad"||s==="bad")throw Error("malformed");
      if(p!==null&&s===null||p===null&&s!==null||p!==null&&s!==null&&p!==s.page)
        return {history:{primary:p,sidecar:s}};
      return {anchor:s??anchor(),ticket:uuid()};
    }
    write(key,lease,kind,offered,outcome="committed") {
      this.calls.push({key,kind,offered:{...offered},outcome});
      if(this.live.get(key)!==lease) throw Error("stale");
      if(outcome==="committed"){ this.set(key,offered.page,{...offered}); return {outcome,anchor:offered,ticket:uuid()}; }
      return {outcome};
    }
  }
  class Reader {
    constructor(store,key="A",doc=document()) {
      this.store=store; this.key=key; this.doc=doc; this.start();
    }
    start() {
      if(this.lease)this.store.end(this.key,this.lease);
      this.open=uuid(); this.lease=this.store.begin(this.key); this.ticket=null;
      this.pending=null; this.gesture=null; this.surface=null; this.reason=null; this.render=null;
      return this.open;
    }
    actual(a) { return Number.isInteger(a.page)&&a.page>=0&&a.page<this.doc.blocks.length&&
      (a.line===null||Number.isInteger(a.line)&&a.line>=0&&a.line<this.doc.blocks[a.page]); }
    display(a, writable, reason=null, history=null) {
      this.render=uuid(); this.gesture=null;
      this.surface={anchor:{...a},writable,history};this.reason=reason;
    }
    preview(page, reason, history=null) {
      this.store.end(this.key,this.lease); this.ticket=null;
      this.display(anchor(page),false,reason,history);
    }
    acceptsOpen(open,bytes=this.doc.bytes, historyStable=true, outcome="committed") {
      if(open!==this.open||this.store.live.get(this.key)!==this.lease)return false;
      if(bytes!==this.doc.bytes){this.reason="source";return false;}
      let state;
      try { state=this.store.bind(this.key,this.lease); } catch { this.preview(0,"unverified-record");return true; }
      if(state.history) {
        if(!historyStable){this.preview(0,"unverified-history");return true;}
        const history=state.history; this.preview(history.primary??history.sidecar.page,"history",history);return true;
      }
      if(!this.actual(state.anchor)){this.preview(state.anchor.page,"invalid-line");return true;}
      const result=this.store.write(this.key,this.lease,"select",state.anchor,outcome);
      this.settle(result,state.anchor,state.anchor);return true;
    }
    propose(intent,token=this.render) {
      if(!this.surface||token!==this.render||this.pending||this.gesture)return null;
      const p=this.surface.anchor;
      if(!this.surface.writable){
        if(intent.kind==="page"&&Number.isInteger(intent.value)&&intent.value>=0&&intent.value<this.doc.blocks.length&&intent.value!==p.page)
          this.preview(intent.value,this.reason,this.surface.history);
        return null;
      }
      const a={...p}, n=this.doc.blocks[a.page];
      switch(intent.kind) {
        case "page": if(intent.value===p.page||intent.value<0||intent.value>=this.doc.blocks.length)return null;
          a.page=intent.value; a.line=null;break;
        case "mode": if(intent.value===p.reflow||intent.value&&!n)return null;a.reflow=intent.value;break;
        case "font": if(!a.reflow||!n||intent.value===a.points||intent.value<16||intent.value>34)return null;a.points=intent.value;break;
        case "line": if(!a.reflow||!n||!Number.isInteger(intent.value)||intent.value<0||intent.value>=n||intent.value===a.line)return null;a.line=intent.value;break;
        default: return null;
      }
      if(!this.actual(a))return null;
      const request={id:uuid(),open:this.open,token,prior:{...p},offered:a,kind:intent.kind==="page"?"select":"presentation",entered:false};
      this.pending=request;return request;
    }
    settle(result,offered,prior) {
      if(result.outcome==="committed"&&eq(result.anchor,offered)) {
        this.ticket=result.ticket;this.display(result.anchor,true);
      } else if(result.outcome==="cancelledBeforeWrite"&&this.surface?.writable) {
        this.display(this.surface.anchor,true,"prewrite-cancel");
      } else this.preview(prior.page,"uncertain");
    }
    finish(req,bytes=this.doc.bytes,outcome="committed",cancelBefore=false) {
      if(this.pending!==req||req.open!==this.open||req.token!==this.render)return false;
      this.pending=null;
      if(cancelBefore){this.display(req.prior,true,"prewrite-cancel");return true;}
      if(bytes!==this.doc.bytes){this.preview(req.prior.page,"source");return true;}
      req.entered=true;
      try {
        const result=this.store.write(this.key,this.lease,req.kind,req.offered,outcome);
        this.settle(result,req.offered,req.prior);
      } catch {this.preview(req.prior.page,"unverified-record");}
      return true;
    }
    scrollBegin(token=this.render) {
      if(token!==this.render||this.pending||!this.surface?.writable||!this.surface.anchor.reflow||!this.doc.blocks[this.surface.anchor.page])return false;
      this.gesture=token;return true;
    }
    scrollFinish(line,token=this.render) {
      if(this.gesture!==token||this.render!==token)return null;
      this.gesture=null;
      return line===null?null:this.propose({kind:"line",value:line},token);
    }
    close(open=this.open){if(this.open!==open||this.pending||this.gesture)return false;this.store.end(this.key,this.lease);this.open=null;return true;}
    forceRetire(){this.store.end(this.key,this.lease);this.open=null;this.pending=null;this.gesture=null;this.render=null;}
  }
  class Mount {
    constructor(reader){this.reader=reader;this.id=uuid();this.view=uuid();this.doc=reader.doc;this.token=reader.render;this.page=reader.surface.anchor.page;this.actual=this.page;this.active=true;this.syncing=false;}
    observe(sender,target){
      if(!this.active||this.syncing||sender!==this.view||target===this.page||target<0||target>=this.doc.blocks.length)return null;
      this.actual=target;return {mount:this.id,view:sender,doc:this.doc,token:this.token,target};
    }
    dispatch(event){
      if(!event||!this.active||this.syncing||event.mount!==this.id||event.view!==this.view||
          event.doc!==this.doc||event.token!==this.token||this.actual!==event.target||event.target===this.page)return null;
      return this.reader.propose({kind:"page",value:event.target},event.token);
    }
  }
  const fresh=(p=null,s=null,doc=document())=>{const st=new Store();st.set("A",p,s);return {st,r:new Reader(st,"A",doc)};};
  const opened=(p=null,s=null,doc=document())=>{const x=fresh(p,s,doc);x.r.acceptsOpen(x.r.open);return x;};

  test("fresh original read creates pair only through actual selected page",()=>{const {st,r}=opened();return st.calls.length===1&&st.calls[0].kind==="select"&&r.surface.anchor.page===0;});
  test("matching valid reflow line restores exact page mode font line",()=>{const a=anchor(2,true,4,23);const {st,r}=opened(2,a);return eq(r.surface.anchor,a)&&eq(st.calls[0].offered,a);});
  test("invalid actual line yields explicit original preview no write",()=>{const a=anchor(2,true,5,23);const {st,r}=opened(2,a);return !r.surface.writable&&r.reason==="invalid-line"&&st.calls.length===0&&eq(st.pair("A").sidecar,a);});
  test("image-only page retains reflow preference with nil line",()=>{const a=anchor(1,true,null,22);const {st,r}=opened(1,a);return eq(r.surface.anchor,a)&&st.calls.length===1;});
  test("positive line on image-only page is not silently cleared",()=>{const a=anchor(1,true,0,22);const {st,r}=opened(1,a);return !r.surface.writable&&st.calls.length===0&&eq(st.pair("A").sidecar,a);});
  test("primary-only exact stored page read-only no sidecar creation",()=>{const {st,r}=opened(2,null);return r.reason==="history"&&r.surface.anchor.page===2&&!r.surface.writable&&st.pair("A").sidecar===null&&st.calls.length===0;});
  test("sidecar-only is history with exact metadata retained no primary",()=>{const a=anchor(2,true,4,23);const {st,r}=opened(null,a);return r.surface.history.sidecar===a&&r.surface.anchor.page===2&&!r.surface.writable&&st.pair("A").primary===null&&st.calls.length===0;});
  test("conflict reports both pages and local preview can explore either",()=>{const a=anchor(2,true,3,24);const {st,r}=opened(1,a);const prior=JSON.stringify(st.pair("A"));r.propose({kind:"page",value:2});return r.surface.anchor.page===2&&r.surface.history.primary===1&&r.surface.history.sidecar.page===2&&!r.surface.writable&&st.calls.length===0&&JSON.stringify(st.pair("A"))===prior;});
  test("history changed before inspection cannot restore old preference",()=>{const {st,r}=fresh(2,null);r.acceptsOpen(r.open,r.doc.bytes,false);return r.reason==="unverified-history"&&r.surface.anchor.page===0&&st.calls.length===0;});
  test("malformed old metadata exposes explicit original-only local preview",()=>{const {st,r}=opened("bad",null);return r.reason==="unverified-record"&&r.surface.anchor.page===0&&!r.surface.writable&&st.pair("A").primary==="bad"&&st.calls.length===0;});
  test("read-only mode/font/line controls cannot create records",()=>{const {st,r}=opened(2,null);r.propose({kind:"mode",value:true});r.propose({kind:"font",value:22});r.propose({kind:"line",value:1});return st.calls.length===0&&!r.surface.writable;});
  test("read-only close emits no record write",()=>{const {st,r}=opened(2,null);return r.close()&&st.calls.length===0;});
  test("source mismatch at opening admits no typed write",()=>{const {st,r}=fresh();return !r.acceptsOpen(r.open,"changed!")&&st.calls.length===0;});
  test("old source completion cannot open after newer lease",()=>{const {st,r}=fresh();const old=r.open;r.start();return !r.acceptsOpen(old)&&st.calls.length===0;});
  test("actual page change clears line and visits only selected page",()=>{const {st,r}=opened(2,anchor(2,true,4,26));let q=r.propose({kind:"page",value:1});r.finish(q);return r.surface.anchor.page===1&&r.surface.anchor.line===null&&r.surface.anchor.reflow&&r.surface.anchor.points===26&&st.calls[1].kind==="select";});
  test("same page or out of range selected page never starts request",()=>{const {st,r}=opened();return !r.propose({kind:"page",value:0})&&!r.propose({kind:"page",value:99})&&st.calls.length===1;});
  test("original mode toggle retains exact line and font without visit",()=>{const {st,r}=opened(2,anchor(2,true,3,26));r.finish(r.propose({kind:"mode",value:false}));return eq(r.surface.anchor,anchor(2,false,3,26))&&st.calls[1].kind==="presentation";});
  test("reopen/reflow retains same page font and valid line",()=>{const {st,r}=opened(2,anchor(2,false,3,26));r.finish(r.propose({kind:"mode",value:true}));return eq(r.surface.anchor,anchor(2,true,3,26))&&st.calls[1].kind==="presentation";});
  test("image-only cannot enable reflow",()=>{const {st,r}=opened(1,anchor(1,false,null,20));return !r.propose({kind:"mode",value:true})&&st.calls.length===1;});
  test("font action preserves page and line and no visit",()=>{const {st,r}=opened(2,anchor(2,true,3,26));r.finish(r.propose({kind:"font",value:24}));return eq(r.surface.anchor,anchor(2,true,3,24))&&st.calls[1].kind==="presentation";});
  test("current render token required for delayed controls",()=>{const {st,r}=opened();const old=r.render;r.finish(r.propose({kind:"page",value:2}));return !r.propose({kind:"page",value:1},old)&&st.calls.length===2;});
  test("new queued request while pending cannot replace intent",()=>{const {st,r}=opened();const q=r.propose({kind:"page",value:2});return !r.propose({kind:"page",value:1})&&r.pending===q&&st.calls.length===1;});
  test("same-size source changed before action no rewrite",()=>{const {st,r}=opened();const q=r.propose({kind:"page",value:2});r.finish(q,"checked-B");return st.calls.length===1&&!r.surface.writable&&r.reason==="source"&&st.pair("A").primary===0;});
  test("cancel before typed call no write and previous ticket kept",()=>{const {st,r}=opened();const t=r.ticket;const q=r.propose({kind:"page",value:2});r.finish(q,r.doc.bytes,"committed",true);return st.calls.length===1&&r.ticket===t&&r.surface.writable&&r.reason==="prewrite-cancel";});
  test("actual committed outcome is not transformed into prewrite cancel",()=>{const {st,r}=opened();const q=r.propose({kind:"page",value:2});q.cancelRequested=true;r.finish(q,r.doc.bytes,"committed");return r.surface.anchor.page===2&&st.calls.length===2&&r.surface.writable;});
  test("uncertain typed outcome retires and never retries",()=>{const {st,r}=opened();r.finish(r.propose({kind:"page",value:2}),r.doc.bytes,"reconciliationRequired");r.propose({kind:"page",value:1});return st.calls.length===2&&!r.surface.writable&&r.reason==="uncertain";});
  test("definite before-write presentation cancellation restores prior exact view",()=>{const {st,r}=opened(2,anchor(2,true,1,22));const t=r.ticket;r.finish(r.propose({kind:"font",value:24}),r.doc.bytes,"cancelledBeforeWrite");return r.ticket===t&&eq(r.surface.anchor,anchor(2,true,1,22))&&r.reason==="prewrite-cancel";});
  test("retired opening cannot issue queued typed operation or close new owner",()=>{const {st,r}=opened();const old=r.open;const q=r.propose({kind:"page",value:2});r.forceRetire();r.start();return !r.finish(q)&&!r.close(old)&&st.calls.length===1;});
  test("archive/recover lease ABA fails old typed action",()=>{const {st,r}=opened();const q=r.propose({kind:"page",value:2});st.end(r.key,r.lease);st.begin(r.key);r.finish(q);return !r.surface.writable&&st.pair("A").primary===0;});
  test("normal close waits outstanding typed request and performs no extra write",()=>{const {st,r}=opened();const q=r.propose({kind:"page",value:2});if(r.close())return false;r.finish(q);return r.close()&&st.calls.length===2;});
  test("real original view user page event commits with mounted generation",()=>{const {st,r}=opened();const m=new Mount(r);const q=m.dispatch(m.observe(m.view,2));r.finish(q);return st.calls[1].kind==="select"&&r.surface.anchor.page===2;});
  test("programmatic original synchronization is not a page visit",()=>{const {st,r}=opened();const m=new Mount(r);m.syncing=true;return !m.observe(m.view,2)&&st.calls.length===1;});
  test("foreign mounted PDFView event rejected even same document",()=>{const {st,r}=opened();const m=new Mount(r);return !m.observe("other-view",2)&&st.calls.length===1;});
  test("event from detached original mount cannot reach writer",()=>{const {st,r}=opened();const m=new Mount(r);const e=m.observe(m.view,2);m.active=false;return !m.dispatch(e)&&st.calls.length===1;});
  test("older queued PDFView page replaced by actual current page is rejected",()=>{const {st,r}=opened();const m=new Mount(r);const e=m.observe(m.view,2);m.actual=1;return !m.dispatch(e)&&st.calls.length===1;});
  test("mode switch invalidates queued old original mount event",()=>{const {st,r}=opened();const m=new Mount(r);const e=m.observe(m.view,2);r.finish(r.propose({kind:"mode",value:true}));return !m.dispatch(e)&&st.calls.length===2;});
  test("programmatic layout line without user gesture cannot write",()=>{const {st,r}=opened(2,anchor(2,true,1,20));return !r.scrollFinish(4)&&st.calls.length===1;});
  test("genuine scroll settles actual nonnil eligible line once",()=>{const {st,r}=opened(2,anchor(2,true,1,20));r.scrollBegin();const q=r.scrollFinish(3);r.finish(q);return r.surface.anchor.line===3&&st.calls[1].kind==="presentation"&&!r.scrollFinish(4);});
  test("nil line from settled gesture never clears a valid old line",()=>{const {st,r}=opened(2,anchor(2,true,1,20));r.scrollBegin();return !r.scrollFinish(null)&&st.calls.length===1&&r.surface.anchor.line===1;});
  test("close and page/font actions wait actual scroll settlement",()=>{const {st,r}=opened(2,anchor(2,true,1,20));r.scrollBegin();if(r.close()||r.propose({kind:"font",value:24}))return false;const q=r.scrollFinish(3);if(r.close())return false;r.finish(q);return r.close()&&st.calls.length===2;});
  test("old scroll gesture token cannot persist after new opening",()=>{const {st,r}=opened(2,anchor(2,true,1,20));const old=r.render;r.scrollBegin();r.forceRetire();r.start();r.acceptsOpen(r.open);return !r.scrollFinish(4,old)&&st.calls.length===2;});
  test("actual line must belong to checked blocks, no clamp",()=>{const {st,r}=opened(2,anchor(2,true,1,20));r.scrollBegin();return !r.scrollFinish(5)&&st.calls.length===1;});
  test("two different books keep independent page/mode/font/line records",()=>{const st=new Store();st.set("A",2,anchor(2,true,4,22));st.set("B",0,anchor(0,false,null,26));const a=new Reader(st,"A",document()),b=new Reader(st,"B",document("B",[2,3],"checked-B"));a.acceptsOpen(a.open);b.acceptsOpen(b.open);b.finish(b.propose({kind:"mode",value:true}));return eq(st.pair("A").sidecar,anchor(2,true,4,22))&&eq(st.pair("B").sidecar,anchor(0,true,null,26));});
  return reports;
}
const reports=run();
if(typeof console!=="undefined")console.log(reports.length+" independent synthetic caller schedules passed; no Swift, PDFKit or storage.");
